"""T5 probe: why does Money Summary answer 423 inside the site-status proof? Runs the app in this process with one logging wrapper."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import httpx  # noqa: E402

import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from business_commands import service  # noqa: E402
from business_commands.context import inner_reads, request_context  # noqa: E402
from deps import raw_db  # noqa: E402

SITE = "d4ba400d-26f2-4eac-9137-0e13b9629c50"
real = service.guard_company_access


async def logged(db, user, read=None):
    try:
        return await real(db, user, read)
    except Exception as error:
        ctx = request_context.get() or {}
        lock = await raw_db.business_locks.find_one({"_id": user["company_id"]}, {"_id": 0, "command_id": 1})
        print("REFUSED", ctx.get("path"), "inner_read" in ctx, bool(ctx.get("inner_read")), "token maps to", inner_reads.get(ctx.get("inner_read")),
              "lock", (lock or {}).get("command_id"), getattr(error, "status_code", None))
        raise


async def main():
    service.guard_company_access = logged
    import deps
    for name in ("guard_company_access",):
        for mod in list(sys.modules.values()):
            if getattr(mod, name, None) is real:
                setattr(mod, name, logged)
    cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
    u = await raw_db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=200) as c:
        r = await c.post(f"/api/site-inactive/{SITE}/reactivate", json={"reason": "T5 probe: why Money Summary 423"}, headers=h)
        print(r.status_code, r.text[:300])
    print(deps.__name__)


asyncio.run(main())
