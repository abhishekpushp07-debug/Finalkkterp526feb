"""Party liability ledger from bills/withholding/cash, with bounded detail and exact totals."""
from deps import db
from ledger_periods import validate_period
from supplier_settlement import external_bill_query, money
from transaction_queries import site_scope


async def trade_ledger(user, party, date_from=None, date_to=None, site_ids=None, limit=500):
    validate_period(date_from, date_to)
    scope = site_scope(user, site_ids)
    base = {"company_id": user["company_id"], "party_id": party["id"], **scope}
    bill_query = {**base, **external_bill_query()}
    payment_query = dict(base)
    if date_to:
        bill_query["bill_date"] = {"$lte": date_to}
        payment_query["payment_date"] = {"$lte": date_to}
    shared = {"entity_id": "$id", "entity_type": "bill", "date": "$bill_date", "ref_no": "$bill_no",
              "site_id": "$site_id", "remarks": "$remarks", "checked_status": "$checked_status"}
    pipeline = [{"$match": bill_query}, {"$project": {"_id": 0, "effects": [
        {**shared, "type": "bill", "description": "Invoice liability", "debit": {"$ifNull": ["$grand_total", "$total_amount"]}, "credit": 0},
        {**shared, "type": "withholding", "description": "Tax withholding — liability, not cash", "debit": 0, "credit": {"$ifNull": ["$withholding_amount", 0]}},
    ]}}, {"$unwind": "$effects"}, {"$replaceWith": "$effects"},
        {"$match": {"$expr": {"$ne": [{"$add": ["$debit", "$credit"]}, 0]}}},
        {"$unionWith": {"coll": "payments", "pipeline": [
            {"$match": payment_query}, {"$project": {"_id": 0, "entity_id": "$id", "entity_type": {"$literal": "payment"},
                "date": "$payment_date", "ref_no": "$payment_no", "site_id": 1, "remarks": 1, "checked_status": 1,
                "type": {"$literal": "payment"}, "description": {"$cond": ["$is_cash", "Cash payment / contra", "Bank payment / contra"]},
                "debit": {"$literal": 0}, "credit": "$amount"}}]}}]
    prior = {"$lt": ["$date", date_from]} if date_from else False
    pipeline += [{"$facet": {
        "totals": [{"$group": {"_id": None, "before": {"$sum": {"$cond": [prior, {"$subtract": ["$debit", "$credit"]}, 0]}},
            "debit": {"$sum": {"$cond": [prior, 0, "$debit"]}}, "credit": {"$sum": {"$cond": [prior, 0, "$credit"]}},
            "count": {"$sum": {"$cond": [prior, 0, 1]}}}}, {"$project": {"_id": 0}}],
        "entries": [{"$match": {"date": {"$gte": date_from}} if date_from else {}},
            {"$sort": {"date": 1, "type": 1, "ref_no": 1, "entity_id": 1}}, {"$limit": limit}],
    }}]
    result = (await db.bills.aggregate(pipeline, maxTimeMS=10000).to_list(1))[0]
    totals = (result["totals"] or [{"before": 0, "debit": 0, "credit": 0, "count": 0}])[0]
    opening = money(party.get("opening_balance", 0)) * (-1 if party.get("opening_balance_type") == "dr" else 1)
    opening = money(opening + totals["before"])
    site_keys = list({row.get("site_id") for row in result["entries"] if row.get("site_id")})
    sites = {row["id"]: row["name"] for row in await db.sites.find({"company_id": user["company_id"], "id": {"$in": site_keys}}, {"_id": 0, "id": 1, "name": 1}).to_list(limit)}
    running = opening
    for row in result["entries"]:
        row["site_name"] = sites.get(row.get("site_id"), "N/A")
        row["debit"], row["credit"] = money(row["debit"]), money(row["credit"])
        running = money(running + row["debit"] - row["credit"])
        row["balance"] = running
    closing = money(opening + totals["debit"] - totals["credit"])
    return {"party": {key: party.get(key) for key in ("id", "name", "party_type", "opening_balance", "opening_balance_type")},
        "entries": result["entries"], "entries_complete": totals["count"] <= limit, "total_entries": totals["count"],
        "summary": {"opening_balance": opening, "total_debit": money(totals["debit"]), "total_credit": money(totals["credit"]),
            "closing_balance": closing, "due_amount": max(0, closing), "advance_amount": max(0, -closing),
            "settlement_status": "DUE" if closing > 0 else "ADVANCE" if closing < 0 else "SETTLED"},
        "filters_applied": {"from_date": date_from, "to_date": date_to, "site_ids": scope.get("site_id", {}).get("$in", [])},
        "basis": "Gross invoices minus withholding and actual cash; retention remains a party liability until paid"}