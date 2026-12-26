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
    .add_local_file(str(HERE / "runs" / "bench.jsonl"), "/root/runs/bench.jsonl")
    .add_local_file(str(HERE / "runs" / "spans.jsonl"), "/root/runs/spans.jsonl")
)

app = modal.App("spelunk")


@app.function(image=image, secrets=[modal.Secret.from_name("spelunk")], max_containers=1, timeout=300,
              scaledown_window=300)
@modal.concurrent(max_inputs=8)
@modal.wsgi_app()
def web():
    import sys
    sys.path.insert(0, "/root")
    from web import make_app
    return make_app()
