"""The agent loop: one gen_ai.invoke_agent span per question, with chat and execute_tool children."""
import json
import time
import uuid
from dataclasses import dataclass, field

import sentry_sdk
import sentry_sdk.ai
from sentry_sdk.traces import new_trace

from . import llm
from .tools import SourceTools, ToolError, default_root, tool_specs

AGENT_NAME = "spelunk"

SYSTEM_PROMPT = """You are spelunk, an agent that answers questions about a Python code base by reading its source.
The code base is the sentry_sdk package (Sentry's Python SDK). Paths are relative to the package root,
for example "transport.py" or "integrations/openai.py".
Use the tools to find the code that answers the question. Do not answer from memory.
When you are done, reply with a short answer (at most 120 words) followed by a line "Sources:" and the
path:line references you relied on."""


@dataclass
class Profile:
    name: str
    model: str = "muse-spark-1.3"
    max_steps: int = 16
    max_completion_tokens: int = 4096
    reasoning_effort: str | None = None          # None = provider default ("high" for Muse Spark)
    final_effort: str | None = None              # effort for the step after the tool budget is spent
    read_whole_file: bool = True
    read_max_lines: int = 120
    grep_max_matches: int = 200
    grep_line_chars: int = 300
    tool_result_chars: int | None = None         # cap on what goes back into the conversation
    stale_result_chars: int | None = None        # older tool results are shrunk to this many chars
    keep_recent_results: int = 4
    tool_budget: int | None = None               # after this many model calls, ask for the answer without tools
    keep_tools_on_final: bool = False            # final call: keep the tool list in the request, ask in words for no more calls
    notes: list = field(default_factory=list)

    def effort_for(self, step):
        return self.reasoning_effort


PROFILES = {
    # What I wrote first.
    "v1": Profile(name="v1"),
    # Fix from the traces: the tools stop handing whole files to the model.
    "v2": Profile(name="v2", read_whole_file=False, read_max_lines=120, grep_max_matches=40),
    # Experiment: v2 plus shrinking older tool results (does it help, given prompt caching?).
    "v3": Profile(name="v3", read_whole_file=False, read_max_lines=120, grep_max_matches=40,
                  stale_result_chars=600, keep_recent_results=2),
    # Second fix from the traces: v2 plus a stop rule. After 8 model calls the agent must answer.
    "v4": Profile(name="v4", read_whole_file=False, read_max_lines=120, grep_max_matches=40, tool_budget=8),
    # Third fix, found in Sentry: v4's final call dropped the tool list, which changed the prompt prefix and
    # missed the cache. v5 keeps the list and asks for no more calls (Meta's API rejects tool_choice="none"
    # with a 400). If the model calls a tool anyway, that reply is dropped and the call is repeated without tools.
    "v5": Profile(name="v5", read_whole_file=False, read_max_lines=120, grep_max_matches=40, tool_budget=8,
                  keep_tools_on_final=True),
}

BUDGET_NOTE = ("You have used your tool budget. Answer now from what you have already found, in the format asked."
               " If part of the question could not be confirmed in the code, say so in one sentence.")
NO_CALLS_NOTE = " Do not call any more tools."


def _truncate(text, limit, hint):
    if limit is None or len(text) <= limit:
        return text
    return text[:limit] + f"\n[truncated {len(text) - limit} chars; {hint}]"


def _shrink_stale(messages, profile):
    """Older tool results are already summarised by the model's later steps; keep only their head."""
    if profile.stale_result_chars is None:
        return
    tool_idx = [i for i, m in enumerate(messages) if m["role"] == "tool"]
    for i in tool_idx[: max(0, len(tool_idx) - profile.keep_recent_results)]:
        m = messages[i]
        if not m.get("_shrunk") and len(m["content"]) > profile.stale_result_chars:
            m["content"] = m["content"][: profile.stale_result_chars] + "\n[older tool result shortened]"
            m["_shrunk"] = True


def _wire(messages):
    return [{k: v for k, v in m.items() if not k.startswith("_")} for m in messages]


def run(question, profile, root=None, conversation_id=None):
    tools = SourceTools(root or default_root(), profile)
    specs = tool_specs(profile)
    conv = conversation_id or f"spelunk-{uuid.uuid4().hex[:12]}"
    new_trace()  # one trace per question, even when many run in one process
    sentry_sdk.ai.set_conversation_id(conv)
    attrs = {
        "sentry.op": "gen_ai.invoke_agent",
        "gen_ai.operation.name": "invoke_agent",
        "gen_ai.agent.name": AGENT_NAME,
        "gen_ai.provider.name": llm.PROVIDER,
        "gen_ai.request.model": profile.model,
        "gen_ai.conversation.id": conv,
        "spelunk.profile": profile.name,
    }
    totals = {"steps": 0, "tool_calls": 0, "tool_errors": 0, "input_tokens": 0, "cached_tokens": 0,
              "output_tokens": 0, "reasoning_tokens": 0, "cost_usd": 0.0, "llm_s": 0.0, "tool_s": 0.0}
    calls = []
    t_start = time.perf_counter()
    with sentry_sdk.start_span(name=f"invoke_agent {AGENT_NAME}", attributes=attrs) as agent_span:
        trace_id = agent_span.trace_id
        messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": question}]
        agent_span.set_attribute("gen_ai.system_instructions",
                                 json.dumps([{"type": "text", "content": SYSTEM_PROMPT}]))
        agent_span.set_attribute("gen_ai.input.messages", json.dumps(llm.to_sentry_messages(messages)))
        agent_span.set_attribute("gen_ai.tool.definitions", json.dumps(
            [{"name": t["function"]["name"], "description": t["function"]["description"]} for t in specs]))
        answer, stopped, phase_used = "", "max_steps", "search"
        for step in range(1, profile.max_steps + 1):
            _shrink_stale(messages, profile)
            offer, phase = specs, "search"
            if profile.tool_budget and step > profile.tool_budget:
                keep = profile.keep_tools_on_final and phase_used != "forced_answer"
                if phase_used != "forced_answer":
                    messages.append({"role": "user", "content": BUDGET_NOTE + (NO_CALLS_NOTE if keep else "")})
                offer = specs if keep else None
                phase = "forced_answer" if phase_used != "forced_answer" else "fallback_answer"
                agent_span.set_attribute("spelunk.budget_hit_at_step", step)
            out, st = llm.chat(_wire(messages), offer, profile, AGENT_NAME, step, phase)
            phase_used = phase
            totals["steps"] += 1
            for k in ("input_tokens", "cached_tokens", "output_tokens", "reasoning_tokens"):
                totals[k] += st[k]
            totals["cost_usd"] += st["cost_usd"] or 0
            totals["llm_s"] += st["latency_s"]
            if phase == "forced_answer" and out.get("tool_calls"):
                continue  # asked for an answer, got another tool call: drop it, repeat without tools
            messages.append(out)
            if not out.get("tool_calls"):
                answer, stopped = out["content"], "answered"
                break
            for tc in out["tool_calls"]:
                name, raw = tc["function"]["name"], tc["function"]["arguments"]
                result, t0 = None, time.perf_counter()
                tattrs = {
                    "sentry.op": "gen_ai.execute_tool",
                    "gen_ai.operation.name": "execute_tool",
                    "gen_ai.tool.name": name,
                    "gen_ai.agent.name": AGENT_NAME,
                    "gen_ai.tool.call.arguments": raw,
                    "spelunk.step": step,
                    "spelunk.profile": profile.name,
                }
                with sentry_sdk.start_span(name=f"execute_tool {name}", attributes=tattrs) as tspan:
                    try:
                        args = json.loads(raw or "{}")
                        result = tools.call(name, args)
                    except (ToolError, TypeError, ValueError) as e:
                        tspan.status = "error"
                        tspan.set_attribute("error.type", type(e).__name__)
                        result = f"error: {e}"
                        totals["tool_errors"] += 1
                    raw_chars = len(result)
                    result = _truncate(result, profile.tool_result_chars,
                                       "call again with a narrower path, pattern or line range")
                    tspan.set_attribute("gen_ai.tool.call.result", llm._clip(result))
                    tspan.set_attribute("spelunk.tool.result_chars", raw_chars)
                    tspan.set_attribute("spelunk.tool.returned_chars", len(result))
                dt = time.perf_counter() - t0
                totals["tool_s"] += dt
                totals["tool_calls"] += 1
                calls.append({"step": step, "tool": name, "args": raw, "result_chars": raw_chars,
                              "returned_chars": len(result)})
                messages.append({"role": "tool", "tool_call_id": tc["id"], "name": name, "content": result})
        totals["wall_s"] = time.perf_counter() - t_start
        agent_span.set_attribute("gen_ai.output.messages", json.dumps(
            [{"role": "assistant", "parts": [{"type": "text", "content": answer}]}]))
        agent_span.set_attribute("spelunk.stopped", stopped)
        for k, v in totals.items():
            agent_span.set_attribute(f"spelunk.{k}", round(v, 6) if isinstance(v, float) else v)
        if stopped != "answered":
            agent_span.status = "error"
    return {"question": question, "answer": answer, "stopped": stopped, "trace_id": trace_id,
            "conversation_id": conv, "profile": profile.name, "totals": totals, "calls": calls}
