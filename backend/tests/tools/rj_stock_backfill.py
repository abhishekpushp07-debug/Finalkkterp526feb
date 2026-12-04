"""Phase 2.5 one-off (Preview test data): bills / challans final Rejected before pocket 2.5 still hold their material in site stock.
Take it out the same way a new final Reject does; where the material was already used, leave it and say so.
Usage: python tests/tools/rj_stock_backfill.py [--apply]"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(__file__), "..", "..", ".env"))
from fastapi import HTTPException  # noqa: E402

from deps import db  # noqa: E402
import stock_rejects  # noqa: E402


async def main(apply):
    for module in ("challans", "bills"):
        async for entry in db[module].find({"checked_status": "rejected"}, {"_id": 0}):
            ref = entry.get("challan_no") or entry.get("bill_no")
            user = {"company_id": entry["company_id"]}
            if not await stock_rejects.live_receipt(user["company_id"], module, entry):
                continue
            try:
                await stock_rejects.guard(user, module, entry, "rejected")
                if apply:
                    await stock_rejects.follow(user, module, entry, "rejected")
                print(module, ref, "taken out of stock" if apply else "would be taken out")
            except HTTPException as error:
                print(module, ref, "left (material used):", error.detail)


asyncio.run(main("--apply" in sys.argv))
