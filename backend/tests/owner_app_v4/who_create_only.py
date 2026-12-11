"""Read-only: people of ST7301 / WA2606 who may create an entry type without viewing it (pipeline 4.1 Create Without View tests)."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
from motor.motor_asyncio import AsyncIOMotorClient  # noqa: E402

from access_control.service import load_access  # noqa: E402

PAIRS = {"daily-kharch": "finance.expense", "payment": "finance.payment", "challan": "operations.challan", "bill": "finance.bill",
         "govt-receipt": "finance.receipt", "p2": "finance.p2"}


async def main():
    db = AsyncIOMotorClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    for code in ("ST7301", "WA2606"):
        c = await db.companies.find_one({"code": code})
        async for u in db.users.find({"company_id": c["id"], "is_owner": {"$ne": True}}, {"_id": 0}):
            keys = set((await load_access(db, u))["permission_keys"])
            only = [k for k, p in PAIRS.items() if f"{p}.create" in keys and f"{p}.view" not in keys]
            views = [k for k, p in PAIRS.items() if f"{p}.view" in keys]
            print(code, u["id"], u.get("name"), u.get("status"), "| create-only:", only, "| views:", views, "| sites:", len(u.get("assigned_site_ids") or []))


asyncio.run(main())
