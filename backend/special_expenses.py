"""Special Expense: spend typed by hand on a budget head that has no feature of its own.
Company level. Reports show it in its own column beside the totals, never inside them."""
from deps import db
from supplier_settlement import money


async def special_totals(company_id, date_from, date_to):
    """{category_id: amount} of active special expenses between two dates (both included)."""
    rows = await db.special_expenses.aggregate([
        {"$match": {"company_id": company_id, "status": "active", "expense_date": {"$gte": date_from, "$lte": date_to}}},
        {"$group": {"_id": "$category_id", "total": {"$sum": "$amount"}}},
    ]).to_list(1000)
    return {row["_id"]: money(row["total"]) for row in rows}


async def special_months(company_id, date_from, date_to):
    """{category_id: {YYYY-MM: amount}} of active special expenses between two dates (both included)."""
    rows = await db.special_expenses.aggregate([
        {"$match": {"company_id": company_id, "status": "active", "expense_date": {"$gte": date_from, "$lte": date_to}}},
        {"$group": {"_id": {"head": "$category_id", "month": {"$substrCP": ["$expense_date", 0, 7]}}, "total": {"$sum": "$amount"}}},
    ]).to_list(None)
    out = {}
    for row in rows:
        out.setdefault(row["_id"]["head"], {})[row["_id"]["month"]] = money(row["total"])
    return out


async def special_buckets(company_id, month_start, today, cutoff):
    """{category_id: (till yesterday, today)} inside one month, for the monthly budget screen."""
    month_end = month_start[:8] + "31"
    rows = await db.special_expenses.aggregate([
        {"$match": {"company_id": company_id, "status": "active", "expense_date": {"$gte": month_start, "$lte": month_end}}},
        {"$group": {"_id": "$category_id",
                    "today": {"$sum": {"$cond": [{"$eq": ["$expense_date", today]}, "$amount", 0]}},
                    "previous": {"$sum": {"$cond": [{"$lte": ["$expense_date", cutoff or ""]}, "$amount", 0]}}}},
    ]).to_list(1000)
    return {row["_id"]: (money(row["previous"]), money(row["today"])) for row in rows}


async def special_summary(company_id, date_from, date_to):
    """Total and head-wise special expense of a period, for reports."""
    totals = await special_totals(company_id, date_from, date_to)
    names = {c["id"]: c.get("name") or "Special Expense" for c in await db.budget_categories.find(
        {"company_id": company_id, "id": {"$in": list(totals)}}, {"_id": 0, "id": 1, "name": 1}).to_list(1000)}
    heads = sorted(({"category_id": key, "name": names.get(key, "Special Expense"), "amount": amount}
                    for key, amount in totals.items() if amount), key=lambda head: -head["amount"])
    return {"total": money(sum(head["amount"] for head in heads)), "heads": heads}
