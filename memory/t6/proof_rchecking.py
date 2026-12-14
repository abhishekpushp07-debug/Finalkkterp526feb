"""Lean pocket proof (read-only, in-process): phone Checking dashboard old (pocket base) = new for many filters."""
import asyncio
import importlib.util
import json
import os
import subprocess
import sys

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import httpx  # noqa: E402

import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from owner_app import r_checking, registry  # noqa: E402

BASE = open("/tmp/pocket_base").read().strip()
open("/tmp/old_rc.py", "w").write(subprocess.run(["git", "show", f"{BASE}:backend/owner_app/r_checking.py"], capture_output=True, text=True, cwd="/app").stdout)
spec = importlib.util.spec_from_file_location("owner_app._old_rc", "/tmp/old_rc.py")
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
QUERIES = ["", "view=flagged", "q=test", "q=ch", "date_from=2026-11-01", "date_to=2026-11-30", "date_from=2026-11-01&date_to=2026-12-05&q=te",
           "module=bills", "module=payments&q=pay", "legacy=1", "offset=50"]


async def main() -> None:
    bad = 0
    for code, phone in (("ST7301", "9111107303"), ("WA2606", "9111102607"), ("ST7301", "9111107301")):
        cid = (await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1}))["id"]
        u = await raw_db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0})
        h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
        sites = await raw_db.sites.find({"company_id": cid}, {"_id": 0, "id": 1}).to_list(2)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=600) as c:
            for q in [*QUERIES, *(f"sites={s['id']}" for s in sites)]:
                got = []
                for fn in (old.checking, r_checking.checking):
                    registry.REPORTS["checking"]["read"] = fn
                    r = await c.get(f"/api/owner-app/v1/reports/checking?{q}", headers=h)
                    got.append((r.status_code, json.dumps(r.json(), sort_keys=True, default=str)))
                same = got[0] == got[1]
                bad += not same
                print("SAME" if same else "DIFF", code, phone, q or "(none)", got[1][0], len(got[1][1]), got[1][1][:160] if got[1][0] != 200 else "", flush=True)
    print("DIFF", bad)


asyncio.run(main())
