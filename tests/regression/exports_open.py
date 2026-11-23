"""Phase 4: every download address that needs no id answers with a file (or a clean 4xx asking for a filter), never a 5xx. Read-only.
    python exports_open.py"""
import asyncio
import logging
import os
import sys
from pathlib import Path

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
logging.disable(logging.CRITICAL)
import httpx  # noqa: E402
import server  # noqa: E402
from fastapi.routing import APIRoute  # noqa: E402

WORDS = ("export", "excel", "pdf", "xlsx", "csv", "download")


async def main():
    token = (Path("/root/speed_baseline") / "t_NI0901_9111100901").read_text().strip()
    h = {"Authorization": "Bearer " + token}
    routes = sorted({r.path for r in server.app.routes if isinstance(r, APIRoute) and "GET" in r.methods and r.path.startswith("/api/")
                     and "{" not in r.path and any(w in r.path.lower() for w in WORDS) and "/ceo/" not in r.path and "backup" not in r.path})
    bad = files = asked = 0
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=120) as c:
        party = ((await c.get("/api/parties?limit=1", headers=h)).json().get("parties") or [{}])[0].get("id")
        if party:
            routes += [f"/api/ledgers/{party}/export/pdf", f"/api/ledgers/{party}/export/excel"]
        for path in routes:
            try:
                r = await c.get(path, headers=h)
            except Exception as error:
                bad += 1
                print(f"CRASH {path} {type(error).__name__}: {str(error)[:80]}")
                continue
            kind = r.headers.get("content-type", "").split(";")[0]
            is_file = r.status_code == 200 and (len(r.content) > 60)
            files += is_file
            asked += r.status_code in (400, 404, 422)
            flag = "   <<<<<" if r.status_code >= 500 or (r.status_code == 200 and not is_file) else ""
            bad += bool(flag)
            print(f"{r.status_code} {len(r.content):>8}b {kind[:52]:<52} {path[5:]}{flag}")
    print(f"\n{len(routes)} download addresses: {files} gave a file, {asked} asked for a filter/id (4xx), {bad} wrong")

asyncio.run(main())
