"""T1 cleanup: remove the one TEST challan made by test_t1_rejected_probes_iter375 (by its id, found via its flagged receipt row)."""
import asyncio, os, sys
sys.path.insert(0, "/app/backend/tests")
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
from auth_session_helper import BASE_URL, login_session
load_dotenv("/app/backend/.env")


async def find():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    rows = await db.challans.find({"company_challan_no": {"$regex": "^TEST T1 SRC ROW"}}, {"_id": 0, "id": 1, "company_challan_no": 1, "challan_no": 1}).to_list(10)
    return rows

rows = asyncio.run(find())
print(rows)
o = login_session("ST7301", "9111107301")
for r in rows:
    d = o.delete(f"{BASE_URL}/api/challans/{r['id']}")
    print("DELETE", r["id"], d.status_code, d.text[:200])


async def after():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    for r in rows:
        print("challan", await db.challans.find_one({"id": r["id"]}, {"_id": 0, "id": 1, "is_deleted": 1, "deleted_at": 1}),
              "stock row", await db.stock_transactions.find_one({"source_challan_id": r["id"]}, {"_id": 0, "id": 1, "checked_status": 1}))
asyncio.run(after())
