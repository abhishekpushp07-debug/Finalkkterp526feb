"""Read-only: build the ST7301 Tally voucher list with every section on (settings not saved) and print what the caller asks."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

sync = fixture.mongo()
from auth import create_access_token  # noqa: E402
from ca_book import tally, tally_settings as ts  # noqa: E402
from deps import get_current_user  # noqa: E402
from fastapi.security import HTTPAuthorizationCredentials  # noqa: E402

real_load = ts.load


async def all_on(cid):
    s = await real_load(cid)
    return {**s, "start_date": None, "books_from": None, "sections": {k: True for k in s["sections"]}}


async def maker(code="ST7301", start="2025-04-01", end="2026-12-31"):
    c = sync.companies.find_one({"code": code})
    u = sync.users.find_one({"company_id": c["id"], "is_owner": True})
    tok = create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})
    user = await get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=tok))
    ts.load = all_on
    try:
        return await tally.Maker(user, start, end).load()
    finally:
        ts.load = real_load


def names(m, v):
    return [(m.ledgers[k]["name"], float(x)) for k, x in v["pairs"]]


if __name__ == "__main__":
    async def main():
        m = await maker()
        want = sys.argv[1] if len(sys.argv) > 1 else ""
        for v in m.vouchers:
            if any(want.lower() in m.ledgers[k]["name"].lower() for k, _ in v["pairs"]):
                print(v["head"], v["date"], v["section"], names(m, v))
        print("vouchers", len(m.vouchers), "balanced", all(sum(tally.paise(x) for _, x in v["pairs"]) == 0 for v in m.vouchers))
    asyncio.run(main())
