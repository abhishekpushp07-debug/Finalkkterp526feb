"""User-approved (2026-11-14) preview cleanup: hard-delete listed test companies. Usage: python cleanup_preview_companies.py [--apply]"""
import asyncio, os, sys, json
from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv

load_dotenv('/app/backend/.env')
DELETE_CODES = ["LO2600", "XX0000", "GC0001", "TE4676", "TE7134", "TE1475", "IT5105", "PE9301"]
KEEP_CODES = ["FU1750", "JO2026"]


async def main(apply):
    db = AsyncIOMotorClient(os.environ['MONGO_URL'])[os.environ['DB_NAME']]
    comps = await db.companies.find({"code": {"$in": DELETE_CODES}}, {"_id": 0, "id": 1, "code": 1, "name": 1}).to_list(None)
    keep = await db.companies.find({"code": {"$in": KEEP_CODES}}, {"_id": 0, "id": 1}).to_list(None)
    ids = [c["id"] for c in comps]
    assert len(keep) == 2 and not set(ids) & {k["id"] for k in keep}
    keep_before = {}
    report = {"companies": comps, "collections": {}}
    for name in sorted(await db.list_collection_names()):
        if name.startswith("system."):
            continue
        n = await db[name].count_documents({"company_id": {"$in": ids}})
        keep_before[name] = await db[name].count_documents({"company_id": {"$in": [k["id"] for k in keep]}})
        if n:
            report["collections"][name] = n
            if apply:
                await db[name].delete_many({"company_id": {"$in": ids}})
    if apply:
        await db.companies.delete_many({"id": {"$in": ids}})
        for name, n in keep_before.items():
            after = await db[name].count_documents({"company_id": {"$in": [k["id"] for k in keep]}})
            assert after == n, (name, n, after)
    report["total_docs"] = sum(report["collections"].values())
    report["applied"] = apply
    print(json.dumps(report, indent=1))


asyncio.run(main("--apply" in sys.argv))
