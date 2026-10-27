"""Accrued cost from versioned sources; older contracts retain their labelled basis."""
from datetime import date, timedelta
from decimal import Decimal

from deps import db
from loan_calculations import rounded
from loan_positions import calculate_position, sources_for_loans


async def accrued_loan_cost(company_id, date_from=None, date_to=None, site_ids=None):
    end = date.fromisoformat(date_to) if date_to else date.today()
    before = date.fromisoformat(date_from) - timedelta(days=1) if date_from else None
    if before and before >= end:
        from fastapi import HTTPException
        raise HTTPException(400, "Date from must not be after date to")
    query = {"company_id": company_id, "interest_contract_version": 2, "start_date": {"$lte": end.isoformat()}}
    if site_ids is not None:
        query["site_id"] = {"$in": site_ids}
    total, count, batch = Decimal(0), 0, []

    async def consume(loans):
        sources = await sources_for_loans(loans)
        subtotal = Decimal(0)
        for loan in loans:
            closing = calculate_position(loan, sources[loan["id"]], end)["stats"]["interest_accrued_total"]
            opening = calculate_position(loan, sources[loan["id"]], before)["stats"]["interest_accrued_total"] if before else 0
            subtotal += rounded(closing) - rounded(opening)
        return subtotal

    async for loan in db.loans_v2.find(query, {"_id": 0}).sort("id", 1).batch_size(10):
        batch.append(loan)
        count += 1
        if len(batch) == 10:
            total += await consume(batch)
            batch = []
    if batch:
        total += await consume(batch)
    legacy_query = {"company_id": company_id, "interest_contract_version": {"$ne": 2}, "status": "active"}
    if site_ids is not None:
        legacy_query["site_id"] = {"$in": site_ids}
    legacy_count = await db.loans_v2.count_documents(legacy_query, maxTimeMS=10000)
    match = {"company_id": company_id}
    if date_from or date_to:
        match["period_end_date"] = {}
        if date_from:
            match["period_end_date"]["$gte"] = date_from
        if date_to:
            match["period_end_date"]["$lte"] = date_to
    legacy = await db.loan_schedule_v2.aggregate([
        {"$match": match},
        {"$lookup": {"from": "loans_v2", "localField": "loan_id", "foreignField": "id", "pipeline": [
            {"$match": legacy_query}, {"$project": {"_id": 0, "id": 1}}], "as": "_legacy"}},
        {"$match": {"_legacy.0": {"$exists": True}}},
        {"$group": {"_id": None, "amount": {"$sum": "$interest_due_final"}, "count": {"$sum": 1}}},
        {"$project": {"_id": 0, "amount": 1, "count": 1}},
    ], maxTimeMS=10000).to_list(1) if legacy_count else []
    legacy_amount = rounded(legacy[0]["amount"] if legacy else 0)
    return float(rounded(total + legacy_amount)), {"function": "canonical_interest", "loan_count": count + legacy_count,
        "new_contract_accrued_cost": float(rounded(total)), "legacy_schedule_cost": float(legacy_amount),
        "formula": "V2 cumulative earned interest at end minus opening; legacy active schedule amounts preserved",
        "note": "Closed V2 loans retain historical cost. Cash prepayment/principal never add cost. Legacy basis not migrated; unassigned legacy interest stays company-level, never copied into a selected site.",
        "schedule_entries": legacy[0]["count"] if legacy else 0}