"""Speed map, database trips (plan pocket 1): how many MongoDB operations one request makes, every GET route, one at a time.
Preview's database sits on the same machine (a trip costs ~0.1 ms); Live's database is across the network, so on Live every
trip costs a full network round trip. Fewer trips = faster Live. Uses the database profiler for the run only, then switches it off.
usage: speed_ops.py CODE PHONE OUT.json"""
import json
import os
import re
import sys
import time
from datetime import UTC, datetime, timedelta

import httpx
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/tests/tools")
from auth_session_helper import login_session
from p12_cross_company_probe import FIXED, PARAM_SOURCE
from speed_map import POLICIES, QUERY

load_dotenv("/app/backend/.env")
NAME = os.environ["DB_NAME"]
db = MongoClient(os.environ["MONGO_URL"])[NAME]


def ops_between(start, end):
    rows = db.system.profile.find({"ts": {"$gte": start, "$lte": end}},
                                  {"_id": 0, "ns": 1, "planSummary": 1, "docsExamined": 1, "keysExamined": 1, "nreturned": 1})
    out, scans = {}, []
    for r in rows:
        coll = r.get("ns", "").split(".", 1)[-1]
        if coll.startswith("system."):
            continue
        out[coll] = out.get(coll, 0) + 1
        plan, docs = str(r.get("planSummary", "")), r.get("docsExamined", 0)
        if docs > 500 and ("COLLSCAN" in plan or docs > 20 * max(r.get("nreturned", 0), 1)):   # read far more than it used
            scans.append({"coll": coll, "plan": plan[:120], "docs": docs, "keys": r.get("keysExamined", 0), "ret": r.get("nreturned", 0)})
    return out, scans


def main(code, phone, path_out):
    cid = db.companies.find_one({"code": code}, {"_id": 0, "id": 1})["id"]
    ids = {"company_id": cid}
    for name, coll in PARAM_SOURCE.items():
        doc = db[coll].find_one({"company_id": cid, "id": {"$type": "string"}}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
        ids[name] = doc["id"] if doc else "probe"
    token = login_session(code, phone).headers["Authorization"]
    with open(POLICIES) as f:
        policies = json.load(f)
    routes = sorted(k.split(" ", 1)[1] for k, v in policies.items() if k.startswith("GET ") and v["kind"] in ("business", "self"))
    db.command("profile", 0)
    db.system.profile.drop()
    db.create_collection("system.profile", capped=True, size=256 * 1024 * 1024)
    db.command("profile", 2, slowms=0)
    rows = []
    try:
        with httpx.Client(timeout=180, headers={"Authorization": token}) as client:
            for path in routes:
                url = "http://localhost:8001" + re.sub(r"\{([^}]+)\}", lambda m: ids.get(m.group(1)) or FIXED.get(m.group(1), "probe"), path)
                client.get(url, params=QUERY)   # warm: remembered answers in place, like a person's second open
                time.sleep(0.05)
                start = datetime.now(UTC) - timedelta(milliseconds=5)
                r = client.get(url, params=QUERY)
                time.sleep(0.05)
                per, scans = ops_between(start, datetime.now(UTC))
                rows.append({"path": path, "status": r.status_code, "ops": sum(per.values()), "by_collection": per, "scans": scans})
    finally:
        db.command("profile", 0)
        db.system.profile.drop()
    with open(path_out, "w") as f:
        json.dump({"company": code, "phone": phone, "made_at": time.strftime("%Y-%m-%d %H:%M"), "routes": rows}, f, indent=1)
    ok = sorted((r for r in rows if r["status"] < 400), key=lambda r: r["ops"])
    print(code, "routes", len(rows), "ok", len(ok), "ops median", ok[len(ok) // 2]["ops"], "p95", ok[int(len(ok) * .95)]["ops"], "max", ok[-1]["ops"], ok[-1]["path"])


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3])
