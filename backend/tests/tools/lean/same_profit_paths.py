"""Lean check (read-only): Profit by site, the fast all-sites path (profit_site_batch.site_profit_values) must give exactly
what the one-site path (calculate_profit per site) gives, figure by figure. usage: same_profit_paths.py CODE [FROM TO]"""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend")
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")


async def main(code, date_from=None, date_to=None):
    from deps import raw_db
    from profit_engine import profit_by_site_per_site
    from profit_site_batch import site_profit_values
    company = await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1})
    sites = await raw_db.sites.find({"company_id": company["id"]}, {"_id": 0}).to_list(None)
    fast = await site_profit_values(company["id"], [s["id"] for s in sites], date_from, date_to)
    slow = {r["site_id"]: r for r in await profit_by_site_per_site(company["id"], sites, date_from, date_to, "all")}
    diffs = []
    for sid, values in fast.items():
        for key, value in values.items():
            other = slow.get(sid, {}).get(key)
            if isinstance(value, (int, float)) and isinstance(other, (int, float)) and abs(value - other) > 0.01:
                diffs.append((key, sid[:8], value, other))
    print(f"{code}: sites {len(fast)}, figures compared {sum(len(v) for v in fast.values())}, different {len(diffs)}")
    for d in diffs[:12]:
        print("  ", *d)
    return 1 if diffs else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(*sys.argv[1:])))
