"""Public demo: ask spelunk a question, then see the trace it sent to Sentry.

Standard library only (WSGI). Run locally with `python web.py` (port 8765) or on Modal with modal_app.py.
"""
import html
import json
import os
import re
import threading
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qs

from spelunk import tracing
from spelunk.agent import PROFILES, run

HERE = Path(__file__).resolve().parent
RECORDED_BENCH = HERE / "runs" / "online_bench.jsonl"   # runs that were sent to Sentry
RECORDED_SPANS = HERE / "runs" / "online_spans.jsonl"
REPO = "https://github.com/chanjoongx/spelunk"
LIVE = "v5"
VERSIONS = (("v1", "first version"), ("v4", "smaller reads, stop rule"), ("v5", "stop rule that keeps the cache"))
DAILY_USD = float(os.environ.get("SPELUNK_DAILY_USD", "3.0"))
MAX_Q = 300
EXAMPLES = [
    "Which environment variable makes the SDK print every envelope it sends, and in which function is it checked?",
    "Which span attribute holds cached input tokens, and what is the older attribute name for the same number?",
    "What is the default of the max_request_body_size option and what values does it accept?",
]

_run_lock = threading.Lock()
budget = {}  # "YYYY-MM-DD" -> USD spent; modal_app.py swaps in a modal.Dict so the cap survives restarts
FAILED_RUN_USD = 0.05  # charged when a run crashes, because its real cost is unknown
_live = {}  # trace_id -> run result, for runs made by this process


def _spans_for(trace_id, live):
    path = tracing.SPAN_LOG if live else RECORDED_SPANS
    out = []
    if path.exists():
        with path.open(encoding="utf-8") as f:
            for line in f:
                if trace_id in line:
                    s = json.loads(line)
                    if s["trace_id"] == trace_id:
                        s["a"] = {k: v.get("value") for k, v in s.get("attributes", {}).items()}
                        out.append(s)
    return out


def _recorded_runs():
    if not RECORDED_BENCH.exists():
        return []
    return [json.loads(line) for line in RECORDED_BENCH.open(encoding="utf-8")]


def _typical(runs, qid, profile):
    """The run with the median cost, so the linked trace is neither the best nor the worst one."""
    rs = sorted((r for r in runs if r["qid"] == qid and r["profile"] == profile), key=lambda r: r["totals"]["cost_usd"])
    return rs[(len(rs) - 1) // 2] if rs else None


CSS = """
:root{--ink:#1d1a24;--mute:#6b6577;--line:#e4e0ea;--chat:#6c5fc7;--tool:#2e9e6b;--agent:#3b3546;--bad:#d1453b;--bg:#faf9fb}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--ink);background:var(--bg)}
main{max-width:1040px;margin:0 auto;padding:28px 20px 60px}h1{font-size:26px;margin:0 0 4px}h2{font-size:18px;margin:32px 0 10px}
p.sub{color:var(--mute);margin:0 0 20px}a{color:var(--chat)}code{font:13px ui-monospace,Consolas,monospace;background:#efecf3;padding:1px 4px;border-radius:4px}
form{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px}textarea{width:100%;font:inherit;padding:10px;border:1px solid var(--line);border-radius:8px;min-height:70px}
button{font:inherit;background:var(--chat);color:#fff;border:0;border-radius:8px;padding:8px 16px;cursor:pointer}.ex{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
.ex button{background:#efecf3;color:var(--ink);font-size:13px;padding:5px 10px}table{border-collapse:collapse;width:100%;background:#fff;font-size:13.5px}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:right;white-space:nowrap}th:first-child,td:first-child{text-align:left}td.q{white-space:normal;text-align:left;max-width:380px}
.wf{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;font-size:12.5px}.row{display:grid;grid-template-columns:200px 1fr 150px 310px;gap:10px;align-items:center;min-height:22px}.head{color:var(--mute);border-bottom:1px solid var(--line);margin-bottom:4px}
.lbl{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-family:ui-monospace,Consolas,monospace}.track{position:relative;height:14px;background:#f3f1f6;border-radius:3px}
.bar{position:absolute;top:0;height:14px;border-radius:3px;min-width:2px}.meta{font-family:ui-monospace,Consolas,monospace;color:var(--mute);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.answer{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px;white-space:pre-wrap}.note{color:var(--mute);font-size:13px}
.kpi{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0}.kpi div{background:#fff;border:1px solid var(--line);border-radius:8px;padding:8px 12px}.kpi b{display:block;font-size:18px}
.scroll{overflow-x:auto}td.v a{text-decoration:none;font-weight:600}td.v small{display:block;color:var(--mute)}.big{font-size:17px;margin:10px 0 18px}
@media(max-width:760px){.row{grid-template-columns:120px 1fr 70px}.row .meta{grid-column:1/-1;padding-left:14px;white-space:normal}td.q{min-width:220px}.op{display:none}}
"""


ICON = "data:image/svg+xml,%3Csvg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 32 32%22%3E%3Crect width=%2232%22 height=%2232%22 rx=%227%22 fill=%22%236c5fc7%22/%3E%3Cpath d=%22M7 10h11M7 16h4M7 22h18%22 stroke=%22white%22 stroke-width=%224%22 stroke-linecap=%22round%22/%3E%3C/svg%3E"


def rich(text):
    """Escape an answer, then show its `code` parts as code and **bold** outside of code as bold."""
    out = []
    for part in re.split(r"(`[^`\n]+`)", text):
        if len(part) > 2 and part[0] == part[-1] == "`":
            out.append(f"<code>{html.escape(part[1:-1])}</code>")
        else:
            out.append(re.sub(r"\*\*([^*\n]+)\*\*", r"<b>\1</b>", html.escape(part)))
    return "".join(out)


def page(title, body):
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{html.escape(title)}</title><link rel='icon' href='{ICON}'><style>{CSS}</style></head><body><main>{body}</main></body></html>")


def waterfall(spans, scale_s=None, scale_usd=None):
    if not spans:
        return "<p class='note'>No spans found for this trace.</p>"
    kids = defaultdict(list)
    root = None
    for s in spans:
        if s.get("parent_span_id") and any(p["span_id"] == s["parent_span_id"] for p in spans):
            kids[s["parent_span_id"]].append(s)
        elif root is None or s.get("is_segment"):
            root = s
    t0, t1 = root["start_timestamp"], root["end_timestamp"]
    total = scale_s or max(t1 - t0, 1e-6)
    top = scale_usd or max([s["a"].get("gen_ai.cost.total_tokens", 0) for s in spans] + [1e-9])
    rows = ["<div class='row head'><div>span</div><div>time</div><div>cost</div><div class='meta'></div></div>"]

    def walk(s, depth):
        a = s["a"]
        op = a.get("sentry.op", "")
        color = {"gen_ai.chat": "var(--chat)", "gen_ai.execute_tool": "var(--tool)",
                 "gen_ai.invoke_agent": "var(--agent)"}.get(op, "#b9b3c4")
        if s.get("status") == "error":
            color = "var(--bad)"
        left = (s["start_timestamp"] - t0) / total * 100
        width = (s["end_timestamp"] - s["start_timestamp"]) / total * 100
        dur = s["end_timestamp"] - s["start_timestamp"]
        if op == "gen_ai.chat":
            meta = (f"${a.get('gen_ai.cost.total_tokens', 0):.4f} · {dur:.1f}s · in {a.get('gen_ai.usage.input_tokens', 0):,}"
                    f" (cached {a.get('gen_ai.usage.cache_read.input_tokens', 0):,}) · out {a.get('gen_ai.usage.output_tokens', 0):,}")
        elif op == "gen_ai.execute_tool":
            meta = f"{dur * 1000:.0f} ms · {a.get('spelunk.tool.result_chars', 0):,} chars · {a.get('gen_ai.tool.call.arguments', '')}"
        else:
            meta = f"{dur:.1f}s"
        usd = a.get("gen_ai.cost.total_tokens", 0) if op == "gen_ai.chat" else 0
        cost = f"<div class='bar' style='left:0;width:{usd / top * 100:.1f}%;background:#e1567c'></div>" if usd else ""
        label = html.escape(s["name"])
        if op == "gen_ai.execute_tool":  # phones show the tool name only
            label = label.replace("execute_tool ", "<span class='op'>execute_tool </span>", 1)
        rows.append(f"<div class='row'><div class='lbl' style='padding-left:{depth * 14}px' title='{html.escape(s['name'])}'>{label}</div>"
                    f"<div class='track'><div class='bar' style='left:{left:.2f}%;width:{width:.2f}%;background:{color}'></div></div>"
                    f"<div class='track'>{cost}</div>"
                    f"<div class='meta' title='{html.escape(meta)}'>{html.escape(meta)}</div></div>")
        for k in sorted(kids[s["span_id"]], key=lambda x: x["start_timestamp"]):
            walk(k, depth + 1)

    walk(root, 0)
    return "<div class='wf'>" + "".join(rows) + "</div>"


def kpis(spans):
    chats = [s["a"] for s in spans if s["a"].get("sentry.op") == "gen_ai.chat"]
    tools = [s for s in spans if s["a"].get("sentry.op") == "gen_ai.execute_tool"]
    root = next((s for s in spans if s.get("is_segment")), None)
    wall = (root["end_timestamp"] - root["start_timestamp"]) if root else 0
    tin = sum(c.get("gen_ai.usage.input_tokens", 0) for c in chats)
    cached = sum(c.get("gen_ai.usage.cache_read.input_tokens", 0) for c in chats)
    tout = sum(c.get("gen_ai.usage.output_tokens", 0) for c in chats)
    cost = sum(c.get("gen_ai.cost.total_tokens", 0) for c in chats)
    items = [("model calls", len(chats)), ("tool calls", len(tools)), ("input tokens", f"{tin:,}"),
             ("cached", f"{cached:,}"), ("output tokens", f"{tout:,}"), ("cost", f"${cost:.4f}"), ("wall time", f"{wall:.1f}s")]
    return "<div class='kpi'>" + "".join(f"<div><b>{v}</b>{k}</div>" for k, v in items) + "</div>"


def home(msg=""):
    ex = "".join(f"<button type='button' onclick=\"document.getElementById('q').value=this.textContent\">{html.escape(e)}</button>"
                 for e in EXAMPLES)
    rec = _recorded_runs()

    def mean(rs, key):
        return sum(r["totals"][key] for r in rs) / len(rs)

    head = "".join(f"<th>{v}<br><small>{label}</small></th>" for v, label in VERSIONS)
    rows = ""
    for qid in sorted({r["qid"] for r in rec}):
        cells = ""
        for v, _ in VERSIONS:
            rs, t = [r for r in rec if r["qid"] == qid and r["profile"] == v], _typical(rec, qid, v)
            cells += (f"<td class='v'><a href='/trace/{t['trace_id']}'>${mean(rs, 'cost_usd'):.4f}</a><small>{mean(rs, 'input_tokens'):,.0f} tok · "
                      f"{sum(bool(r['correct']) for r in rs)}/{len(rs)} pass</small></td>") if t else "<td></td>"
        q = next(r["question"] for r in rec if r["qid"] == qid)
        rows += f"<tr><td>{qid}</td><td class='q'>{html.escape(q)}</td>{cells}<td><a href='/compare/{qid}'>compare v1 / {LIVE}</a></td></tr>"
    allc = ""
    for v, _ in VERSIONS:
        rs = [r for r in rec if r["profile"] == v]
        allc += (f"<td class='v'><b>${mean(rs, 'cost_usd'):.4f}</b><small>{mean(rs, 'input_tokens'):,.0f} tok · "
                 f"{sum(bool(r['correct']) for r in rs)}/{len(rs)} pass</small></td>") if rs else "<td></td>"
    body = f"""
<h1>spelunk</h1>
<p class='sub'>An agent that answers questions about Sentry's Python SDK by reading its source (sentry-sdk 3.1.0), on Meta's
<code>muse-spark-1.3</code>. Every model call, tool call and token count goes to Sentry Agent Tracing. This page draws the same spans.
<a href='{REPO}'>Source code</a></p>
<form method='post' action='/ask' onsubmit="var b=this.querySelector('#go');b.textContent='Running, 10 to 40 seconds...';b.disabled=true"><label for='q'><b>Ask about the sentry_sdk source</b></label>
<div class='ex'>{ex}</div><textarea id='q' name='q' maxlength='{MAX_Q}' required></textarea>
<p class='note'>One run at a time, about 10 to 40 seconds, on the final agent ({LIVE}). Your question is sent to Meta's model API and to Sentry, so keep private things out of it. <b>{html.escape(msg)}</b></p><button id='go'>Run agent</button></form>
<h2>Benchmark runs sent to Sentry</h2>
<p class='note'>Mean cost per question. A cost opens the trace of the median-cost run; "compare" puts two versions on one scale.</p>
<div class='scroll'><table><tr><th>q</th><th style='text-align:left'>question</th>{head}<th></th></tr>{rows}<tr><td>all</td><td class='q'>mean of all runs</td>{allc}<td></td></tr></table></div>
<p class='note'>Prices: Meta Model API standard rates, USD per 1M tokens: input 1.25, cached input 0.15, output 4.25.</p>"""
    return page("spelunk: agent tracing demo", body)


LEGEND = ("<p class='note'>Purple: <code>gen_ai.chat</code>. Green: <code>gen_ai.execute_tool</code>. Grey: the HTTP request under a chat span. "
          "Pink: what the model call cost. Red: a tool call that failed.</p>")


def trace_page(trace_id):
    live = trace_id in _live
    spans = _spans_for(trace_id, live)
    res = _live.get(trace_id) or next((r for r in _recorded_runs() if r["trace_id"] == trace_id), None)
    if res is None:
        return page("not found", "<p>No such trace. Live runs are kept until the server restarts.</p><p><a href='/'>back</a></p>")
    body = (f"<p><a href='/'>&larr; back</a></p><h1>Trace <code>{trace_id[:16]}</code></h1>"
            f"<p class='sub'>version {res['profile']} · conversation <code>{html.escape(res.get('conversation_id', ''))}</code></p>"
            f"<h2>Question</h2><div class='answer'>{html.escape(res['question'])}</div>{kpis(spans)}<h2>Spans sent to Sentry</h2>{waterfall(spans)}{LEGEND}"
            f"<h2>Answer</h2><div class='answer'>{rich(res['answer'])}</div>")
    return page(f"trace {trace_id[:8]}", body)


def compare_page(qid):
    rec = _recorded_runs()
    pair = [_typical(rec, qid, "v1"), _typical(rec, qid, LIVE)]
    if None in pair:
        return page("not found", "<p>No such question.</p><p><a href='/'>back</a></p>")
    sets = [_spans_for(r["trace_id"], False) for r in pair]
    secs = max(max(s["end_timestamp"] for s in x) - min(s["start_timestamp"] for s in x) for x in sets)
    usd = max(s["a"].get("gen_ai.cost.total_tokens", 0) for x in sets for s in x)
    a, b = (r["totals"] for r in pair)
    body = (f"<p><a href='/'>&larr; back</a></p><h1>{qid}: v1 and {LIVE} on one scale</h1><p class='sub'>{html.escape(pair[0]['question'])}</p>"
            f"<p class='big'>${a['cost_usd']:.4f} &rarr; <b>${b['cost_usd']:.4f}</b> · {a['input_tokens']:,} &rarr; <b>{b['input_tokens']:,}</b> input tokens · "
            f"{a['wall_s']:.1f} s &rarr; <b>{b['wall_s']:.1f} s</b></p><p class='note'>Look for a green sliver in the time column with a large character count, "
            f"then at the pink bar of the model call below it: that is where the tool result is paid for.</p>")
    for r, x in zip(pair, sets):
        body += (f"<h2>{r['profile']} <small class='note'>median-cost run · <a href='/trace/{r['trace_id']}'>open trace</a></small></h2>{waterfall(x, secs, usd)}")
    return page(f"{qid}: v1 and {LIVE}", body + LEGEND)


def ask(question):
    question = question.strip()[:MAX_Q]
    if not question:
        return None, "Empty question."
    today = time.strftime("%Y-%m-%d", time.gmtime())
    if budget.get(today, 0.0) >= DAILY_USD:
        return None, "Today's demo budget is used up. The recorded runs below still work."
    if not _run_lock.acquire(timeout=1):
        return None, "Another run is in progress. Try again in a minute."
    cost = FAILED_RUN_USD
    try:
        prof = PROFILES[LIVE]
        res = run(question, prof)
        cost = res["totals"]["cost_usd"]
        tracing.shutdown([res["trace_id"]])
        _live[res["trace_id"]] = res
        return res, ""
    finally:
        budget[today] = budget.get(today, 0.0) + cost
        _run_lock.release()


def app(environ, start_response):
    path = environ.get("PATH_INFO", "/")
    method = environ.get("REQUEST_METHOD", "GET")
    status, headers, body = "200 OK", [("Content-Type", "text/html; charset=utf-8")], ""
    try:
        if path == "/" and method == "GET":
            body = home()
        elif path == "/ask" and method == "POST":
            size = int(environ.get("CONTENT_LENGTH") or 0)
            form = parse_qs(environ["wsgi.input"].read(min(size, 10000)).decode("utf-8", "replace"))
            res, msg = ask((form.get("q") or [""])[0])
            if res is None:
                body = home(msg)
            else:
                status, headers = "303 See Other", [("Location", f"/trace/{res['trace_id']}")]
        elif path.startswith("/compare/"):
            body = compare_page(path.split("/")[2][:8])
            status = "404 Not Found" if "<title>not found" in body else status
        elif path.startswith("/trace/"):
            tid = path.split("/")[2]
            if not all(c in "0123456789abcdef" for c in tid) or len(tid) != 32:
                status, body = "404 Not Found", page("not found", "<p>No such trace.</p>")
            else:
                body = trace_page(tid)
                status = "404 Not Found" if "<title>not found" in body else status
        else:
            status, body = "404 Not Found", page("not found", "<p>Not found.</p>")
    except Exception as e:  # shown to the user without internals
        status, body = "500 Internal Server Error", page("error", f"<p>Run failed: {html.escape(type(e).__name__)}</p><p><a href='/'>back</a></p>")
    data = body.encode("utf-8")
    start_response(status, headers + [("Content-Length", str(len(data)))])
    return [data]


def make_app():
    tracing.init()
    return app


if __name__ == "__main__":
    from wsgiref.simple_server import make_server
    port = int(os.environ.get("PORT", "8765"))
    make_server("127.0.0.1", port, make_app()).serve_forever()
