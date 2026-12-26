"""Read the local span files and print them the way the trace view lays them out.

usage:
  python report.py tree <trace_id>        span waterfall for one trace (looks in both span files)
  python report.py summary                one row per invoke_agent span, then per-profile averages
"""
import json
import statistics as st
import sys
from collections import defaultdict
from pathlib import Path

RUNS = Path(__file__).resolve().parent / "runs"
LOG = RUNS / "spans.jsonl"                # first benchmark, and runs without a DSN
ONLINE_LOG = RUNS / "online_spans.jsonl"  # runs that were sent to Sentry


def load(log=LOG):
    spans = []
    for line in log.open(encoding="utf-8"):
        s = json.loads(line)
        s["a"] = {k: v.get("value") for k, v in s.get("attributes", {}).items()}
        spans.append(s)
    return spans


def tree(trace_id):
    logs = [p for p in (LOG, ONLINE_LOG) if p.exists()]
    spans = [s for p in logs for s in load(p) if s["trace_id"].startswith(trace_id)]
    if not spans:
        sys.exit("no spans for that trace")
    kids = defaultdict(list)
    root = None
    for s in spans:
        if s.get("parent_span_id"):
            kids[s["parent_span_id"]].append(s)
        else:
            root = s
    t0 = root["start_timestamp"]

    def show(s, depth):
        a = s["a"]
        dur = s["end_timestamp"] - s["start_timestamp"]
        extra = ""
        if a.get("sentry.op") == "gen_ai.chat":
            extra = (f"in={a.get('gen_ai.usage.input_tokens')} cached={a.get('gen_ai.usage.cache_read.input_tokens')} "
                     f"out={a.get('gen_ai.usage.output_tokens')} reas={a.get('gen_ai.usage.reasoning.output_tokens')} "
                     f"${a.get('gen_ai.cost.total_tokens', 0):.4f}")
        elif a.get("sentry.op") == "gen_ai.execute_tool":
            extra = f"args={a.get('gen_ai.tool.call.arguments')} result_chars={a.get('spelunk.tool.result_chars')}"
            if s.get("status") == "error":
                extra += " ERROR"
        print(f"{s['start_timestamp'] - t0:7.2f}s {dur:6.2f}s {'  ' * depth}{s['name']:<28} {extra}")
        for k in sorted(kids[s["span_id"]], key=lambda x: x["start_timestamp"]):
            show(k, depth + 1)

    show(root, 0)


def summary():
    spans = load()
    by_trace = defaultdict(list)
    for s in spans:
        by_trace[s["trace_id"]].append(s)
    rows = []
    for tid, ss in by_trace.items():
        agent = [s for s in ss if s["a"].get("sentry.op") == "gen_ai.invoke_agent"]
        if not agent:
            continue
        a = agent[0]["a"]
        chats = [s["a"] for s in ss if s["a"].get("sentry.op") == "gen_ai.chat"]
        tools = [s for s in ss if s["a"].get("sentry.op") == "gen_ai.execute_tool"]
        rows.append({
            "trace": tid[:8], "profile": a.get("spelunk.profile"), "steps": len(chats), "tools": len(tools),
            "in": sum(c.get("gen_ai.usage.input_tokens", 0) for c in chats),
            "cached": sum(c.get("gen_ai.usage.cache_read.input_tokens", 0) for c in chats),
            "out": sum(c.get("gen_ai.usage.output_tokens", 0) for c in chats),
            "reas": sum(c.get("gen_ai.usage.reasoning.output_tokens", 0) for c in chats),
            "cost": sum(c.get("gen_ai.cost.total_tokens", 0) for c in chats),
            "max_in": max((c.get("gen_ai.usage.input_tokens", 0) for c in chats), default=0),
            "wall": agent[0]["end_timestamp"] - agent[0]["start_timestamp"],
            "stopped": a.get("spelunk.stopped"),
        })
    for r in rows:
        print(r)
    print()
    prof = defaultdict(list)
    for r in rows:
        prof[r["profile"]].append(r)
    for p, rs in prof.items():
        def m(k):
            return st.mean(r[k] for r in rs)
        print(f"{p}: n={len(rs)} steps={m('steps'):.1f} tools={m('tools'):.1f} in={m('in'):.0f} cached={m('cached'):.0f} "
              f"out={m('out'):.0f} reas={m('reas'):.0f} cost=${m('cost'):.4f} max_in={m('max_in'):.0f} "
              f"wall={m('wall'):.1f}s p50wall={st.median(r['wall'] for r in rs):.1f}s")


if __name__ == "__main__":
    if sys.argv[1:2] == ["tree"]:
        tree(sys.argv[2])
    else:
        summary()
