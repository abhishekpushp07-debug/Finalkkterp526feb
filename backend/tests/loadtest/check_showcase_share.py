"""Speed pocket 6b (read only): the Home showcase with shared party positions gives exactly the old answer for every company, and is quicker cold."""
import asyncio
import json
import os
import sys
import time

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
from auth import create_access_token  # noqa: E402
from deps import get_current_user  # noqa: E402
from fastapi.security import HTTPAuthorizationCredentials  # noqa: E402
import home_showcase  # noqa: E402


async def timed(user, state):
    os.environ["FLAG_SHOWCASE_SHARE_V1"] = state

    async def run():   # its own task = its own context, like one request
        t0 = time.time()
        value = await home_showcase.figures(user)
        return value, round((time.time() - t0) * 1000)
    try:
        return await asyncio.ensure_future(run())
    finally:
        del os.environ["FLAG_SHOWCASE_SHARE_V1"]


async def main():
    same, slow, fast = [], 0, 0
    for c in db.companies.find({}, {"id": 1, "code": 1}).sort("code", 1):
        u = db.users.find_one({"company_id": c["id"], "is_owner": True})
        if not u:
            continue
        tok = create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})
        user = await get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=tok))
        old, t_old = await timed(user, "DISABLED")
        new, t_new = await timed(user, "ENABLED")
        ok = json.dumps(old, sort_keys=True, default=str) == json.dumps(new, sort_keys=True, default=str)
        same.append(ok)
        slow, fast = slow + t_old, fast + t_new
        print(c["code"], "same" if ok else "DIFFERENT", t_old, "->", t_new, "ms")
    print("1 every company same answer", all(same), len(same))
    print("2 total cold time old -> shared", slow, "->", fast, "ms")


if __name__ == "__main__":
    asyncio.run(main())
