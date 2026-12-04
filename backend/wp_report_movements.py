"""Monthly actual consumption comes from dated source issues and linked returns."""
from collections import defaultdict
from datetime import date
from fastapi import HTTPException
from financial_report_common import complete
from supplier_settlement import money
from ledger_periods import validate_period
from rejected_rule import counting


async def monthly_consumption(company_id, site_id, config, date_from=None, date_to=None):
    validate_period(date_from, date_to)
    query = {"company_id": company_id, "site_id": site_id,
        "$or": [{"txn_type": {"$in": ["consumption", "issue"]}},
                {"txn_type": "return_in", "source_consumption_id": {"$exists": True}}]}
    if date_from or date_to:
        query["txn_date"] = {}
        if date_from:
            query["txn_date"]["$gte"] = date_from
        if date_to:
            query["txn_date"]["$lte"] = date_to
    rows = await complete("stock_transactions", counting(query))
    rows = [row for row in rows if row.get("txn_type") in ("consumption", "issue")
            or (row.get("txn_type") == "return_in" and row.get("source_consumption_id"))]
    result = defaultdict(lambda: {"amount": 0, "quantity": 0, "source_ids": []})
    if not rows:
        return {}
    if not config or not config.get("start_date"):
        raise HTTPException(409, "Set the work programme start date before comparing monthly consumption")
    try:
        start = date.fromisoformat(config["start_date"])
    except (TypeError, ValueError) as exc:
        raise HTTPException(409, "Work programme start date must be a valid calendar date") from exc
    for row in rows:
        when = date.fromisoformat(row["txn_date"])
        if when < start:
            continue
        month = (when.year - start.year) * 12 + when.month - start.month + 1
        sign = -1 if row["txn_type"] == "return_in" else 1
        result[month]["source_ids"].append(row["id"])
        for line in row.get("items", []):
            result[month]["amount"] += sign * line.get("amount", line.get("quantity", 0) * line.get("rate", 0))
            result[month]["quantity"] += sign * line.get("quantity", 0)
    for value in result.values():
        value["amount"] = money(value["amount"])
    return dict(result)


def selected_month(month, config, date_from=None, date_to=None):
    """Whole-month plan columns stay explicit beside date-filtered actuals."""
    if not date_from and not date_to:
        return True
    if not config or not config.get("start_date"):
        raise HTTPException(409, "Set the work programme start date before filtering programme months")
    start = date.fromisoformat(config["start_date"])
    index = start.year * 12 + start.month - 1 + month - 1
    key = f"{index // 12:04d}-{index % 12 + 1:02d}"
    return (not date_from or key >= date_from[:7]) and (not date_to or key <= date_to[:7])