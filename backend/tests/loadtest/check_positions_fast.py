"""Speed pocket 7a (read only): POSITIONS_FAST_V1. For every company the Dues Book, the Dues card (Company Analysis) and a site-filtered
and party-type-filtered Dues Book give exactly the same answer with the switch off and on; SHADOW finds no difference; time before / after."""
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
import dues_book  # noqa: E402
import party_dues_card  # noqa: E402
from universal_book import positions  # noqa: E402


def text(v):
    return json.dumps(v, sort_keys=True, default=str)


async def views(user, site):
    return [await dues_book.fresh_book(user), await party_dues_card.view(user), await dues_book.fresh_book(user, party_types="lender"),
            *([await dues_book.fresh_book(user, site_ids=site)] if site else []),
            await dues_book.fresh_book(user, date_from="2026-04-01")]


async def run(user, state, site):
    os.environ["FLAG_POSITIONS_FAST_V1"] = state
    try:
        t0 = time.perf_counter()
        out = await asyncio.ensure_future(views(user, site))
        return out, round((time.perf_counter() - t0) * 1000)
    finally:
        del os.environ["FLAG_POSITIONS_FAST_V1"]


async def main():
    same, before, after = [], 0, 0
    for c in db.companies.find({}, {"id": 1, "code": 1}).sort("code", 1):
        u = db.users.find_one({"company_id": c["id"], "is_owner": True})
        if not u:
            continue
        user = await get_current_user(HTTPAuthorizationCredentials(scheme="Bearer", credentials=create_access_token(
            {"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})))
        site = (db.sites.find_one({"company_id": c["id"]}, {"id": 1}) or {}).get("id")
        await run(user, "DISABLED", site)   # warm the database once, so both timings start equal
        old, t_old = await run(user, "DISABLED", site)
        shadow_before = dict(positions.FAST)
        await run(user, "SHADOW", site)
        new, t_new = await run(user, "ENABLED", site)
        ok = [text(a) == text(b) for a, b in zip(old, new)]
        mism = positions.FAST["mismatch"] - shadow_before["mismatch"]
        same.append(all(ok) and not mism)
        before, after = before + t_old, after + t_new
        print(c["code"], "same" if all(ok) else f"DIFFERENT {ok}", "shadow compared", positions.FAST["compared"] - shadow_before["compared"], "mismatch", mism,
              "|", t_old, "->", t_new, "ms")
    print("1 every company, every view: same answer, no shadow mismatch", all(same), len(same))
    print("2 total time off -> on", before, "->", after, "ms")


if __name__ == "__main__":
    asyncio.run(main())
