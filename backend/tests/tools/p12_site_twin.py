"""Phase 12 site twin: does a site-limited person's answer change when every OTHER site's entries are taken away?
Any change = that answer depended on sites he may not see. Entries are only moved out of the company for the read
(company_id -> "site-hold:<cid>") and always put back (also written to /root/sal/p12/site_hold_<code>.json first).
usage: p12_site_twin.py snap CODE PHONE OUT | p12_site_twin.py twin CODE PHONE OUT | p12_site_twin.py restore CODE"""
import asyncio
import json
import os
import re
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests/tools")
os.chdir("/app/backend")
from rj_snap import clean, xlsx_cells, zip_texts  # noqa: E402

D = {"from_date": "2026-04-01", "to_date": "2026-12-05", "date_from": "2026-04-01", "date_to": "2026-12-05"}
SKIP = ("/api/employee-tracking", "/api/owner-app/v1/universal", "/api/universal-report", "/api/ci/", "/api/metrics", "/api/admin/",
        "/api/documents/status", "/api/audit-logs", "/api/global-audit", "/api/history")
OWN = {"site_id": "sites", "party_id": "parties", "bill_id": "bills", "payment_id": "payments", "challan_id": "challans",
       "item_id": "items", "staff_id": "salary_staff", "loan_id": "loans_v2", "receipt_id": "govt_receipts", "wallet_id": "roznamcha_wallets"}
FIXED = {"module": "bills", "fmt": "xlsx", "month": "2026-11", "key": "bills", "kind": "summary", "variant": "original",
         "section": "finance", "report_slug": "bills", "report_name": "summary", "report_id": "bank-book"}


async def person(code, phone):
    from deps import raw_db
    c = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    u = await raw_db.users.find_one({"company_id": c["id"], "phone": phone}, {"_id": 0})
    return c["id"], u


async def snap(code, phone, out):
    import httpx
    import server
    from auth import create_access_token
    from access_control.catalog import POLICIES
    from deps import raw_db
    cid, u = await person(code, phone)
    mine = u["assigned_site_ids"]
    ids = {}
    for name, coll in OWN.items():
        q = {"company_id": cid, "id": {"$in": mine}} if coll == "sites" else {"company_id": cid, "site_id": {"$in": mine}}
        doc = await raw_db[coll].find_one(q, {"_id": 0, "id": 1}, sort=[("id", 1)]) or await raw_db[coll].find_one({"company_id": cid}, {"_id": 0, "id": 1}, sort=[("id", 1)])
        ids[name] = doc["id"] if doc else "probe"
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=900)
    routes = sorted(p for (m, p), v in POLICIES.items() if m == "GET" and v["kind"] in ("business", "self") and not p.startswith(SKIP))
    data = {}
    for path in routes:
        url = re.sub(r"\{([^}]+)\}", lambda m: ids.get(m.group(1)) or FIXED.get(m.group(1), "probe"), path)
        try:
            r = await client.get(url, headers=h, params=D)
        except Exception as error:  # noqa: BLE001
            data[path] = {"error": type(error).__name__}
            continue
        if r.status_code != 200:
            data[path] = {"status": r.status_code}
        elif r.content[:2] == b"PK":
            data[path] = xlsx_cells(r.content) if "sheet" in r.headers.get("content-type", "") else zip_texts(r.content)
        elif r.content[:4] == b"%PDF":
            data[path] = {"pdf": True}
        else:
            try:
                data[path] = r.json()
            except ValueError:
                data[path] = {"text": r.text[:4000]}
    await client.aclose()
    json.dump(clean(data), open(out, "w"), sort_keys=True, default=str)
    print("saved", out, "reads", len(data), "ok", sum(1 for v in data.values() if not (isinstance(v, dict) and "status" in v)))


SITE_FIELDS = ("site_id", "source_site_id", "destination_site_id", "office_site_id")


async def hold_specs(cid, mine):
    """Entries that touch none of his sites: every site field it carries is another site (a transfer to his site stays)."""
    from deps import raw_db
    other = {"$and": [{"$or": [{f: {"$exists": False}}, {f: None}, {f: {"$nin": mine}}]} for f in SITE_FIELDS]
             + [{"$or": [{f: {"$type": "string"}} for f in SITE_FIELDS]}]}
    specs = {}
    for name in sorted(await raw_db.list_collection_names()):
        try:
            ids = await raw_db[name].distinct("_id", {"company_id": cid, **other})
        except Exception:  # noqa: BLE001
            continue
        if ids:
            specs[name] = ids
    return specs


async def restore(code):
    from bson import ObjectId
    from deps import raw_db
    saved = json.load(open(f"/root/sal/p12/site_hold_{code}.json"))
    cid = saved["company_id"]
    for name, ids in saved["held"].items():
        real = [ObjectId(i) if ObjectId.is_valid(i) else i for i in ids]
        back = await raw_db[name].update_many({"_id": {"$in": real}, "company_id": f"site-hold:{cid}"}, {"$set": {"company_id": cid}})
        print("put back", back.modified_count, "of", len(ids), name)


async def twin(code, phone, out):
    import server  # noqa: F401
    from deps import raw_db
    cid, u = await person(code, phone)
    specs = await hold_specs(cid, u["assigned_site_ids"])
    json.dump({"company_id": cid, "held": {k: [str(i) for i in v] for k, v in specs.items()}}, open(f"/root/sal/p12/site_hold_{code}.json", "w"))
    print("holding", {k: len(v) for k, v in specs.items()})
    try:
        for name, ids in specs.items():
            await raw_db[name].update_many({"_id": {"$in": ids}, "company_id": cid}, {"$set": {"company_id": f"site-hold:{cid}"}})
        await snap(code, phone, out)
    finally:
        await restore(code)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "snap":
        asyncio.run(snap(sys.argv[2], sys.argv[3], sys.argv[4]))
    elif cmd == "twin":
        asyncio.run(twin(sys.argv[2], sys.argv[3], sys.argv[4]))
    else:
        asyncio.run(restore(sys.argv[2]))
