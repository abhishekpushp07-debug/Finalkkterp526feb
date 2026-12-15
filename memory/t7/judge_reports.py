"""Read-only: time every website address behind the phone's reports (ST7301 owner, default filters). Output /tmp/judge_<code>.json."""
import asyncio
import json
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
from owner_app import registry  # noqa: E402

SKIP = ("{", "budget", "site-stages-dropdown")   # path params, and GETs that still make working rows on view


async def main() -> None:
    code, phone = sys.argv[1], sys.argv[2]
    cid = (await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1}))["id"]
    u = await raw_db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    paths = {}
    for rid, spec in registry.REPORTS.items():
        for p in spec.get("source") or []:
            p = p.split("?")[0].split(" ")[0]
            if p.startswith("/api/") and not any(s in p for s in SKIP):
                paths.setdefault(p, []).append(rid)
    out = []
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=300) as c:
        for p, rids in sorted(paths.items()):
            start = time.monotonic()
            try:
                r = await c.get(p, headers=h)
                status, size = r.status_code, len(r.content)
            except Exception as e:  # noqa: BLE001
                status, size = f"ERR {type(e).__name__}", 0
            out.append({"path": p, "ms": round((time.monotonic() - start) * 1000), "status": status, "kb": round(size / 1024), "reports": rids})
            print(out[-1]["ms"], status, out[-1]["kb"], p, flush=True)
    json.dump(out, open(f"/tmp/judge_{code}.json", "w"), indent=1)


asyncio.run(main())
