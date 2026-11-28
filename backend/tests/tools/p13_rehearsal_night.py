"""Pocket 13 rehearsal helper: lets the night run stand N days later for the throwaway company ST7301 only.
It refuses unless every running photo count belongs to the site "TEST P13 Photo Site". Usage: python tests/tools/p13_rehearsal_night.py [days=8]"""
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv(".env")
import site_photo_purge as purge  # noqa: E402
from deps import raw_db  # noqa: E402


async def main(days):
    cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
    running = await raw_db.site_photo_plans.find({"company_id": cid, "mode": {"$in": ["counting", "deleting"]}}).to_list(None)
    wrong = [p.get("site_name") for p in running if p.get("site_name") != "TEST P13 Photo Site"]
    if wrong:
        raise SystemExit(f"REFUSED: a photo count is running for {wrong}; this helper only moves the TEST P13 site")
    runs = await purge.night(at=datetime.now(timezone.utc) + timedelta(days=days), company_id=cid)
    for run in runs:
        print(run)
    for plan in await raw_db.site_photo_plans.find({"company_id": cid}).to_list(None):
        print(plan.get("site_name"), "->", plan["mode"], await purge.tally(cid, plan["site_id"]))


asyncio.run(main(float(sys.argv[1]) if len(sys.argv) > 1 else 8))
