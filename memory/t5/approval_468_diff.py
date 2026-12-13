"""R-BUG-468 proof on the same data: the report with the old button rule vs the new one (in-process, read-only)."""
import asyncio
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import approval_reports  # noqa: E402
import deps  # noqa: E402

KEYS = ("check_module", "check_id", "check_label", "check_mine", "check_first_mine")


async def owner(code):
    co = await deps.raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    return await deps.raw_db.users.find_one({"company_id": co["id"], "is_owner": True}, {"_id": 0, "password_hash": 0})


async def main():
    for code in ("ST7301", "WA2606"):
        user = await owner(code)
        new = await approval_reports.approval_workflow(user, end="2026-12-01")
        approval_reports.PENDING = ("unchecked", "flagged", "checked", "rejected")
        old = await approval_reports.approval_workflow(user, end="2026-12-01")
        approval_reports.PENDING = ("unchecked", "flagged")
        a, b = new["sections"]["waiting"], old["sections"]["waiting"]
        strip = lambda x: {k: v for k, v in x.items() if k not in KEYS}  # noqa: E731
        print(code, "rows", len(b), "->", len(a), "rest identical", sum(strip(x) == strip(y) for x, y in zip(a, b)),
              "buttons", sum(bool(x.get("check_module")) for x in b), "->", sum(bool(x.get("check_module")) for x in a),
              "summary same", new["sections"]["summary"] == old["sections"]["summary"])


asyncio.run(main())
