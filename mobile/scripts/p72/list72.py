"""Phase 71/72: the screens of one group to picture (test-side) → /tmp/p<g>/screens.json. A view opens from its main
report's दिखाओ chip; a choice-first report opens with its first recorded choice. usage: python3 scripts/p72/list72.py [72]"""
import json
import os
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "p70"))
from sense70 import variants  # noqa: E402
from snap70 import screens  # noqa: E402

G = int(sys.argv[1]) if len(sys.argv) > 1 else 72
out = []
for g, _, rid, name, kind, parent in screens():
    if g != G:
        continue
    base = parent if kind == "view" else rid
    key = (variants(base) or [(None, None)])[0][0] or ""
    q = key.split("?", 1)[1] if "?" in key else ""
    p = dict(x.split("=", 1) for x in q.split("&")) if q else None
    out.append({"name": rid, "path": f"/report/{base}" + (f"?p={quote(json.dumps(p))}" if p else ""), "chip": rid if kind == "view" else None})
os.makedirs(f"/tmp/p{G}", exist_ok=True)
json.dump(out, open(f"/tmp/p{G}/screens.json", "w"), indent=1)
print(len(out), "screens")
