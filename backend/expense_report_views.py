"""Consistent summary/group/detail views over the expense source population."""
from collections import defaultdict
from fastapi import HTTPException
from financial_report_common import report
from supplier_settlement import money
from expense_report_sources import expense_sources


def totals(rows):
    result = defaultdict(float)
    for row in rows:
        result[row["family"]] += row["amount"]
    return {**{k: money(v) for k, v in result.items()}, "total": money(sum(r["amount"] for r in rows))}


async def expense_view(view, user, filters):
    source = await expense_sources(user, filters.get("date_from"), filters.get("date_to"), filters.get("sites"), view == "daily")
    rows = source["rows"]
    categories = set(filter(None, (filters.get("categories") or "").split(",")))
    status = filters.get("checked_status") or filters.get("checked")
    if status and status != "all":
        rows = [r for r in rows if r.get("checked_status", "unchecked") == status]
    if categories:
        rows = [r for r in rows if r["category"] in categories or r["family"] in categories]
    if filters.get("party_id"):
        rows = [r for r in rows if r.get("party_id") == filters["party_id"]]
    for name, compare in (("amount_min", lambda a, b: a >= b), ("amount_max", lambda a, b: a <= b)):
        if filters.get(name) is not None:
            rows = [r for r in rows if compare(r["amount"], filters[name])]
    if filters.get("keyword"):
        word = filters["keyword"].casefold()
        rows = [r for r in rows if word in " ".join(str(r.get(k, "")) for k in ("ref", "category", "party", "site")).casefold()]
    values = totals(rows)
    summary = {"total_expense": values["total"], "supplier_bills_accrual": values.get("supplier_bills", 0),
        "non_supplier_payments_cash": values.get("payments", 0), "daily_kharch": values.get("daily_kharch", 0),
        "salary_earned": values.get("salary", 0), "direct_cost": values.get("supplier_bills", 0),
        "overhead": money(values["total"] - values.get("supplier_bills", 0) - values.get("payments", 0) - values.get("interest", 0)),
        "interest": values.get("interest", 0), "missing_history_count": len(source["missing"])}
    summary["known_source_cost"] = values["total"]
    if source["missing"]:
        summary["total_expense"] = None
    by_site, by_party, by_date, by_category = defaultdict(list), defaultdict(list), defaultdict(list), defaultdict(list)
    for r in rows:
        by_site[r.get("site_id")].append(r)
        by_party[r.get("party_id")].append(r)
        by_category[r["category"]].append(r)
        by_date[r["date"][:7] if view == "monthly-trend" else r["date"]].append(r)
    site_data = [{"site_id": k, "site": v[0]["site"], **totals(v)} for k, v in by_site.items()]
    data = rows
    if view in ("summary", "by-site"):
        data = site_data
    elif view == "by-party":
        data = [{"party_id": k, "party": v[0]["party"], **totals(v)} for k, v in by_party.items()]
    elif view == "by-category":
        data = [{"category": k, "amount": totals(v)["total"]} for k, v in by_category.items()]
    elif view in ("daily", "monthly-trend"):
        data = [{"month" if view == "monthly-trend" else "date": k, **totals(v)} for k, v in sorted(by_date.items())]
    elif view == "top-expenses":
        limit = filters.get("limit", 30)
        if not 1 <= limit <= 1000:
            raise HTTPException(422, "Limit must be between 1 and 1000")
        data = sorted(rows, key=lambda r: abs(r["amount"]), reverse=True)[:limit]
    elif view == "checking-status":
        summary.update(total_checked=money(sum(r["amount"] for r in rows if r.get("checked_status") == "checked")),
                       total_unchecked=money(sum(r["amount"] for r in rows if r.get("checked_status") != "checked")))
    cash = {"net_recorded_cash_outflow": money(sum(r["amount"] for r in source["cash"])),
        "salary_cash_paid": money(sum(r["amount"] for r in source["salary_cash"])),
        "source_cost": values["total"], "scope": "Payments, daily kharch, wallet spend and withholding remittance for the site/date scope, before cost-only filters. Excludes capital funding, custody transfers and receipts; not an account closing balance."}
    result = report("Expense " + view.replace("-", " ").title(), source["start"], source["end"], summary,
        basis="Source costs: earned salary/interest, external invoices and independent costs. Opening positions, principal and liability settlements are not expenses. Signed corrections retained; known amounts only where history is incomplete.",
        breakdown=data, sources=rows, cash_bridge=cash, cash_sources=source["cash"], missing_history=source["missing"],
        filters_applied={k: v for k, v in filters.items() if v is not None})
    return {**result, "summary": summary, "data": data, "by_site": site_data, "total": values["total"]}