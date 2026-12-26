"""Ask one question.  usage: python ask.py [--profile v2] "question" """
import argparse, json
from spelunk import tracing
from spelunk.agent import PROFILES, run

ap = argparse.ArgumentParser()
ap.add_argument("question")
ap.add_argument("--profile", default="v2")
a = ap.parse_args()
mode = tracing.init()
res = run(a.question, PROFILES[a.profile])
delivered = tracing.shutdown([res["trace_id"]])
print(res["answer"])
print(json.dumps({"mode": mode, "root_span_delivered": delivered, "trace_id": res["trace_id"], **res["totals"]}, indent=1))
