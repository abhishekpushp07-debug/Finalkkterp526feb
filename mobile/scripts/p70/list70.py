"""Phase 70: the Finance screens to picture (test-side). A view opens from its main report's दिखाओ chip; a choice-first
report opens with one recorded choice (the first bank, the longest recorded ledger). → /tmp/p70/screens.json"""
import json
import os
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from snap70 import screens  # noqa: E402

CHOICE = {"bank-book": {"bank": "655a7ef4-1c96-4f8e-9ea6-37d462d5d757"}, "ledger": {"party": "eb0dc94d-18a1-472a-8a02-7126817327d2"}}


def path(rid):
    p = CHOICE.get(rid)
    return f"/report/{rid}" + (f"?p={quote(json.dumps(p))}" if p else "")


out = []
for g, _, rid, name, kind, parent in screens():
    if g == 70:
        out.append({"name": rid, "path": path(parent if kind == "view" else rid), "chip": rid if kind == "view" else None})
out.append({"name": "ledger.choice", "path": "/report/ledger", "chip": None})
os.makedirs("/tmp/p70", exist_ok=True)
json.dump(out, open("/tmp/p70/screens.json", "w"), indent=1)
print(len(out), "screens")
