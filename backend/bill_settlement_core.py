"""Retained/withheld invoice facts; release is liability reclassification, not cash."""
from fastapi import HTTPException

from deps import db
from ledger_periods import validate_period
from supplier_settlement import allocated_by_bill, external_bill_query, money
from transaction_queries import assert_site_access
from rejected_rule import counting, counting_for


def invoice_fields(request):
    validate_period(request.bill_date, request.due_date)
    gross = money(request.grand_total)
    retained, withheld = request.retention_amount, getattr(request, "withholding_amount", 0)
    if money(retained) != retained or money(withheld) != withheld:
        raise HTTPException(400, "Retention and withholding must use at most two decimal places")
    if retained + withheld > gross:
        raise HTTPException(400, "Retention plus withholding cannot exceed the gross invoice")
    if (retained or withheld) and request.party_type not in ("supplier", "labour", "labour_contractor", "subcontractor"):
        raise HTTPException(400, "Retained settlement requires a supplier, labour or subcontractor invoice")
    return {"retention_amount": money(retained), "withholding_amount": money(withheld),
        "settlement_contract_version": 2, "party_liability_amount": money(gross - withheld),
        "initial_payable_amount": money(gross - withheld - retained)}


def liability_expression():
    return {"$subtract": [{"$ifNull": ["$grand_total", "$total_amount"]}, {"$ifNull": ["$withholding_amount", 0]}]}


async def get_invoice(user, bill_id):
    row = await db.bills.find_one({"id": bill_id, "company_id": user["company_id"], **external_bill_query(with_rejected=True)}, {"_id": 0})
    if not row:
        from opening_adapters import opening_by_id, supplier_document, SUPPLIER_KINDS
        entry = await opening_by_id(user["company_id"], bill_id, SUPPLIER_KINDS)
        row = supplier_document(entry) if entry else None
    if not row:
        raise HTTPException(404, "External invoice not found")
    assert_site_access(user, row["site_id"])
    return row


async def event_totals(company_id, bill_ids, collection, date_field, as_of=None):
    query = {"company_id": company_id, "bill_id": {"$in": bill_ids}}
    if as_of:
        query[date_field] = {"$lte": as_of}
    rows = await db[collection].aggregate([{"$match": counting_for(collection, query)},
        {"$group": {"_id": "$bill_id", "amount": {"$sum": "$amount"}}},
        {"$project": {"_id": 0, "bill_id": "$_id", "amount": 1}}], maxTimeMS=10000).to_list(len(bill_ids))
    return {row["bill_id"]: money(row["amount"]) for row in rows}


async def positions(company_id, bills, as_of=None, exclude_payment_id=None):
    validate_period(None, as_of)
    ids = [bill["id"] for bill in bills]
    if not ids:
        return {}
    paid = await allocated_by_bill(company_id, ids, exclude_payment_id=exclude_payment_id, as_of=as_of)
    released = await event_totals(company_id, ids, "bill_retention_events", "effective_date", as_of)
    remitted = await event_totals(company_id, ids, "bill_withholding_remittances", "remittance_date", as_of)
    result = {}
    for bill in bills:
        visible = not as_of or bill["bill_date"] <= as_of
        gross = money(bill.get("grand_total", bill.get("total_amount", 0))) if visible else 0
        retained, withheld = (money(bill.get("retention_amount")), money(bill.get("withholding_amount"))) if visible else (0, 0)
        p, r, tax = paid.get(bill["id"], 0), released.get(bill["id"], 0), remitted.get(bill["id"], 0)
        due = money(gross - withheld - p)
        held = money(retained - r)
        result[bill["id"]] = {"invoice_amount": gross, "withholding_amount": withheld,
            "party_liability_amount": money(gross - withheld), "retention_amount": retained,
            "retention_released": r, "retention_held": held, "allocated_amount": p,
            "outstanding_amount": due, "payable_now": money(due - held),
            "withholding_remitted": tax, "withholding_due": money(withheld - tax),
            "closed": due == 0 and held == 0 and withheld == tax}
    return result


async def retention_timeline(user, bill, event_date, amount):
    pipeline = [{"$match": {"company_id": user["company_id"], "id": bill["id"]}},
        {"$project": {"_id": 0, "date": {"$literal": event_date}, "amount": {"$literal": amount}}},
        {"$unionWith": {"coll": "bill_retention_events", "pipeline": [
            {"$match": {"company_id": user["company_id"], "bill_id": bill["id"]}},
            {"$project": {"_id": 0, "date": "$effective_date", "amount": 1}}]}},
        {"$group": {"_id": "$date", "amount": {"$sum": "$amount"}}},
        {"$setWindowFields": {"sortBy": {"_id": 1}, "output": {"released": {"$sum": "$amount", "window": {"documents": ["unbounded", "current"]}}}}},
        {"$group": {"_id": None, "minimum": {"$min": "$released"}, "maximum": {"$max": "$released"}}},
        {"$project": {"_id": 0}}]
    collection = db.opening_balances if bill.get("source_opening_balance_id") else db.bills
    rows = await collection.aggregate(pipeline, maxTimeMS=10000).to_list(1)
    if rows and (money(rows[0]["minimum"]) < 0 or money(rows[0]["maximum"]) > money(bill.get("retention_amount"))):
        raise HTTPException(409, "Release would exceed held retention on an effective date")


async def allocation_timeline(user, bill_ids, proposed=(), exclude_payment_id=None, replacements=None):
    """Server-side daily capacity prefixes; future release cannot fund an earlier allocation."""
    if not bill_ids:
        return
    from opening_supplier_timeline import check_opening_timeline
    opening_ids = await check_opening_timeline(user, bill_ids, proposed, exclude_payment_id)
    bill_ids = [bid for bid in bill_ids if bid not in opening_ids]
    if not bill_ids:
        return
    cid = user["company_id"]
    query = {"company_id": cid, "id": {"$in": bill_ids}, **external_bill_query()}
    pay_query = {"company_id": cid, "amount": {"$gt": 0}, "allocations.bill_id": {"$in": bill_ids}}
    if exclude_payment_id:
        pay_query["id"] = {"$ne": exclude_payment_id}
    base = {"$subtract": [liability_expression(), {"$ifNull": ["$retention_amount", 0]}]}
    if replacements:
        base = {"$switch": {"branches": [{"case": {"$eq": ["$id", key]}, "then": value} for key, value in replacements.items()], "default": base}}
    pipeline = [{"$match": query}, {"$project": {"_id": 0, "effects": {"$concatArrays": [
        [{"bill_id": "$id", "date": "$bill_date", "delta": base}],
        {"$filter": {"input": {"$literal": list(proposed)}, "as": "event", "cond": {"$eq": ["$$event.bill_id", "$id"]}}}]} }},
        {"$unwind": "$effects"}, {"$replaceWith": "$effects"},
        {"$unionWith": {"coll": "bill_retention_events", "pipeline": [
            {"$match": {"company_id": cid, "bill_id": {"$in": bill_ids}}},
            {"$project": {"_id": 0, "bill_id": 1, "date": "$effective_date", "delta": "$amount"}}]}},
        {"$unionWith": {"coll": "payments", "pipeline": [{"$match": counting(pay_query)},
            {"$lookup": {"from": "payments", "let": {"reversal": "$reversal_id"}, "pipeline": [
                {"$match": {"company_id": cid, "$expr": {"$eq": ["$id", "$$reversal"]}}},
                {"$project": {"_id": 0, "payment_date": 1}}, {"$limit": 1}], "as": "_reversal"}},
            {"$unwind": "$allocations"}, {"$match": {"allocations.bill_id": {"$in": bill_ids}}},
            {"$project": {"_id": 0, "effects": {"$concatArrays": [
                [{"bill_id": "$allocations.bill_id", "date": "$allocations.allocation_date", "delta": {"$multiply": [-1, "$allocations.amount"]}}],
                {"$cond": [{"$gt": [{"$size": "$_reversal"}, 0]},
                    [{"bill_id": "$allocations.bill_id", "date": {"$arrayElemAt": ["$_reversal.payment_date", 0]}, "delta": "$allocations.amount"}], []]}]}}},
            {"$unwind": "$effects"}, {"$replaceWith": "$effects"}]}},
        {"$group": {"_id": {"bill_id": "$bill_id", "date": "$date"}, "delta": {"$sum": "$delta"}}},
        {"$set": {"bill_id": "$_id.bill_id", "date": "$_id.date"}},
        {"$setWindowFields": {"partitionBy": "$bill_id", "sortBy": {"date": 1},
            "output": {"remaining": {"$sum": "$delta", "window": {"documents": ["unbounded", "current"]}}}}},
        {"$group": {"_id": "$bill_id", "minimum": {"$min": "$remaining"}}},
        {"$project": {"_id": 0, "bill_id": "$_id", "minimum": 1}}]
    rows = await db.bills.aggregate(pipeline, maxTimeMS=10000).to_list(len(bill_ids))
    if any(money(row["minimum"]) < 0 for row in rows):
        raise HTTPException(409, "Allocation exceeds the invoice payable on its effective date; future retention releases cannot fund it")