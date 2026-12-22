"""Period-aware cash ledger with server-side opening/summary and stable page balances."""
from deps import db
from ledger_periods import validate_period
from supplier_settlement import money
from wallet_sources import get_wallet_source
from datetime import date, timedelta
from opening_contracts import opening_signed
from wallet_payee import with_payee
from wallet_photos import with_photos

ORDER = {False: {"entry_date": 1, "created_at": 1, "id": 1}, True: {"entry_date": -1, "created_at": -1, "id": -1}}


async def read_wallet_ledger(user, wallet_id, date_from, date_to, page, limit, newest=False):
    validate_period(date_from, date_to)
    wallet = await get_wallet_source(user, wallet_id, active=False)
    from wallet_access import sees_balance, hidden
    if not await sees_balance(user, wallet):
        return await own_entries(user, hidden(wallet), date_from, date_to, page, limit, newest)
    wallet = {**wallet, "balance_hidden": False}
    base = {"company_id": user["company_id"], "wallet_id": wallet_id}
    from rejected_cash import AMOUNT   # a Rejected entry's line stays in the book at 0 (its cash is back)
    delta = {"$cond": [{"$eq": ["$entry_type", "CREDIT"]}, AMOUNT, {"$multiply": [AMOUNT, -1]}]}
    prior = 0
    if date_from:
        previous = await db.roznamcha_entries.aggregate([
            {"$match": {**base, "entry_date": {"$lt": date_from}}},
            {"$group": {"_id": None, "amount": {"$sum": delta}}}, {"$project": {"_id": 0, "amount": 1}},
        ], maxTimeMS=10000).to_list(1)
        prior = previous[0]["amount"] if previous else 0
    previous_day = (date.fromisoformat(date_from) - timedelta(days=1)).isoformat() if date_from else date_to
    initial = opening_signed(wallet, previous_day)
    introduced = opening_signed(wallet, date_to) - initial
    opening = money(initial + prior)
    when = {**({"$gte": date_from} if date_from else {}), **({"$lte": date_to} if date_to else {})}
    query = {**base, **({"entry_date": when} if when else {})}
    result = await db.roznamcha_entries.aggregate([
        {"$match": query}, {"$facet": {
            "summary": [{"$group": {"_id": None, "total": {"$sum": 1},
                "credit": {"$sum": {"$cond": [{"$eq": ["$entry_type", "CREDIT"]}, AMOUNT, 0]}},
                "debit": {"$sum": {"$cond": [{"$eq": ["$entry_type", "DEBIT"]}, AMOUNT, 0]}},
                "expense": {"$sum": {"$cond": ["$is_expense", {"$multiply": [delta, -1]}, 0]}}}}, {"$project": {"_id": 0}}],
            "entries": [{"$setWindowFields": {"sortBy": {"entry_date": 1, "created_at": 1, "id": 1},
                "output": {"_running": {"$sum": delta, "window": {"documents": ["unbounded", "current"]}}}}},
                {"$sort": ORDER[newest]}, {"$skip": (page - 1) * limit}, {"$limit": limit},   # newest: page 1 = latest; balances as computed
                {"$set": {"running_balance": {"$round": [{"$add": [opening, "$_running", {"$cond": [
                    {"$gte": ["$entry_date", wallet.get("opening_date", "")]}, introduced, 0]}]}, 2]}}},
                {"$project": {"_id": 0, "_running": 0}}],
        }},
    ], maxTimeMS=10000).to_list(1)
    body = result[0]
    page_ids = [e["id"] for e in body["entries"]]
    if page_ids:
        reversed_ids = set(await db.roznamcha_entries.distinct("reverses_entry_id", {**base, "reverses_entry_id": {"$in": page_ids}}))
        for e in body["entries"]:
            e["reversed"] = e["id"] in reversed_ids
    await with_photos(user["company_id"], await with_payee(user["company_id"], body["entries"]))   # whom the cash went to; the receipts
    totals = (body["summary"] or [{"total": 0, "credit": 0, "debit": 0, "expense": 0}])[0]
    closing = money(opening + introduced + totals["credit"] - totals["debit"])
    return {"wallet": wallet, "entries": body["entries"], "total": totals["total"], "page": page, "pages": (totals["total"] + limit - 1) // limit,
        "summary": {"opening_balance": opening, "opening_introduced": money(introduced), "total_credit": money(totals["credit"]),
            "total_debit": money(totals["debit"]), "total_expenses": money(totals["expense"]),
            "current_balance": closing, "closing_balance": closing},
        "filters_applied": {"date_from": date_from, "date_to": date_to}}

async def own_entries(user, wallet, date_from, date_to, page, limit, newest=False):
    """A wallet this person may use but whose balance is hidden: only the entries they made themselves, no balance anywhere."""
    query = {"company_id": user["company_id"], "wallet_id": wallet["id"], "created_by": user["id"]}
    when = {**({"$gte": date_from} if date_from else {}), **({"$lte": date_to} if date_to else {})}
    if when:
        query["entry_date"] = when
    total = await db.roznamcha_entries.count_documents(query)
    entries = await db.roznamcha_entries.find(query, {"_id": 0}).sort(list(ORDER[newest].items())) \
        .skip((page - 1) * limit).limit(limit).to_list(limit)
    ids = [e["id"] for e in entries]
    reversed_ids = set(await db.roznamcha_entries.distinct("reverses_entry_id", {"company_id": user["company_id"], "wallet_id": wallet["id"],
                                                                                 "reverses_entry_id": {"$in": ids}})) if ids else set()
    for e in entries:
        e["reversed"], e["running_balance"] = e["id"] in reversed_ids, None
    await with_photos(user["company_id"], await with_payee(user["company_id"], entries))
    return {"wallet": wallet, "entries": entries, "total": total, "page": page, "pages": (total + limit - 1) // limit,
            "summary": {key: None for key in ("opening_balance", "opening_introduced", "total_credit", "total_debit", "total_expenses",
                                               "current_balance", "closing_balance")},
            "balance_hidden": True, "filters_applied": {"date_from": date_from, "date_to": date_to}}
