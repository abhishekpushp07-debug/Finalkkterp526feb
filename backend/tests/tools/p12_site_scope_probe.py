"""Phase 12 probe: a person limited to some sites calls every GET route with another site's ids (path + filters) and with
no filter; no response may carry another site's entry numbers. Read-only (GET only).
usage: python3 p12_site_scope_probe.py CODE PHONE"""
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
from p12_cross_company_probe import FIXED, text_of  # noqa: E402

load_dotenv("/app/backend/.env")
BASE = "http://localhost:8001"
db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
NUMBERS = (("bills", "bill_no"), ("payments", "payment_no"), ("challans", "challan_no"), ("expenses", "expense_no"),
           ("govt_receipts", "receipt_no"), ("site_transfers_v2", "transfer_no"), ("roznamcha_expenses", "voucher_no"))
SITE_PARAMS = {"site_id": "sites", "bill_id": "bills", "payment_id": "payments", "challan_id": "challans", "expense_id": "expenses",
               "receipt_id": "govt_receipts", "entry_id": "bills", "entity_id": "bills", "transfer_id": "site_transfers_v2"}


async def main(code, phone):
    cid = db.companies.find_one({"code": code}, {"_id": 0, "id": 1})["id"]
    person = db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0, "assigned_site_ids": 1})
    mine = person["assigned_site_ids"]
    other = {"company_id": cid, "site_id": {"$nin": mine, "$type": "string"}}
    words = set()
    for coll, field in NUMBERS:
        for doc in db[coll].find(other, {"_id": 0, field: 1}):
            if isinstance(doc.get(field), str) and len(doc[field]) >= 4:
                words.add(doc[field])
    own = set()
    for coll, field in NUMBERS:
        own.update(d.get(field) for d in db[coll].find({"company_id": cid, "site_id": {"$in": mine}}, {"_id": 0, field: 1}))
    words -= own
    ids = {}
    for name, coll in SITE_PARAMS.items():
        query = {"company_id": cid, "id": {"$nin": mine}} if coll == "sites" else other
        doc = db[coll].find_one(query, {"_id": 0, "id": 1}, sort=[("created_at", -1)])
        ids[name] = doc["id"] if doc else "probe-missing"
    pattern = re.compile(r"(?<![\w/])(" + "|".join(re.escape(w) for w in sorted(words, key=len, reverse=True)) + r")(?![\w/])") if words else None
    token = login_session(code, phone).headers["Authorization"]
    policies = json.load(open("/root/sal/p12/live_policies.json"))
    routes = [k.split(" ", 1)[1] for k, v in policies.items() if k.startswith("GET ") and v["kind"] in ("business", "self")]
    query = {"site_id": ids["site_id"], "site_ids": ids["site_id"], "from_date": "2026-04-01", "to_date": "2026-12-05",
             "date_from": "2026-04-01", "date_to": "2026-12-05"}
    report = {"company": code, "phone": phone, "routes": len(routes), "canaries": len(words), "status": {}, "hits": [], "errors": []}
    sem = asyncio.Semaphore(6)

    async def call(client, path, with_query):
        url = BASE + re.sub(r"\{([^}]+)\}", lambda m: ids.get(m.group(1)) or FIXED.get(m.group(1), "probe"), path)
        async with sem:
            try:
                r = await client.get(url, params=query if with_query else None, headers={"Authorization": token})
            except Exception as exc:
                report["errors"].append({"path": path, "q": with_query, "error": type(exc).__name__})
                return
        report["status"][str(r.status_code)] = report["status"].get(str(r.status_code), 0) + 1
        if r.status_code >= 500:
            report["errors"].append({"path": path, "q": with_query, "status": r.status_code, "body": r.text[:200]})
        found = sorted(set(pattern.findall(text_of(r)))) if pattern and r.status_code == 200 else []
        if found:
            report["hits"].append({"path": path, "q": with_query, "found": found[:8]})

    async with httpx.AsyncClient(timeout=120) as client:
        for with_query in (False, True):
            await asyncio.gather(*(call(client, p, with_query) for p in routes))
    json.dump(report, open(f"/root/sal/p12/site_scope_{code}_{phone}.json", "w"), indent=1)
    print(json.dumps({k: report[k] for k in ("company", "routes", "canaries", "status")}), "hits", len(report["hits"]), "errors", len(report["errors"]))


asyncio.run(main(sys.argv[1], sys.argv[2]))
