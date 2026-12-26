"""Deploy the demo page on Modal:  modal deploy modal_app.py

Needs a Modal secret named "spelunk" with MODEL_API_KEY (Meta Model API) and SENTRY_DSN.
"""
from pathlib import Path

import modal

HERE = Path(__file__).resolve().parent

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install_from_requirements(str(HERE / "requirements.txt"))
    .env({"SPELUNK_SPAN_LOG": "/tmp/live_spans.jsonl", "SPELUNK_ENV": "demo", "SPELUNK_DAILY_USD": "3.0"})
    .add_local_dir(str(HERE / "spelunk"), "/root/spelunk")
    .add_local_file(str(HERE / "web.py"), "/root/web.py")
    .add_local_file(str(HERE / "runs" / "online_bench.jsonl"), "/root/runs/online_bench.jsonl")
    .add_local_file(str(HERE / "runs" / "online_spans.jsonl"), "/root/runs/online_spans.jsonl")
)

app = modal.App("spelunk")
budget = modal.Dict.from_name("spelunk-budget", create_if_missing=True)


@app.function(image=image, secrets=[modal.Secret.from_name("spelunk")], max_containers=1, timeout=300,
              scaledown_window=300)
@modal.concurrent(max_inputs=8)
@modal.wsgi_app()
def web():
    import sys
    sys.path.insert(0, "/root")
    import web as site
    site.budget = budget  # keep the daily cap across container restarts
    return site.make_app()
