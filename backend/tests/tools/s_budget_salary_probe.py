"""Read-only: Budget "Salaries" figures of every company, with the slip and old-screen parts shown apart."""
import asyncio
import json
import sys

sys.path.insert(0, "/app/backend")
from budget_actuals import budget_period, fetch_actuals, month_actuals, range_actuals
from control_sources import today_ist
from deps import db
from supplier_settlement import money

OLD = {"payment_type": "staff_salary", "source_salary_slip_id": {"$in": [None, ""]}}


async def part(collection, match, start, end):
    rows = await db[collection].aggregate([{"$match": {**match, "payment_date": {"$gte": start, "$lte": end}}},
                                           {"$group": {"_id": None, "t": {"$sum": "$amount"}}}]).to_list(1)
    return money(rows[0]["t"]) if rows else 0.0


async def main():
    today = today_ist()
    start, end = "2026-04-01", today
    month = today[:8] + "01"
    out = {}
    for c in await db.companies.find({}, {"_id": 0, "id": 1, "code": 1}).to_list(None):
        cid = c["id"]
        _, cutoff = budget_period(month, today)
        till, now = await fetch_actuals(cid, "salaries", None, month, today, cutoff)
        out[c.get("code")] = {"range": await range_actuals(cid, "salaries", None, start, end),
                              "months": await month_actuals(cid, "salaries", None, start, end),
                              "this_month": [till, now],
                              "slip_part": await part("salary_payments", {"company_id": cid}, start, end),
                              "old_screen_part": await part("payments", {"company_id": cid, **OLD}, start, end)}
    print(json.dumps(out, indent=1, sort_keys=True))


asyncio.run(main())
