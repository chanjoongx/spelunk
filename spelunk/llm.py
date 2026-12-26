"""One model call = one gen_ai.chat span, written by hand for Meta's Chat Completions API."""
import json
import os
import time

import sentry_sdk
from openai import OpenAI

PROVIDER = "meta"
BASE_URL = os.environ.get("SPELUNK_BASE_URL", "https://api.meta.ai/v1")

# USD per 1M tokens, Standard mode, from https://dev.meta.ai/docs/pricing-rate-limits (read 2026-12-22).
PRICES = {
    "muse-spark-1.3": {"input": 1.25, "cached_input": 0.15, "output": 4.25},
    "muse-spark-1.2": {"input": 1.25, "cached_input": 0.15, "output": 4.25},
    "muse-ember-1.1": {"input": 0.07, "cached_input": 0.002, "output": 0.35},
}

MAX_PART_CHARS = 4000  # per message part kept on the span; the model still gets the full text

_client = None


def client():
    global _client
    if _client is None:
        _client = OpenAI(base_url=BASE_URL, api_key=os.environ["MODEL_API_KEY"], max_retries=2, timeout=120)
    return _client


def cost_usd(model, input_tokens, cached_tokens, output_tokens):
    p = PRICES.get(model)
    if p is None:
        return None
    fresh = max(0, input_tokens - cached_tokens)
    cin = fresh * p["input"] / 1e6
    ccache = cached_tokens * p["cached_input"] / 1e6
    cout = output_tokens * p["output"] / 1e6
    return {"input": cin + ccache, "cache_read": ccache, "output": cout, "total": cin + ccache + cout}


def _clip(text):
    text = text or ""
    if len(text) <= MAX_PART_CHARS:
        return text
    return text[:MAX_PART_CHARS] + f"... [{len(text) - MAX_PART_CHARS} more chars]"


def to_sentry_messages(messages):
    """OpenAI-style messages -> Sentry's {role, parts} format (system prompt is kept separately)."""
    out = []
    for m in messages:
        role = m["role"]
        if role == "system":
            continue
        parts = []
        if role == "tool":
            parts.append({"type": "tool_call_response", "id": m["tool_call_id"], "name": m.get("name", ""),
                          "result": _clip(m["content"])})  # Sentry reads "result", not "content"
        else:
            if m.get("content"):
                parts.append({"type": "text", "content": _clip(m["content"])})
            for tc in m.get("tool_calls") or []:
                parts.append({"type": "tool_call", "id": tc["id"], "name": tc["function"]["name"],
                              "arguments": tc["function"]["arguments"]})
        out.append({"role": role, "parts": parts})
    return out


def chat(messages, tools, profile, agent_name, step, phase="search"):
    model = profile.model
    attrs = {
        "sentry.op": "gen_ai.chat",
        "gen_ai.operation.name": "chat",
        "gen_ai.provider.name": PROVIDER,
        "gen_ai.request.model": model,
        "gen_ai.agent.name": agent_name,
        "gen_ai.request.max_tokens": profile.max_completion_tokens,
        "gen_ai.request.reasoning.level": profile.effort_for(step) or "provider-default",
        "spelunk.step": step,
        "spelunk.profile": profile.name,
        "spelunk.phase": phase,  # "forced_answer" = the call made after the tool budget is spent
    }
    with sentry_sdk.start_span(name=f"chat {model}", attributes=attrs) as span:
        system = [m["content"] for m in messages if m["role"] == "system"]
        span.set_attribute("gen_ai.system_instructions",
                           json.dumps([{"type": "text", "content": s} for s in system]))
        span.set_attribute("gen_ai.input.messages", json.dumps(to_sentry_messages(messages)))
        if tools:
            span.set_attribute("gen_ai.tool.definitions", json.dumps(
                [{"name": t["function"]["name"], "description": t["function"]["description"]} for t in tools]))
        span.set_attribute("spelunk.request.messages", len(messages))
        span.set_attribute("spelunk.request.chars", sum(len(m.get("content") or "") for m in messages))

        kwargs = dict(model=model, messages=messages, max_completion_tokens=profile.max_completion_tokens)
        if tools:
            kwargs["tools"] = tools
        span.set_attribute("spelunk.tools_offered", bool(tools))
        effort = profile.effort_for(step)
        if effort:
            kwargs["reasoning_effort"] = effort
        t0 = time.perf_counter()
        try:
            resp = client().chat.completions.create(**kwargs)
        except Exception as e:
            span.status = "error"
            span.set_attribute("error.type", type(e).__name__)
            raise
        latency = time.perf_counter() - t0

        u = resp.usage
        cached = getattr(u.prompt_tokens_details, "cached_tokens", 0) or 0 if u.prompt_tokens_details else 0
        reasoning = getattr(u.completion_tokens_details, "reasoning_tokens", 0) or 0 if u.completion_tokens_details else 0
        span.set_attribute("gen_ai.response.model", resp.model)
        span.set_attribute("gen_ai.response.id", resp.id)
        span.set_attribute("gen_ai.response.finish_reasons", json.dumps([c.finish_reason for c in resp.choices]))
        span.set_attribute("gen_ai.usage.input_tokens", u.prompt_tokens)
        span.set_attribute("gen_ai.usage.cache_read.input_tokens", cached)
        span.set_attribute("gen_ai.usage.output_tokens", u.completion_tokens)
        span.set_attribute("gen_ai.usage.reasoning.output_tokens", reasoning)
        span.set_attribute("gen_ai.usage.total_tokens", u.total_tokens)
        c = cost_usd(model, u.prompt_tokens, cached, u.completion_tokens)
        if c:
            # Sentry keeps these instead of estimating, because muse-* may not be in its price list.
            span.set_attribute("gen_ai.cost.input_tokens", c["input"])
            span.set_attribute("gen_ai.cost.cache_read.input_tokens", c["cache_read"])
            span.set_attribute("gen_ai.cost.output_tokens", c["output"])
            span.set_attribute("gen_ai.cost.total_tokens", c["total"])

        msg = resp.choices[0].message
        out = {"role": "assistant", "content": msg.content or ""}
        if msg.tool_calls:
            out["tool_calls"] = [{"id": tc.id, "type": "function",
                                  "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                                 for tc in msg.tool_calls]
        span.set_attribute("gen_ai.output.messages", json.dumps(to_sentry_messages([out])))
        stats = {"latency_s": latency, "input_tokens": u.prompt_tokens, "cached_tokens": cached,
                 "output_tokens": u.completion_tokens, "reasoning_tokens": reasoning,
                 "cost_usd": c["total"] if c else None, "finish_reason": resp.choices[0].finish_reason}
        return out, stats
