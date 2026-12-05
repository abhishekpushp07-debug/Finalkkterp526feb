"""Speed map (plan pocket 1): every GET route timed on its own, one call at a time, for one person.
First call after a fresh data revision = "cold" (nothing remembered); then 2 more calls = "warm" (median).
Server time comes from the Server-Timing header; size is the plain answer and its gzip size.
usage: speed_map.py CODE PHONE OUT.json [--cold]"""
import gzip
import json
import os
import re
import statistics
import sys
import time

import httpx
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/tests/tools")
from auth_session_helper import login_session
from p12_cross_company_probe import FIXED, PARAM_SOURCE

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
POLICIES = "/app/memory/speed/route_policies_snapshot.json"
QUERY = {"from_date": "2026-04-01", "to_date": "2026-12-05", "date_from": "2026-04-01", "date_to": "2026-12-05"}


def server_ms(r):
    m = re.search(r"dur=([\d.]+)", r.headers.get("server-timing", ""))
    return float(m.group(1)) if m else None


def main(code, phone, out, cold):
    cid = db.companies.find_one({"code": code}, {"_id": 0, "id": 1})["id"]
    ids = {"company_id": cid}
    for name, coll in PARAM_SOURCE.items():
        doc = db[coll].find_one({"company_id": cid, "id": {"$type": "string"}}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
        ids[name] = doc["id"] if doc else "probe"
    token = login_session(code, phone).headers["Authorization"]
    with open(POLICIES) as f:
        policies = json.load(f)
    routes = sorted(k.split(" ", 1)[1] for k, v in policies.items() if k.startswith("GET ") and v["kind"] in ("business", "self"))
    if cold:   # the platform's own "data changed" signal: every remembered report is rebuilt on its next read
        db.business_read_versions.update_one({"_id": cid}, {"$inc": {"revision": 1}}, upsert=True)
    rows = []
    with httpx.Client(timeout=180, headers={"Authorization": token, "Accept-Encoding": "identity"}) as client:
        for path in routes:
            url = "http://localhost:8001" + re.sub(r"\{([^}]+)\}", lambda m: ids.get(m.group(1)) or FIXED.get(m.group(1), "probe"), path)
            took, srv, last = [], [], None
            for _ in range(3):
                t = time.perf_counter()
                last = client.get(url, params=QUERY)
                took.append((time.perf_counter() - t) * 1000)
                srv.append(server_ms(last))
            body = last.content
            rows.append({"path": path, "status": last.status_code, "bytes": len(body), "gzip_bytes": len(gzip.compress(body, 6)),
                         "first_ms": round(took[0], 1), "warm_ms": round(statistics.median(took[1:]), 1),
                         "server_first_ms": srv[0], "server_warm_ms": statistics.median([s for s in srv[1:] if s is not None] or [0])})
    with open(out, "w") as f:
        json.dump({"company": code, "phone": phone, "cold": cold, "made_at": time.strftime("%Y-%m-%d %H:%M"), "routes": rows}, f, indent=1)
    ok = [r for r in rows if r["status"] < 400]
    warm = sorted(r["warm_ms"] for r in ok)
    print(code, phone, "routes", len(rows), "ok", len(ok), "warm p50", warm[len(warm) // 2], "p95", warm[int(len(warm) * .95)],
          "max", warm[-1], "| first > 1 s:", sum(r["first_ms"] > 1000 for r in ok))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3], "--cold" in sys.argv)
