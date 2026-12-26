"""Public demo: ask spelunk a question, then see the trace it sent to Sentry.

Standard library only (WSGI). Run locally with `python web.py` (port 8765) or on Modal with modal_app.py.
"""
import html
import json
import os
import threading
import time
from collections import defaultdict
from pathlib import Path
from urllib.parse import parse_qs

from spelunk import tracing
from spelunk.agent import PROFILES, run

HERE = Path(__file__).resolve().parent
RECORDED_BENCH = HERE / "runs" / "bench.jsonl"
RECORDED_SPANS = HERE / "runs" / "spans.jsonl"
DAILY_USD = float(os.environ.get("SPELUNK_DAILY_USD", "3.0"))
MAX_Q = 300
# traces whose last spans never reached the transport (see the post, Bonus)
INCOMPLETE = {"692e3711bdac4090bbcee13d8a4bea10", "0d58447d1e414e24a0841450d0899fe9"}
EXAMPLES = [
    "Which environment variable makes the SDK print every envelope it sends, and in which function is it checked?",
    "Which span attribute holds cached input tokens, and what is the older attribute name for the same number?",
    "What is the default of the max_request_body_size option and what values does it accept?",
]

_run_lock = threading.Lock()
_spent = {"day": "", "usd": 0.0}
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
    rows = [json.loads(line) for line in RECORDED_BENCH.open(encoding="utf-8")]
    return [r for r in rows if r.get("profile") in ("v1", "v4") and r.get("mode") == "offline"
            and r["trace_id"] not in INCOMPLETE]


CSS = """
:root{--ink:#1d1a24;--mute:#6b6577;--line:#e4e0ea;--chat:#6c5fc7;--tool:#2e9e6b;--agent:#3b3546;--bad:#d1453b;--bg:#faf9fb}
*{box-sizing:border-box}body{margin:0;font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;color:var(--ink);background:var(--bg)}
main{max-width:1040px;margin:0 auto;padding:28px 20px 60px}h1{font-size:26px;margin:0 0 4px}h2{font-size:18px;margin:32px 0 10px}
p.sub{color:var(--mute);margin:0 0 20px}a{color:var(--chat)}code{font:13px ui-monospace,Consolas,monospace;background:#efecf3;padding:1px 4px;border-radius:4px}
form{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px}textarea{width:100%;font:inherit;padding:10px;border:1px solid var(--line);border-radius:8px;min-height:70px}
button{font:inherit;background:var(--chat);color:#fff;border:0;border-radius:8px;padding:8px 16px;cursor:pointer}.ex{display:flex;flex-wrap:wrap;gap:6px;margin:10px 0}
.ex button{background:#efecf3;color:var(--ink);font-size:13px;padding:5px 10px}table{border-collapse:collapse;width:100%;background:#fff;font-size:13.5px}
th,td{border-bottom:1px solid var(--line);padding:6px 8px;text-align:right;white-space:nowrap}th:first-child,td:first-child,th:nth-child(3){text-align:left}td.q{white-space:normal;text-align:left;max-width:380px}
.wf{background:#fff;border:1px solid var(--line);border-radius:10px;padding:12px;font-size:12.5px}.row{display:grid;grid-template-columns:240px 1fr 330px;gap:8px;align-items:center;min-height:22px}
.lbl{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-family:ui-monospace,Consolas,monospace}.track{position:relative;height:14px;background:#f3f1f6;border-radius:3px}
.bar{position:absolute;top:0;height:14px;border-radius:3px;min-width:2px}.meta{font-family:ui-monospace,Consolas,monospace;color:var(--mute);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.answer{background:#fff;border:1px solid var(--line);border-radius:10px;padding:14px;white-space:pre-wrap}.note{color:var(--mute);font-size:13px}
.kpi{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0}.kpi div{background:#fff;border:1px solid var(--line);border-radius:8px;padding:8px 12px}.kpi b{display:block;font-size:18px}
"""


def page(title, body):
    return (f"<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{html.escape(title)}</title><style>{CSS}</style></head><body><main>{body}</main></body></html>")


def waterfall(spans):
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
    total = max(t1 - t0, 1e-6)
    rows = []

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
        rows.append(f"<div class='row'><div class='lbl' style='padding-left:{depth * 14}px' title='{html.escape(s['name'])}'>{html.escape(s['name'])}</div>"
                    f"<div class='track'><div class='bar' style='left:{left:.2f}%;width:{width:.2f}%;background:{color}'></div></div>"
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
    rec = sorted(_recorded_runs(), key=lambda r: (r["qid"], r["profile"], r.get("ts", "")))
    summ = ""
    for p in ("v1", "v4"):
        rs = [r for r in rec if r["profile"] == p]
        if rs:
            summ += (f"<tr><td>all</td><td>{p}</td><td class='q'>mean of {len(rs)} runs, {sum(1 for r in rs if r.get('correct'))} correct</td>"
                     f"<td>{sum(r['totals']['steps'] for r in rs) / len(rs):.1f}</td><td>{sum(r['totals']['tool_calls'] for r in rs) / len(rs):.1f}</td>"
                     f"<td>{sum(r['totals']['input_tokens'] for r in rs) / len(rs):,.0f}</td><td>${sum(r['totals']['cost_usd'] for r in rs) / len(rs):.4f}</td>"
                     f"<td>{sum(r['totals']['wall_s'] for r in rs) / len(rs):.1f}s</td><td></td><td></td></tr>")
    rows = "".join(
        f"<tr><td>{r['qid']}</td><td>{r['profile']}</td><td class='q'>{html.escape(r['question'])}</td>"
        f"<td>{r['totals']['steps']}</td><td>{r['totals']['tool_calls']}</td><td>{r['totals']['input_tokens']:,}</td>"
        f"<td>${r['totals']['cost_usd']:.4f}</td><td>{r['totals']['wall_s']:.1f}s</td><td>{'yes' if r.get('correct') else 'no'}</td>"
        f"<td><a href='/trace/{r['trace_id']}'>trace</a></td></tr>" for r in rec)
    body = f"""
<h1>spelunk</h1>
<p class='sub'>An agent that answers questions about Sentry's Python SDK by reading its source (sentry-sdk 3.1.0), on Meta's
<code>muse-spark-1.3</code>. Every model call, tool call and token count goes to Sentry Agent Tracing. This page shows the same spans.</p>
<form method='post' action='/ask'><label for='q'><b>Ask about the sentry_sdk source</b></label>
<div class='ex'>{ex}</div><textarea id='q' name='q' maxlength='{MAX_Q}' required></textarea>
<p class='note'>One run at a time, about 10 to 40 seconds. Runs use the fixed agent (v4). {html.escape(msg)}</p><button>Run agent</button></form>
<h2>Recorded benchmark runs (v1 before the fixes, v4 after)</h2>
<table><tr><th>q</th><th>ver</th><th>question</th><th>steps</th><th>tools</th><th>input tok</th><th>cost</th><th>wall</th><th>correct</th><th></th></tr>{summ}{rows}</table>
<p class='note'>Source code: see the DEV post. Prices: Meta Model API standard rates, USD per 1M tokens: input 1.25, cached input 0.15, output 4.25.</p>"""
    return page("spelunk: agent tracing demo", body)


def trace_page(trace_id):
    live = trace_id in _live
    spans = _spans_for(trace_id, live)
    res = _live.get(trace_id)
    if res is None:
        res = next((r for r in _recorded_runs() if r["trace_id"] == trace_id), None)
    q = html.escape(res["question"]) if res else ""
    ans = html.escape(res["answer"]) if res else ""
    label = f"profile {res['profile']}" if res else ""
    body = (f"<p><a href='/'>&larr; back</a></p><h1>Trace <code>{trace_id[:16]}</code></h1>"
            f"<p class='sub'>{label} · conversation <code>{html.escape(res.get('conversation_id', '') if res else '')}</code></p>"
            f"<h2>Question</h2><div class='answer'>{q}</div>{kpis(spans) if spans else ''}<h2>Spans sent to Sentry</h2>{waterfall(spans)}"
            f"<p class='note'>Purple: <code>gen_ai.chat</code>. Green: <code>gen_ai.execute_tool</code>. Grey bars under a chat span are the HTTP requests.</p>"
            f"<h2>Answer</h2><div class='answer'>{ans}</div>")
    return page(f"trace {trace_id[:8]}", body)


def ask(question):
    question = question.strip()[:MAX_Q]
    if not question:
        return None, "Empty question."
    today = time.strftime("%Y-%m-%d")
    if _spent["day"] != today:
        _spent.update(day=today, usd=0.0)
    if _spent["usd"] >= DAILY_USD:
        return None, "Today's demo budget is used up. The recorded runs below still work."
    if not _run_lock.acquire(timeout=1):
        return None, "Another run is in progress. Try again in a minute."
    try:
        prof = PROFILES["v4"]
        res = run(question, prof)
        tracing.shutdown([res["trace_id"]])
        _spent["usd"] += res["totals"]["cost_usd"]
        _live[res["trace_id"]] = res
        return res, ""
    finally:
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
        elif path.startswith("/trace/"):
            tid = path.split("/")[2]
            if not all(c in "0123456789abcdef" for c in tid) or len(tid) != 32:
                status, body = "404 Not Found", page("not found", "<p>No such trace.</p>")
            else:
                body = trace_page(tid)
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
