"""Phase 12 sweep: the Owner calls every GET route with his own ids; no 5xx, no raw Mongo _id / ObjectId in any JSON answer.
usage: p12_owner_sweep.py CODE PHONE"""
import asyncio
import json
import os
import re
import sys

import httpx
from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/tests/tools")
from auth_session_helper import login_session  # noqa: E402
from p12_cross_company_probe import FIXED, PARAM_SOURCE  # noqa: E402

load_dotenv("/app/backend/.env")
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
RAW_ID = re.compile(r'"_id"\s*:|ObjectId\(')


def has_raw_id(value):
    if isinstance(value, dict):
        return "_id" in value or any(has_raw_id(v) for v in value.values())
    if isinstance(value, list):
        return any(has_raw_id(v) for v in value[:200])
    return False


async def main(code, phone):
    cid = db.companies.find_one({"code": code}, {"_id": 0, "id": 1})["id"]
    ids = {}
    for name, coll in PARAM_SOURCE.items():
        doc = db[coll].find_one({"company_id": cid, "id": {"$type": "string"}}, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
        ids[name] = doc["id"] if doc else "probe"
    ids["company_id"] = cid
    token = login_session(code, phone).headers["Authorization"]
    policies = json.load(open("/root/sal/p12/live_policies.json"))
    routes = [k.split(" ", 1)[1] for k, v in policies.items() if k.startswith("GET ") and v["kind"] in ("business", "self")]
    query = {"from_date": "2026-04-01", "to_date": "2026-12-05", "date_from": "2026-04-01", "date_to": "2026-12-05"}
    report = {"company": code, "routes": len(routes), "status": {}, "five_xx": [], "raw_id": [], "slow": []}
    sem = asyncio.Semaphore(4)

    async def call(client, path):
        url = "http://localhost:8001" + re.sub(r"\{([^}]+)\}", lambda m: ids.get(m.group(1)) or FIXED.get(m.group(1), "probe"), path)
        async with sem:
            try:
                r = await client.get(url, params=query, headers={"Authorization": token})
            except Exception as exc:  # noqa: BLE001
                report["five_xx"].append({"path": path, "error": type(exc).__name__})
                return
        report["status"][str(r.status_code)] = report["status"].get(str(r.status_code), 0) + 1
        if r.elapsed.total_seconds() > 8:
            report["slow"].append({"path": path, "seconds": round(r.elapsed.total_seconds(), 1)})
        if r.status_code >= 500:
            report["five_xx"].append({"path": path, "status": r.status_code, "body": r.text[:200]})
        elif "json" in r.headers.get("content-type", ""):
            try:
                if has_raw_id(r.json()):
                    report["raw_id"].append(path)
            except ValueError:
                pass
        elif RAW_ID.search(r.text[:20000] if "text" in r.headers.get("content-type", "") else ""):
            report["raw_id"].append(path)

    async with httpx.AsyncClient(timeout=180) as client:
        await asyncio.gather(*(call(client, p) for p in routes))
    json.dump(report, open(f"/root/sal/p12/owner_sweep_{code}.json", "w"), indent=1)
    print(json.dumps({k: report[k] for k in ("company", "routes", "status")}), "5xx", len(report["five_xx"]), "raw_id", len(report["raw_id"]), "slow", len(report["slow"]))


asyncio.run(main(sys.argv[1], sys.argv[2]))
