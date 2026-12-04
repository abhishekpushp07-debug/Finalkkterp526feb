"""Budget preserves cash-planning semantics; it is not an accrued-cost report."""
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from deps import db
from supplier_settlement import money
from rejected_rule import counting_for


def budget_period(month, today):
    start = date.fromisoformat(month).replace(day=1)
    end = start + relativedelta(months=1) - timedelta(days=1)
    cutoff = min(date.fromisoformat(today) - timedelta(days=1), end)
    return start.isoformat(), cutoff.isoformat() if cutoff >= start else None


def actual_basis(key):
    if key == "salaries":
        return "Salary cash paid by payment date (salary slips + old Salary Entry screen); not gross accrued payroll cost."
    if key == "p2_commission":
        return "Office commission source postings including cancellation contras; not additional cash."
    if key == "p2_sent":
        return "Automatic amount unavailable: no source-linked amount-sent cash register. Gross deal value is not cash sent."
    if key == "daily_kharch" or key.startswith("site_"):
        return "Recorded expenses by expense date; site and company category rows can overlap."
    if key == "pc":
        return "PC entries ka jod, PC ki tareekh se (sirf total). Reject hui entry nahi ginti; reverse minus entry hai."
    return "Manual planning category."


# Salary typed on the old Salary Entry screen: its cash row (and any reversal of it) has no salary slip link.
OLD_SALARY = {"payment_type": "staff_salary", "source_salary_slip_id": {"$in": [None, ""]}}


def auto_sources(key, site_id):
    """[(collection, date field, extra match)] a head's spend is read from; None for a manual head."""
    if key == "salaries":
        return [("salary_payments", "payment_date", {}), ("payments", "payment_date", OLD_SALARY)]
    if key == "daily_kharch":
        return [("expenses", "expense_date", {"expense_type": {"$ne": "salary"}})]
    if key == "pc":
        return [("pc_entries", "pc_date", {"checked_status": {"$ne": "rejected"}})]
    if key.startswith("site_") and site_id:
        return [("expenses", "expense_date", {"site_id": site_id})]
    return None


async def range_actuals(company_id, key, site_id, date_from, date_to):
    """Automatic spend of one head between two dates; None when the head has no feature to read from."""
    if key == "p2_commission":
        from p2_reconciliation import commission_cost
        return money((await commission_cost(company_id, date_from, date_to))[0])
    sources = auto_sources(key, site_id)
    if not sources:
        return None
    total = 0.0
    for collection, field, match in sources:
        rows = await db[collection].aggregate([
            {"$match": counting_for(collection, {"company_id": company_id, **match, field: {"$gte": date_from, "$lte": date_to}})},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}},
        ], maxTimeMS=10000).to_list(1)
        total += rows[0]["total"] if rows else 0.0
    return money(total)


def month_spans(date_from, date_to):
    """(first day, last day) of every month between two dates, cut to the dates."""
    out, day, end = [], date.fromisoformat(date_from), date.fromisoformat(date_to)
    while day <= end:
        last = min(day.replace(day=1) + relativedelta(months=1) - timedelta(days=1), end)
        out.append((day.isoformat(), last.isoformat()))
        day = last + timedelta(days=1)
    return out


async def month_actuals(company_id, key, site_id, date_from, date_to):
    """{YYYY-MM: automatic spend} of one head: range_actuals split by month. None when the head has no feature to read from."""
    if key == "p2_commission":
        from p2_reconciliation import commission_cost
        return {first[:7]: money((await commission_cost(company_id, first, last))[0]) for first, last in month_spans(date_from, date_to)}
    sources = auto_sources(key, site_id)
    if not sources:
        return None
    months = {}
    for collection, field, match in sources:
        for row in await db[collection].aggregate([
            {"$match": counting_for(collection, {"company_id": company_id, **match, field: {"$gte": date_from, "$lte": date_to}})},
            {"$group": {"_id": {"$substrCP": [f"${field}", 0, 7]}, "total": {"$sum": "$amount"}}},
        ], maxTimeMS=10000).to_list(None):
            months[row["_id"]] = months.get(row["_id"], 0.0) + row["total"]
    return {month: money(total) for month, total in months.items()}


async def fetch_actuals(company_id, key, site_id, month_start, today, cutoff):
    end = (date.fromisoformat(month_start) + relativedelta(months=1) - timedelta(days=1)).isoformat()
    today_in_month = month_start <= today <= end
    if key == "p2_commission":
        from p2_reconciliation import commission_cost
        previous = (await commission_cost(company_id, month_start, cutoff))[0] if cutoff else 0
        current = (await commission_cost(company_id, today, today))[0] if today_in_month else 0
        return previous, current
    sources = auto_sources(key, site_id)
    if not sources:
        return None, None
    # Both buckets are bounded by the requested month, including first day/future months.
    window_end = today if today_in_month else cutoff
    if not window_end:
        return 0.0, 0.0
    previous = current = 0.0
    for collection, field, match in sources:
        rows = await db[collection].aggregate([
            {"$match": counting_for(collection, {"company_id": company_id, **match, field: {"$gte": month_start, "$lte": window_end}})},
            {"$group": {"_id": None,
                "today": {"$sum": {"$cond": [{"$eq": [f"${field}", today]}, "$amount", 0]}},
                "previous": {"$sum": {"$cond": [{"$lte": [f"${field}", cutoff or ""]}, "$amount", 0]}}}},
            {"$project": {"_id": 0, "today": 1, "previous": 1}},
        ], maxTimeMS=10000).to_list(1)
        if rows:
            previous += rows[0]["previous"]
            current += rows[0]["today"]
    return money(previous), money(current)