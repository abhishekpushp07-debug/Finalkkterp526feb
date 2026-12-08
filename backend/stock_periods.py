"""Paged movement detail with complete, independently aggregated period totals."""
from bson import ObjectId
from fastapi import HTTPException

from deps import db
from ledger_periods import validate_period
from transaction_queries import site_scope
from rejected_rule import counted, counting

IN_TYPES = ["grn_receive", "transfer_in", "adjustment_plus", "opening_stock", "return_in", "bill_receive"]
OUT_TYPES = ["consumption", "transfer_out", "adjustment_minus", "return_out", "issue"]


async def stock_ledger(item_id, site_id, from_date, to_date, txn_type, user, limit, cursor_date, cursor_id, unit=None, newest=False):
    """newest: pages from the latest movement back (Recent First); every row keeps the balance it has in date order."""
    validate_period(from_date, to_date)
    item = await db.items.find_one({"id": item_id, "company_id": user["company_id"]}, {"_id": 0})
    if not item:
        raise HTTPException(404, "Item not found")
    scope = {"company_id": user["company_id"], **site_scope(user, site_id)}
    match_item = {"$or": [{"items.item_id": item_id},
        {"items.item_id": {"$in": [None, ""]}, "items.item_name": item["name"]}]}
    # One material may be stocked in more than one unit (kg and pieces): quantities of different units are never added.
    units = sorted({u for u in [row["_id"] for row in await db.stock_transactions.aggregate([
        {"$match": {**scope, "$or": match_item["$or"]}}, {"$unwind": "$items"}, {"$match": match_item},
        {"$group": {"_id": "$items.unit"}}], maxTimeMS=10000).to_list(200)] if u})
    if unit and unit not in units:
        raise HTTPException(400, "This material has no movements in the chosen unit")
    unit = unit or (units[0] if len(units) > 1 else None)
    if unit:
        match_item = {"$and": [match_item, {"items.unit": unit}]}
    base = {**scope, **match_item}
    period = dict(base)
    if from_date: period["txn_date"] = {"$gte": from_date}
    if to_date: period.setdefault("txn_date", {})["$lte"] = to_date
    sign_in = {"$cond": [{"$in": ["$txn_type", IN_TYPES]}, "$items.quantity", 0]}
    sign_out = {"$cond": [{"$in": ["$txn_type", OUT_TYPES]}, "$items.quantity", 0]}

    async def totals(query):
        rows = await db.stock_transactions.aggregate(counted([
            {"$match": query}, {"$unwind": "$items"}, {"$match": match_item},
            {"$group": {"_id": None, "in": {"$sum": sign_in}, "out": {"$sum": sign_out}, "rows": {"$sum": 1}}},
            {"$project": {"_id": 0, "in": 1, "out": 1, "rows": 1}},
        ]), maxTimeMS=10000).to_list(1)
        return rows[0] if rows else {"in": 0, "out": 0, "rows": 0}

    before = await totals({**base, "txn_date": {"$lt": from_date}}) if from_date else {"in": 0, "out": 0}
    opening = before["in"] - before["out"]
    movement = await totals(period)
    query, page_opening = dict(period), opening
    if bool(cursor_date) != bool(cursor_id):
        raise HTTPException(400, "Both stock cursor fields are required")
    if cursor_id:
        validate_period(None, cursor_date)
        if not ObjectId.is_valid(cursor_id) or (to_date and cursor_date > to_date) or (from_date and cursor_date < from_date):
            raise HTTPException(400, "Invalid stock cursor")
        oid = ObjectId(cursor_id)
        side = "$lt" if newest else "$gt"
        boundary = {"$or": [{"txn_date": {side: cursor_date}}, {"txn_date": cursor_date, "_id": {side: oid}}]}
        query = {"$and": [query, boundary]}
        if not newest:
            preceding = await totals({"$and": [base, {"$or": [{"txn_date": {"$lt": cursor_date}},
                {"txn_date": cursor_date, "_id": {"$lte": oid}}]}]})
            page_opening = preceding["in"] - preceding["out"]
    way = -1 if newest else 1
    docs = await db.stock_transactions.find(counting(query)).sort([("txn_date", way), ("_id", way)]).limit(limit + 1).to_list(limit + 1)
    has_more, docs = len(docs) > limit, docs[:limit]
    next_cursor = {"cursor_date": docs[-1]["txn_date"], "cursor_id": str(docs[-1]["_id"])} if has_more else None
    if newest and docs:   # balance before the oldest movement on this page, then the page is read in date order
        oldest = docs[-1]
        preceding = await totals({"$and": [base, {"$or": [{"txn_date": {"$lt": oldest["txn_date"]}},
            {"txn_date": oldest["txn_date"], "_id": {"$lt": oldest["_id"]}}]}]})
        page_opening = preceding["in"] - preceding["out"]
        docs = docs[::-1]
    ids = list({t["site_id"] for t in docs})
    sites = {s["id"]: s["name"] for s in await db.sites.find({"company_id": user["company_id"], "id": {"$in": ids}}, {"_id": 0, "id": 1, "name": 1}).to_list(len(ids))} if ids else {}
    entries, running = [], page_opening
    for doc in docs:
        for line in doc.get("items", []):
            if not (line.get("item_id") == item_id or (not line.get("item_id") and line.get("item_name") == item["name"])):
                continue
            if unit and line.get("unit") != unit:
                continue
            qty = line.get("quantity", 0)
            inbound, outbound = (qty if doc["txn_type"] in IN_TYPES else 0), (qty if doc["txn_type"] in OUT_TYPES else 0)
            running += inbound - outbound
            if txn_type and doc["txn_type"] != txn_type:
                continue
            entries.append({"id": doc["id"], "date": doc["txn_date"], "txn_type": doc["txn_type"],
                "txn_no": doc.get("txn_no", ""), "site_id": doc["site_id"], "site_name": sites.get(doc["site_id"], ""),
                "description": doc.get("remarks"), "qty_in": inbound, "qty_out": outbound,
                "running_balance": round(running, 4), "rate": line.get("rate", 0),
                "amount": line.get("amount", qty * line.get("rate", 0)),
                "checked_status": doc.get("checked_status", "unchecked"),
                "source_challan_id": doc.get("source_challan_id"), "source_bill_id": doc.get("source_bill_id"),
                "source_consumption_id": doc.get("source_consumption_id"), "transfer_id": doc.get("transfer_id")})
    if newest:
        entries.reverse()
    current = await db.inventory_stock.aggregate([
        {"$match": {**scope, "item_id": item_id, **({"unit": unit} if unit else {})}}, {"$group": {"_id": None, "quantity": {"$sum": "$quantity"}}},
    ]).to_list(1)
    return {"units": units, "unit": unit or (units[0] if units else None),
        "item": {"id": item_id, "name": item["name"], "unit": unit or (units[0] if units else None) or item.get("unit") or "nos",
                     "total_stock": current[0]["quantity"] if current else 0},
        "ledger": entries, "opening_qty": round(opening, 4), "page_opening_qty": round(page_opening, 4),
        "closing_qty": round(opening + movement["in"] - movement["out"], 4),
        "total_qty_in": movement["in"], "total_qty_out": movement["out"], "period_rows": movement["rows"],
        "has_more": has_more, "next_cursor": next_cursor,
        "inclusion_policy": "Period balances include all movement types; detail is paged and unchecked movements are provisional."}