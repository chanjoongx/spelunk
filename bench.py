"""Run the question set with one profile and save one JSON line per run.

usage: python bench.py <profile> [--repeat N] [--only q1,q3]
"""
import argparse, json, os, re, sys, time
from pathlib import Path

from spelunk import tracing
from spelunk.agent import PROFILES, run
import sentry_sdk

HERE = Path(__file__).resolve().parent


def grade(answer, expect):
    return [bool(re.search(rx, answer or "", re.I)) for rx in expect]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("profile")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    if not os.environ.get("MODEL_API_KEY"):
        sys.exit("Set MODEL_API_KEY first (a Meta Model API key).")
    mode = tracing.init()
    prof = PROFILES[a.profile]
    qs = json.loads((HERE / "questions.json").read_text(encoding="utf-8"))
    if a.only:
        keep = set(a.only.split(","))
        qs = [q for q in qs if q["id"] in keep]
    out = Path(os.environ.get("SPELUNK_BENCH_LOG", HERE / "runs" / "bench.jsonl"))
    out.parent.mkdir(exist_ok=True)
    traces = []
    for r in range(a.repeat):
        for q in qs:
            try:
                res = run(q["question"], prof)
            except Exception as e:  # keep going; the error is on the span too
                print(f"{q['id']} {prof.name} ERROR {type(e).__name__}: {e}", file=sys.stderr)
                continue
            traces.append(res["trace_id"])
            g = grade(res["answer"], q["expect"])
            res.update({"qid": q["id"], "repeat": r, "grade": g, "correct": all(g), "mode": mode,
                        "ts": time.strftime("%Y-%m-%dT%H:%M:%S")})
            with out.open("a", encoding="utf-8") as f:
                f.write(json.dumps(res, ensure_ascii=False) + "\n")
            t = res["totals"]
            print(f"{q['id']} {prof.name} r{r} steps={t['steps']} tools={t['tool_calls']} in={t['input_tokens']} "
                  f"cached={t['cached_tokens']} out={t['output_tokens']} reas={t['reasoning_tokens']} "
                  f"cost=${t['cost_usd']:.4f} wall={t['wall_s']:.1f}s correct={all(g)} {res['stopped']} trace={res['trace_id']}",
                  flush=True)
    print("all root spans delivered:", tracing.shutdown(traces))


if __name__ == "__main__":
    main()
