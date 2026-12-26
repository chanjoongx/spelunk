"""Sentry setup for spelunk.

With SENTRY_DSN set, spans go to Sentry and are also appended to a local JSONL file.
Without it, spans only go to the local file, so the instrumentation can be checked offline.
"""
import json
import os
import threading
from pathlib import Path

import sentry_sdk
from sentry_sdk.integrations.openai import OpenAIIntegration
from sentry_sdk.transport import HttpTransport, Transport

SPAN_LOG = Path(os.environ.get("SPELUNK_SPAN_LOG", Path(__file__).resolve().parent.parent / "runs" / "spans.jsonl"))
OFFLINE_DSN = "https://offline@localhost.invalid/0"  # never contacted: LocalTransport replaces HTTP
_lock = threading.Lock()


def _append_spans(envelope):
    rows = []
    for item in envelope.items:
        if item.headers.get("type") != "span":
            continue
        payload = item.payload.json or json.loads(item.payload.bytes)
        rows.extend(payload.get("items", []))
    if not rows:
        return
    SPAN_LOG.parent.mkdir(parents=True, exist_ok=True)
    with _lock, SPAN_LOG.open("a", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


class LocalTransport(Transport):
    """Writes every span to SPAN_LOG and sends nothing over the network."""

    def capture_envelope(self, envelope):
        _append_spans(envelope)


class TeeTransport(HttpTransport):
    """Sends to Sentry as usual and keeps a local copy of each span."""

    def capture_envelope(self, envelope):
        _append_spans(envelope)
        super().capture_envelope(envelope)


def _roots_written(trace_ids):
    if not SPAN_LOG.exists():
        return False
    want = set(trace_ids)
    with SPAN_LOG.open(encoding="utf-8") as f:
        for line in f:
            if '"is_segment": true' in line:
                tid = json.loads(line)["trace_id"]
                want.discard(tid)
                if not want:
                    return True
    return not want


def shutdown(trace_ids, timeout=10.0):
    """Flush, then make sure each trace's root span really reached the transport.

    In 2 of my first 13 benchmark runs the last trace of the process lost its final spans, root included,
    although flush() had been called. Waiting until the local copy shows the root span fixed it.
    """
    import time
    deadline = time.monotonic() + timeout
    sentry_sdk.flush()
    while not _roots_written(trace_ids) and time.monotonic() < deadline:
        time.sleep(0.2)
        sentry_sdk.flush()
    ok = _roots_written(trace_ids)
    sentry_sdk.flush(timeout=timeout)  # lets the HTTP transport drain its queue when a DSN is set
    return ok


def init():
    dsn = os.environ.get("SENTRY_DSN", "").strip()
    sentry_sdk.init(
        dsn=dsn or OFFLINE_DSN,
        transport=TeeTransport if dsn else LocalTransport,
        traces_sample_rate=1.0,
        server_name="spelunk",
        environment=os.environ.get("SPELUNK_ENV", "local"),
        release="spelunk@0.2.0",
        # The model client is the openai package pointed at Meta's endpoint. The spans are
        # written by hand in llm.py so the provider is recorded as "meta" and cost is exact.
        disabled_integrations=[OpenAIIntegration()],
    )
    return "sentry" if dsn else "offline"
