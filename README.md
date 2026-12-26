# spelunk

[![One v1 run in seconds and in dollars: two file reads take 4 ms, the model calls that carry their text cost $0.12](docs/cover.png)](https://chanjoongx--spelunk-web.us-east.modal.run/trace/1288905c68fb4c82a0f152c89f5dc3ae)

An agent that answers questions about a Python code base by reading the source, traced with [Sentry Agent Tracing](https://docs.sentry.io/platforms/python/agent-tracing/). By default it reads the installed `sentry_sdk` package (sentry-sdk 3.1.0), so the agent reads the SDK that traces it.

Live demo: https://chanjoongx--spelunk-web.us-east.modal.run ([v1 and v5 side by side](https://chanjoongx--spelunk-web.us-east.modal.run/compare/q3))

- Model: Meta `muse-spark-1.3` through the Meta Model API (OpenAI-compatible Chat Completions, `https://api.meta.ai/v1`)
- Tools: `list_dir`, `grep`, `read_file` (read-only, confined to the source root)
- Spans: `gen_ai.invoke_agent` per question, `gen_ai.chat` per model call (tokens, cached tokens, reasoning tokens, cost), `gen_ai.execute_tool` per tool call

## Run

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

export MODEL_API_KEY=...         # Meta Model API key
export SENTRY_DSN=...            # optional; without it spans go to runs/spans.jsonl only

python ask.py "Which environment variable makes the SDK print every envelope it sends?"
python bench.py v5 --repeat 3    # the six graded questions in questions.json
python web.py                    # demo page on http://127.0.0.1:8765
```

On Windows, set the two variables with `$env:MODEL_API_KEY = "..."` (PowerShell) or `set MODEL_API_KEY=...` (cmd).

These need no key, only the recorded runs in this repository:

```bash
python analyze.py                                      # tables of the first benchmark
python report.py tree 1288905c68fb4c82a0f152c89f5dc3ae  # text waterfall of the run on the cover
```

Tables of the runs that were sent to Sentry:

```bash
export SPELUNK_MODE=sentry SPELUNK_SPAN_LOG=runs/online_spans.jsonl SPELUNK_BENCH_LOG=runs/online_bench.jsonl
python analyze.py
```

Profiles (`spelunk/agent.py`):

| profile | change |
|---|---|
| v1 | first version: `read_file` returns the whole file, `grep` up to 200 matches |
| v2 | `read_file` takes a line range (max 120 lines), `grep` max 40 matches |
| v3 | v2 plus shrinking older tool results (rejected: lower cache share, re-reads) |
| v4 | v2 plus a stop rule: after 8 model calls, ask for the answer without tools |
| v5 | v4, but the final call keeps the tool list in the request, so the cached prompt prefix still matches |

## Files

- `spelunk/tracing.py`: `sentry_sdk.init`, `LocalTransport` (no DSN: spans to a JSONL file), `TeeTransport` (DSN: send and keep a copy), `shutdown()` (flush until each root span is written)
- `spelunk/llm.py`: one `gen_ai.chat` span per model call, prices, cost attributes
- `spelunk/agent.py`: the loop, `gen_ai.invoke_agent` and `gen_ai.execute_tool` spans, profiles
- `spelunk/tools.py`: the three tools
- `web.py`, `modal_app.py`: demo page (standard library WSGI) and its Modal deployment
- `runs/spans.jsonl`, `bench.jsonl`, `results.md`: the first benchmark (v1 to v4), run without a DSN
- `runs/online_spans.jsonl`, `online_bench.jsonl`, `results_sentry.md`: the runs that were sent to Sentry (v1, v4, v5)

Uses [sentry-python](https://github.com/getsentry/sentry-python) (MIT) as both the tracer and the code being read, and the [openai](https://github.com/openai/openai-python) client.
