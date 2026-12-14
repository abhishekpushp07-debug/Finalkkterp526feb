"""R-BUG-466 proof (read-only, in-process): a broken pick list fails Check everything; a closed one is 'nothing to pick'; untouched = ok."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import httpx  # noqa: E402
from fastapi import HTTPException  # noqa: E402

import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from owner_app import lists, registry  # noqa: E402

KEEP = ("full.parties.ledger.party", "wallet-ledger", "staff-ledger", "ledger")
real = lists.read


def broken(status: int):
    async def read(reader, key, query):
        if key in ("cash-wallets", "salary-staff"):
            raise HTTPException(status, "TEST mutation")
        return await real(reader, key, query)
    return read


async def run(label: str, read) -> None:
    lists.read = read
    cid = (await raw_db.companies.find_one({"code": "WA2606"}, {"_id": 0, "id": 1}))["id"]
    u = await raw_db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=600) as c:
        d = (await c.get("/api/owner-app/v1/check", headers=h)).json()
    rows = {r["report"]["id"]: r for r in d["reports"]}
    print(label, "overall ok", d["ok"], "nothing_to_pick", d["nothing_to_pick"])
    for rid in ("wallet-ledger", "staff-ledger"):
        r = rows[rid]
        print("  ", rid, "ok", r["ok"], "picked", r.get("picked"), "nothing_to_pick", r.get("nothing_to_pick"), "error", (r["error"] or "")[:120])


async def main() -> None:
    registry.REPORTS = {k: v for k, v in registry.REPORTS.items() if k in KEEP}
    await run("UNTOUCHED", real)
    await run("PICK LIST 502", broken(502))
    await run("PICK LIST 403", broken(403))


asyncio.run(main())
