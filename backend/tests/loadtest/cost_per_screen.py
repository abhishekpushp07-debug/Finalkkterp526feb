"""Database cost of each routine screen for one LOADTEST company (profiler on only while this runs, then put back).
  python3 cost_per_screen.py <company_index> [owner|staff]"""
import json
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone

import requests

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
import fixture  # noqa: E402
from driver import BASE, PATHS  # noqa: E402

if __name__ == "__main__":
    db = fixture.mongo()
    m = json.loads(open("/app/test_reports/loadtest/manifest.json").read())
    c = m["companies"][int(sys.argv[1])]
    tok = fixture.tokens({"companies": [c]})[c["id"]]
    token = tok[1] if len(sys.argv) > 2 and sys.argv[2] == "staff" and len(tok) > 1 else tok[0]
    head = {"Authorization": "Bearer " + token}
    for p in PATHS:
        requests.get(BASE + p, headers=head, timeout=60)
    old = db.command("profile", -1)
    rows = []
    try:
        db.command("profile", 2, slowms=0)
        for p in PATHS:
            start = datetime.now(timezone.utc) - timedelta(milliseconds=5)
            t0 = time.perf_counter()
            r = requests.get(BASE + p, headers=head, timeout=60)
            ms = (time.perf_counter() - t0) * 1000
            time.sleep(0.3)
            ops = [o for o in db.system.profile.find({"ts": {"$gte": start}}) if not o.get("ns", "").endswith("system.profile")]
            shapes = Counter(f"{o.get('ns', '').split('.', 1)[-1]}:{o.get('op')}" for o in ops)
            rows.append({"path": p, "status": r.status_code, "ms": round(ms), "queries": len(ops), "docs_examined": sum(o.get("docsExamined", 0) for o in ops),
                         "keys_examined": sum(o.get("keysExamined", 0) for o in ops), "returned": sum(o.get("nreturned", 0) for o in ops),
                         "db_ms": sum(o.get("millis", 0) for o in ops), "scans": sum(1 for o in ops if "COLLSCAN" in (o.get("planSummary") or "")),
                         "top": shapes.most_common(6), "bytes": len(r.content)})
    finally:
        db.command("profile", old.get("was", 0), slowms=old.get("slowms", 100))
    for row in rows:
        print(json.dumps(row))
    print("profiler back to", db.command("profile", -1).get("was"))
