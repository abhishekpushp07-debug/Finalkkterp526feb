"""Scale audit (plan 11 Dec 2026, Phase 1 B): the real database cost of every GET request of one company.
Mongo's own profiler is on only while this runs (preview DB) and is put back to its old level at the end.
Per request: queries, documents read vs returned, full-collection scans, query ms. Per query shape: how often, how heavy, which index.

  python3 scale_audit.py ST7301 <label>     -> /app/test_reports/safety_net/audit_<label>.json"""
import json
import re
import sys
import time
from collections import defaultdict
from datetime import datetime, timedelta, timezone

import requests

sys.path.insert(0, "/app/backend/tests")
from safety_net import COMPANIES, LOCAL, OUT, login_session, mongo, owner_phone, plan  # noqa: E402

SYSTEM = re.compile(r"\.(system\.|ca_tally_register_tmp)")


def shape(op):
    cmd = op.get("command") or {}
    pipe = cmd.get("pipeline")
    filt = pipe[0].get("$match") if isinstance(pipe, list) and pipe and isinstance(pipe[0], dict) and "$match" in pipe[0] else cmd.get("filter") or cmd.get("query") or {}
    keys = sorted(filt.keys()) if isinstance(filt, dict) else []
    kind = next((k for k in ("find", "aggregate", "count", "distinct", "findAndModify", "update", "insert", "delete", "getMore") if k in cmd), op.get("op"))
    return f"{op.get('ns', '').split('.', 1)[-1]}|{kind}|{','.join(keys)}|{(op.get('planSummary') or '')[:60]}"


def main(code, label):
    db = mongo()
    companies = {c.get("company_code") or c.get("code"): c["id"] for c in db.companies.find({}, {"id": 1, "company_code": 1, "code": 1})}
    cid = companies[code]
    phone = dict(COMPANIES)[code] or owner_phone(code)
    s = requests.Session()
    s.headers.update({"Authorization": login_session(code, phone).headers["Authorization"]})
    me = s.get(LOCAL + "/api/auth/me", timeout=30).json()
    jobs = plan(db, cid, me.get("id") or (me.get("user") or {}).get("id") or "")
    ledgers = [j for j in jobs if j.get("ledger")]
    jobs = [j for j in jobs if not j.get("ledger")] + ledgers[:15]
    before = db.command("profile", -1)
    db.command("profile", 2, slowms=0)
    per_request, shapes = {}, defaultdict(lambda: {"count": 0, "docs": 0, "keys": 0, "returned": 0, "ms": 0, "routes": set()})
    try:
        newest = db.system.profile.find_one(sort=[("ts", -1)])
        last = newest["ts"] if newest else datetime.now(timezone.utc) - timedelta(seconds=5)
        for job in jobs:
            t0 = time.perf_counter()
            r = s.get(LOCAL + job["path"], params=job["query"], timeout=90)
            took = (time.perf_counter() - t0) * 1000
            time.sleep(0.05)
            ops = list(db.system.profile.find({"ts": {"$gt": last}}).sort("ts", 1))
            if ops:
                last = ops[-1]["ts"]
            ops = [o for o in ops if not SYSTEM.search(o.get("ns", "")) and (o.get("op") != "command"
                   or any(k in (o.get("command") or {}) for k in ("aggregate", "count", "distinct", "findAndModify")))]
            row = {"status": r.status_code, "ms": round(took), "queries": len(ops), "docs_read": sum(o.get("docsExamined", 0) for o in ops),
                   "keys_read": sum(o.get("keysExamined", 0) for o in ops), "returned": sum(o.get("nreturned", 0) for o in ops),
                   "db_ms": sum(o.get("millis", 0) for o in ops), "collscans": sorted({o.get("ns", "").split(".", 1)[-1] for o in ops if "COLLSCAN" in (o.get("planSummary") or "")})}
            per_request[job["key"]] = row
            for o in ops:
                sh = shapes[shape(o)]
                sh["count"] += 1
                sh["docs"] += o.get("docsExamined", 0)
                sh["keys"] += o.get("keysExamined", 0)
                sh["returned"] += o.get("nreturned", 0)
                sh["ms"] += o.get("millis", 0)
                sh["routes"].add(job["path"].split("?")[0][:80])
    finally:
        db.command("profile", before.get("was", 0), slowms=before.get("slowms", 100))
    out = {"company": code, "requests": per_request, "shapes": {k: {**v, "routes": sorted(v["routes"])[:8], "n_routes": len(v["routes"])} for k, v in shapes.items()}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"audit_{label}.json").write_text(json.dumps(out, indent=0))
    rows = list(per_request.values())
    print(code, "requests", len(rows), "| queries", sum(r["queries"] for r in rows), "| docs read", sum(r["docs_read"] for r in rows),
          "| returned", sum(r["returned"] for r in rows), "| with COLLSCAN", sum(bool(r["collscans"]) for r in rows), "| profiler back to", before.get("was"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
