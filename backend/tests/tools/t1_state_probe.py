"""T1 read-only probe of ST7301 state for iter375 testing."""
import asyncio, os
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
load_dotenv("/app/backend/.env")


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    co = await db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
    cid = co["id"]
    print("cid", cid)
    async for r in db.govt_receipts.find({"company_id": cid}, {"_id": 0, "id": 1, "receipt_no": 1, "checked_status": 1, "kind": 1, "receipt_type": 1, "gross_amount": 1}).sort("receipt_no", 1):
        print("GR", r)
    async for r in db.other_income_entries.find({"company_id": cid}, {"_id": 0, "id": 1, "checked_status": 1, "amount": 1, "entry_no": 1}).limit(30):
        print("OI", r)
    for b in ("4e17b173-3723-4010-9ff8-40a34c2f7e84", "4a52772f-b939-41bc-b367-5213d80fd384"):
        bill = await db.bills.find_one({"id": b}, {"_id": 0, "bill_no": 1, "checked_status": 1, "withholding_remittances": 1, "individual_tds_amount": 1})
        print("BILL", bill)
    n = 0
    for coll in await db.list_collection_names():
        try:
            c = await db[coll].count_documents({"company_id": cid, "checked_status": "flagged"})
        except Exception:
            continue
        if c:
            print("FLAGGED", coll, c)
    async for r in db.stock_transactions.find({"company_id": cid, "checked_status": "rejected"}, {"_id": 0, "id": 1, "txn_no": 1, "txn_type": 1, "source_challan_id": 1, "source_rejected": 1}).limit(10):
        print("ST-REJ", r)
    r = await db.stock_transactions.find_one({"company_id": cid, "source_challan_id": {"$exists": True, "$ne": None}, "checked_status": {"$in": [None, "unchecked"]}}, {"_id": 0, "id": 1, "txn_no": 1, "source_challan_id": 1, "checked_status": 1})
    print("ST-SRC-UNCHECKED", r)
    r = await db.stock_transactions.find_one({"company_id": cid, "source_challan_id": {"$exists": True, "$ne": None}, "checked_status": "flagged"}, {"_id": 0, "id": 1, "txn_no": 1, "source_challan_id": 1, "checked_status": 1, "flagged_by": 1})
    print("ST-SRC-FLAGGED", r)
    print([c for c in await db.list_collection_names() if "remit" in c or "withhold" in c or "income" in c])

asyncio.run(main())
