"""Aggregate payroll source summaries; no full staff/payroll history materialized in Python."""
from deps import db
from rejected_rule import counting
from fastapi import HTTPException
from ledger_periods import validate_period
from staff_financials import salary_cost_total
from supplier_settlement import money
from transaction_queries import site_scope
from access_control.salary_scope import salary_scope, assert_salary_record


async def payroll_summary(user, site_id=None, date_from=None, date_to=None, staff_id=None):
    validate_period(date_from, date_to)
    cid = user["company_id"]
    scope = site_scope(user, site_id)
    ids = scope.get("site_id", {}).get("$in", [])
    match = {"company_id": cid, **salary_scope(user, site_id)}
    staff = None
    if staff_id:
        staff = await db.salary_staff.find_one({"company_id": cid, "id": staff_id}, {"_id": 0})
        if not staff:
            raise HTTPException(404, "Staff not found")
        assert_salary_record(user, staff, "site_allocations")
        if ids and not any(row.get("site_id") in ids for row in staff.get("site_allocations", [])):
            raise HTTPException(403, "Staff is outside this site scope")
        match["staff_id"] = staff_id
    if date_to:
        match["$or"] = [{"financial_contract_version": 2, "salary_date": {"$lte": date_to}},
            {"financial_contract_version": {"$ne": 2}, "month": {"$lte": date_to[:7]}}]
    stages = [{"$match": counting(match)}]
    stages += [{"$lookup": {"from": "salary_payments", "let": {"slip": "$id"}, "pipeline": [
        {"$match": counting({"company_id": cid, **({"payment_date": {"$lte": date_to}} if date_to else {}),
            "$expr": {"$eq": ["$slip_id", "$$slip"]}})},
        {"$group": {"_id": None, "amount": {"$sum": "$amount"}}}], "as": "_payments"}},
        {"$set": {"paid_amount": {"$ifNull": [{"$arrayElemAt": ["$_payments.amount", 0]}, 0]}}}]
    weight = 1
    if ids:
        stages += [{"$unwind": "$site_costs"}, {"$match": {"site_costs.site_id": {"$in": ids}}}]
        weight = {"$divide": ["$site_costs.allocation_pct", 100]}
    stages += [{"$group": {"_id": None,
        "dues": {"$sum": {"$multiply": [{"$max": [0, {"$subtract": ["$net_salary", {"$ifNull": ["$paid_amount", 0]}]}]}, weight]}},
        "legacy_overpayment": {"$sum": {"$multiply": [{"$max": [0, {"$subtract": [{"$ifNull": ["$paid_amount", 0]}, "$net_salary"]}]}, weight]}}}},
        {"$project": {"_id": 0}}]
    totals = await db.salary_slips.aggregate(stages, maxTimeMS=10000).to_list(1)
    balances = totals[0] if totals else {"dues": 0, "legacy_overpayment": 0}
    advance_query = {"company_id": cid, **scope}
    if staff:
        advance_query["staff_party_id"] = staff.get("masters_party_id")
    if date_to:
        advance_query["advance_date"] = {"$lte": date_to}
    advances = await db.staff_advances.aggregate([{"$match": counting(advance_query)},
        {"$lookup": {"from": "staff_advance_settlements", "let": {"advance": "$id"}, "pipeline": [
            {"$match": counting({"company_id": cid, **({"settlement_date": {"$lte": date_to}} if date_to else {}),
                "$expr": {"$eq": ["$advance_id", "$$advance"]}})},
            {"$group": {"_id": None, "amount": {"$sum": "$amount"}}}], "as": "recovery"}},
        {"$group": {"_id": None, "amount": {"$sum": {"$subtract": ["$amount", {"$cond": [
            {"$eq": ["$financial_contract_version", 2]}, {"$ifNull": [{"$arrayElemAt": ["$recovery.amount", 0]}, 0]},
            {"$ifNull": ["$settled_amount", 0]}]}]}}}}, {"$project": {"_id": 0}}], maxTimeMS=10000).to_list(1)
    staff_query = {"company_id": cid, "record_type": "staff_master", "status": "active", **salary_scope(user, site_id, "site_allocations")}
    if staff_id:
        staff_query["id"] = staff_id
    if ids:
        staff_query["site_allocations.site_id"] = {"$in": ids}
    cost, basis = await salary_cost_total(cid, date_from, date_to, ids, staff_id, user=user)
    from opening_adapters import salary_openings
    from financial_report_common import complete
    carried = await salary_openings(user, site_id, date_to)
    if staff_id:
        carried = [s for s in carried if s["staff_id"] == staff_id]
    settled = await complete("salary_payments", counting({"company_id": cid, "slip_id": {"$in": [s["id"] for s in carried]},
        **({"payment_date": {"$lte": date_to}} if date_to else {})}))
    opening_due = money(sum(s["net_salary"] for s in carried) - sum(p["amount"] for p in settled))
    balances["dues"] += opening_due
    return {"cost_to_company": cost, "cost_basis": basis, "total_dues": money(balances["dues"]),
        "opening_arrears_due": opening_due,
        "advance_salary": money((advances[0]["amount"] if advances else 0) + balances["legacy_overpayment"]),
        "staff_count": await db.salary_staff.count_documents(staff_query, maxTimeMS=10000)}