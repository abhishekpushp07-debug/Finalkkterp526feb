#!/usr/bin/env python3
"""
Backfill daily_summary for all companies — last 90 days.
Run once before enabling FF_DASHBOARD_MATERIALIZED.

Usage: python tools/backfill_summary.py [--days 90] [--company-id <id>]
"""
import asyncio, os, sys, argparse
from datetime import datetime, timezone, timedelta

sys.path.insert(0, '/app/backend')
from dotenv import load_dotenv; load_dotenv('/app/backend/.env')
import motor.motor_asyncio

IST = timezone(timedelta(hours=5, minutes=30))

async def run_backfill(days: int = 90, target_company: str = None):
    from deps import client, db
    from materialization import rebuild_range, rebuild_day

    companies = []
    if target_company:
        companies = [{"id": target_company}]
    else:
        companies = await db.companies.find({}, {"_id": 0, "id": 1, "name": 1}).to_list(1000)
        if not companies:
            # Fallback: get distinct company_ids from bills
            ids = await db.bills.distinct("company_id")
            companies = [{"id": c} for c in ids]

    today    = datetime.now(IST).strftime("%Y-%m-%d")
    from_dt  = (datetime.now(IST) - timedelta(days=days)).strftime("%Y-%m-%d")

    total_rebuilt = 0
    print(f"\n{'='*60}")
    print(f"  Daily Summary Backfill — last {days} days")
    print(f"  Range: {from_dt} → {today}")
    print(f"  Companies: {len(companies)}")
    print(f"{'='*60}\n")

    for co in companies:
        cid  = co.get("id") or co.get("_id")
        name = co.get("name", cid[:8] if cid else "?")
        print(f"  Building {name}...")
        rebuilt = await rebuild_range(str(cid), from_dt, today)
        total_rebuilt += rebuilt
        print(f"    {rebuilt} days rebuilt ✓")

    print(f"\n  {'='*60}")
    print(f"  DONE: {total_rebuilt} day-summaries written")
    print(f"  Run summary-health to verify before enabling FF_DASHBOARD_MATERIALIZED")
    print(f"  {'='*60}\n")

    client.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=90)
    parser.add_argument("--company-id", type=str, default=None)
    args = parser.parse_args()
    asyncio.run(run_backfill(args.days, args.company_id))
