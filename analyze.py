"""Numbers for the write-up, computed only from runs/spans.jsonl and runs/bench.jsonl.

usage: python analyze.py > runs/results.md
"""
import json
import os
import statistics as st
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
spans = []
SPANS = Path(os.environ.get("SPELUNK_SPAN_LOG", HERE / "runs" / "spans.jsonl"))
BENCH = Path(os.environ.get("SPELUNK_BENCH_LOG", HERE / "runs" / "bench.jsonl"))
MODE = os.environ.get("SPELUNK_MODE", "offline")
for line in SPANS.open(encoding="utf-8"):
    s = json.loads(line)
    s["a"] = {k: v.get("value") for k, v in s.get("attributes", {}).items()}
    spans.append(s)
bench = [json.loads(line) for line in BENCH.open(encoding="utf-8")]
bench = [b for b in bench if b.get("mode") == MODE]
TOTAL_SPEND = sum(b["totals"]["cost_usd"] for b in bench)
by_trace = defaultdict(list)
for s in spans:
    by_trace[s["trace_id"]].append(s)


def chats(tid):
    return sorted((s for s in by_trace[tid] if s["a"].get("sentry.op") == "gen_ai.chat"), key=lambda s: s["start_timestamp"])


def tools(tid):
    return sorted((s for s in by_trace[tid] if s["a"].get("sentry.op") == "gen_ai.execute_tool"), key=lambda s: s["start_timestamp"])


def has_root(tid):
    return any(s.get("is_segment") for s in by_trace[tid])


rows = []
for b in bench:
    tid = b["trace_id"]
    cs = chats(tid)
    if not cs:
        continue
    cost = [c["a"].get("gen_ai.cost.total_tokens", 0) for c in cs]
    out_cost = sum(c["a"].get("gen_ai.cost.output_tokens", 0) for c in cs)
    tin = sum(c["a"]["gen_ai.usage.input_tokens"] for c in cs)
    cached = sum(c["a"]["gen_ai.usage.cache_read.input_tokens"] for c in cs)
    reas = sum(c["a"]["gen_ai.usage.reasoning.output_tokens"] for c in cs)
    tout = sum(c["a"]["gen_ai.usage.output_tokens"] for c in cs)
    ts = tools(tid)
    big = sum(1 for t in ts if (t["a"].get("spelunk.tool.result_chars") or 0) > 20000)
    chat_s = sum(c["end_timestamp"] - c["start_timestamp"] for c in cs)
    tool_s = sum(t["end_timestamp"] - t["start_timestamp"] for t in ts)
    rows.append(dict(p=b["profile"], q=b["qid"], tid=tid, steps=len(cs), tools=len(ts), tin=tin, cached=cached,
                     tout=tout, reas=reas, cost=sum(cost), max_step_cost=max(cost), out_cost=out_cost,
                     max_in=max(c["a"]["gen_ai.usage.input_tokens"] for c in cs), big=big,
                     wall=b["totals"]["wall_s"], chat_s=chat_s, tool_s=tool_s, ok=b["correct"],
                     answered=b["stopped"] == "answered", root=has_root(tid)))

missing = [r["tid"][:8] for r in rows if not r["root"]]
rows = [r for r in rows if r["root"]]  # incomplete traces are listed at the end, not averaged
print(f"# results ({MODE} runs, muse-spark-1.3)\n")
print(f"{len(bench)} runs, model spend ${TOTAL_SPEND:.2f} (from the agent's own totals, all runs); tables below use the {len(rows)} runs whose root span arrived\n")
print("| profile | runs | correct | answered | mean steps | mean tool calls | mean input tok | cached share | mean output tok | reasoning share of output | mean cost USD | median cost | max cost | mean wall s | p50 wall | max wall | tool time share | runs with a >20k-char tool result |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for p in ("v1", "v2", "v3", "v4", "v5"):
    rs = [r for r in rows if r["p"] == p]
    if not rs:
        continue
    m = lambda k: st.mean(r[k] for r in rs)
    print(f"| {p} | {len(rs)} | {sum(r['ok'] for r in rs)}/{len(rs)} | {sum(r['answered'] for r in rs)}/{len(rs)} | {m('steps'):.1f} | {m('tools'):.1f} | "
          f"{m('tin'):,.0f} | {sum(r['cached'] for r in rs) / sum(r['tin'] for r in rs):.0%} | {m('tout'):,.0f} | "
          f"{sum(r['reas'] for r in rs) / sum(r['tout'] for r in rs):.0%} | {m('cost'):.4f} | {st.median(r['cost'] for r in rs):.4f} | "
          f"{max(r['cost'] for r in rs):.4f} | {m('wall'):.1f} | {st.median(r['wall'] for r in rs):.1f} | {max(r['wall'] for r in rs):.1f} | "
          f"{sum(r['tool_s'] for r in rs) / sum(r['wall'] for r in rs):.1%} | {sum(1 for r in rs if r['big'])} |")

print("\n## output cost share (all runs of a profile)\n")
for p in ("v1", "v2", "v3", "v4", "v5"):
    rs = [r for r in rows if r["p"] == p]
    if rs:
        print(f"- {p}: output (incl. reasoning) = {sum(r['out_cost'] for r in rs) / sum(r['cost'] for r in rs):.1%} of cost;"
              f" most expensive single model call = {st.mean(r['max_step_cost'] / r['cost'] for r in rs):.1%} of its run on average")

present = sorted({r["p"] for r in rows})
print("\n## per question mean cost USD / correct\n")
print("| q | " + " | ".join(p for p in present) + " |")
print("|---" * (len(present) + 1) + "|")
for q in sorted({r["q"] for r in rows}):
    cells = []
    for p in present:
        rs = [r for r in rows if r["p"] == p and r["q"] == q]
        cells.append(f"{st.mean(r['cost'] for r in rs):.4f} ({sum(r['ok'] for r in rs)}/{len(rs)}, {st.mean(r['steps'] for r in rs):.1f} steps)" if rs else "")
    print(f"| {q} | " + " | ".join(cells) + " |")

print("\n## cache: cost of the first model call after a >20k-char tool result vs the calls after it (v1)\n")
for r in [r for r in rows if r["p"] == "v1" and r["big"]]:
    cs = chats(r["tid"])
    ts = tools(r["tid"])
    big_steps = sorted({t["a"]["spelunk.step"] for t in ts if (t["a"].get("spelunk.tool.result_chars") or 0) > 20000})
    parts = []
    for c in cs:
        a = c["a"]
        mark = "*" if a["spelunk.step"] - 1 in big_steps else ""
        parts.append(f"{mark}{a['gen_ai.usage.input_tokens']}/{a['gen_ai.usage.cache_read.input_tokens']}/${a['gen_ai.cost.total_tokens']:.4f}")
    print(f"- {r['q']} {r['tid'][:8]}: " + "  ".join(parts))

print("\n## traces missing the root span\n")
print(missing)
print("\n## trace ids\n")
for r in rows:
    print(f"- {r['p']} {r['q']} {r['tid']} steps={r['steps']} cost={r['cost']:.4f} ok={r['ok']} answered={r['answered']}")

# v4 and v5 differ only in the call made after the tool budget is spent, so compare that call.
late = defaultdict(list)
for r in rows:
    for c in chats(r["tid"]):
        if r["p"] in ("v4", "v5") and c["a"]["spelunk.step"] > 8:
            late[r["p"]].append((r["tid"], c["a"]))
if late:
    print("\n## the call after the tool budget (step 9 and later)\n")
    print("| profile | runs that reached it | calls | input tok | cached tok | cached share | mean cost of the call |")
    print("|---|---|---|---|---|---|---|")
    for p, cs in sorted(late.items()):
        tin = sum(a["gen_ai.usage.input_tokens"] for _, a in cs)
        cac = sum(a["gen_ai.usage.cache_read.input_tokens"] for _, a in cs)
        print(f"| {p} | {len({t for t, _ in cs})}/{sum(r['p'] == p for r in rows)} | {len(cs)} | {tin:,} | {cac:,} | {cac / tin:.1%} | "
              f"${st.mean(a['gen_ai.cost.total_tokens'] for _, a in cs):.4f} |")
