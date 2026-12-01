"""Subcontract S0 (2026-12-02): read-only Before / After numbers of everything the Subcontract pockets must not change.
Run before and after every pocket:  python tests/tools/subcontract_snapshot.py > /app/memory/subcontract_snapshots/<name>.json
then compare:                      python tests/tools/subcontract_snapshot.py --compare a.json b.json"""
import asyncio
import json
import os
import sys

from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv("/app/backend/.env")
COMPANIES = ("ST7301", "WA2606", "JO2026")


async def sums(col, match, field):
    rows = await col.aggregate([{"$match": match}, {"$group": {"_id": None, "n": {"$sum": 1}, "s": {"$sum": {"$ifNull": [f"${field}", 0]}}}}]).to_list(1)
    return {"count": rows[0]["n"], "sum": round(rows[0]["s"], 2)} if rows else {"count": 0, "sum": 0}


async def company(db, cid):
    c = {"company_id": cid}
    return {
        "labour_register": await sums(db.labour_register, c, "total_amount"),
        "labour_register_active": await sums(db.labour_register, {**c, "status": "active"}, "total_amount"),
        "labour_register_billed": await sums(db.labour_register, {**c, "bill_id": {"$nin": [None, ""]}}, "total_amount"),
        "register_bills": await sums(db.bills, {**c, "source": "labour_register"}, "grand_total"),
        "kist_bills": await sums(db.bills, {**c, "source": "labour_kist"}, "grand_total"),
        "all_bills": await sums(db.bills, c, "grand_total"),
        "all_bills_retention": await sums(db.bills, c, "retention_amount"),
        "all_payments": await sums(db.payments, c, "amount"),
        "labour_deals": await sums(db.labour_deals, c, "fixed_total"),
        "wp_stage": await sums(db.wp_stage, c, "seq_no"),
        "service_rates": await sums(db.service_rates, c, "rate"),
        "labour_categories": await sums(db.labour_categories, c, "daily_rate"),
        "site_works": await sums(db.site_works, c, "seq_no"),
    }


async def snapshot():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    out = {}
    for code in COMPANIES:
        row = await db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
        if row:
            out[code] = await company(db, row["id"])
    return out


def compare(a, b):
    left, right = json.load(open(a)), json.load(open(b))
    changed = [(code, key, left[code][key], right.get(code, {}).get(key)) for code in left for key in left[code]
               if left[code][key] != right.get(code, {}).get(key)]
    for row in changed:
        print("CHANGED", *row)
    print("changed", len(changed))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--compare"]:
        compare(sys.argv[2], sys.argv[3])
    else:
        print(json.dumps(asyncio.run(snapshot()), indent=1))
