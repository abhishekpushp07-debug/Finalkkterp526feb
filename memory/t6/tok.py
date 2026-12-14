"""Print a bearer token for <company code> <phone> (preview probes only; no sign-in, no write)."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402


async def main() -> None:
    cid = (await raw_db.companies.find_one({"code": sys.argv[1]}, {"_id": 0, "id": 1}))["id"]
    u = await raw_db.users.find_one({"company_id": cid, "phone": sys.argv[2]}, {"_id": 0, "id": 1, "pin_version": 1})
    print(create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)}))


asyncio.run(main())
