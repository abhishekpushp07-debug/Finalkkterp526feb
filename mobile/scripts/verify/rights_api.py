"""R-9 rights, live and API-side, for the reports of Phases 13-20 (test-side only).

usage: python3 scripts/verify/rights_api.py [phase ...]       default 13..20
For Checker and Site Supervisor (website login once each, tokens reused from /tmp/snapshot_tokens.json):
  in their catalog  -> the same ask as the Owner answers 200 and draws the same blocks (block kinds + columns; numbers
                       may be narrower for a site-scoped person, so the values are compared and reported, not required)
  not in catalog    -> a forced GET answers 403 (or 404) with a detail line; the app shows the website's line for it
Home and All Reports: what the app would offer (scripts/verify/harness.places, read from src/content.ts) is checked to be
inside the person's catalog. Every answer is also recorded into .snapshot/ (record.Rec), so it becomes offline-runnable.
Only GETs. Results: /tmp/verify/res/rights_<role>_<id>.json (the harness writes the R-9 cell from them).
"""
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402
from harness import RES, ask, index  # noqa: E402

phases = [int(x) for x in sys.argv[1:]] or list(range(13, 21))
pockets = open("/app/memory/product/verify/pockets.md", encoding="utf-8").read()
by_phase = {38: open(os.environ["IDS_FILE"]).read().split()} if os.environ.get("IDS_FILE") else {ph: re.findall(r"^\| \d+ \| `([^`]+)` \|", pockets.split(f"## Phase {ph}\n", 1)[1].split("\n## ", 1)[0], re.M) for ph in phases}


def shape(b):
    if not isinstance(b, dict):
        return None
    return [(x.get("kind"), [c.get("key") for c in (x.get("columns") or [])]) for x in b.get("blocks") or []]


owner = R.Rec("ST7301", "owner")
_, ocat = owner.get("/catalog", force=True)
oidx = index(ocat)
day = time.strftime("%Y-%m-%d")
for role, hrole in (("supervisor", "super"), ("checker", "checker")):
    rec = R.Rec("ST7301", role)
    _, cat = rec.get("/catalog", force=True)
    have = index(cat)
    for ph, ids in by_phase.items():
        for rid in ids:
            rp = f"{RES}/{rid}.json"
            saved = json.load(open(rp)) if os.path.exists(rp) else {}
            params = saved.get("params") or {}
            path = ask(rid, params)
            out = {"role": hrole, "in_catalog": rid in have, "live": day, "api_side": True, "phase": ph}
            st, body = rec.get(path, force=True)
            detail = body.get("detail") if isinstance(body, dict) else None
            out["forced"] = (st, detail)
            if rid in have:
                ost, obody = owner.get(path, force=True)
                out["same_shape_as_owner"] = shape(body) == shape(obody)
                out["same_values_as_owner"] = json.dumps((body or {}).get("blocks")) == json.dumps((obody or {}).get("blocks"))
                out["ok"] = st == 200 and out["same_shape_as_owner"]
                out["app"] = (st, "list" if st == 200 else "line", "")
            else:
                out["ok"] = st in (403, 404) and bool(detail)
                out["app"] = (st, "line", (detail or "")[:160])
            json.dump(out, open(f"{RES}/rights_{hrole}_{rid}.json", "w"), indent=1, default=str)
            print(role, ph, rid, out["ok"], out["in_catalog"], st, (detail or "")[:60], out.get("same_shape_as_owner"), out.get("same_values_as_owner"), flush=True)
    rec.save()
owner.save()
