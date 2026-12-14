"""Check everything: time and result with and without the line check (read-only, in-process). argv: company phone."""
import asyncio
import os
import sys
import time

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import httpx  # noqa: E402

import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from owner_app import rowcheck  # noqa: E402

real = rowcheck.lines_and_totals


async def none(*_a: object) -> list:
    return []


async def run(label: str, fn, code: str, phone: str) -> None:
    rowcheck.lines_and_totals = fn
    cid = (await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1}))["id"]
    u = await raw_db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    start = time.monotonic()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=900) as c:
        d = (await c.get("/api/owner-app/v1/check", headers=h)).json()
    checks = [x for r in d["reports"] for x in r["checks"]]
    lines = [x for x in checks if "lines 1, 4, 7" in x["name"]]
    totals = [x for x in checks if x["name"].endswith("total = website")]
    print(code, phone, label, f"{time.monotonic() - start:.1f}s", "overall", d["ok"], "reports", len(d["reports"]), "line checks", len(lines),
          "bad", sum(not x["ok"] for x in lines), "lines compared", sum(x["right"] for x in lines), "totals", len(totals), "bad", sum(not x["ok"] for x in totals),
          "failing reports", [r["report"]["id"] for r in d["reports"] if not r["ok"] and not r.get("nothing_to_compare") and not r.get("nothing_to_pick")][:8])
    for r in d["reports"]:
        for x in r["checks"]:
            if not x["ok"] and ("lines 1, 4, 7" in x["name"] or x["name"].endswith("total = website")):
                print("   BAD", r["report"]["id"], x["name"][:70], x["left"], x["right"], x["note"][:200])


async def main() -> None:
    code, phone = sys.argv[1], sys.argv[2]
    if "--both" in sys.argv:
        await run("WITHOUT line check", none, code, phone)
    await run("WITH line check", real, code, phone)


asyncio.run(main())
