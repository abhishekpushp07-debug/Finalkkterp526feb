"""Shared staff accrual/cash facts. Legacy sources remain explicitly labelled, not migrated silently."""
import asyncio

from deps import db
from ledger_periods import validate_period
from supplier_settlement import money
from transaction_queries import site_scope
from access_control.salary_scope import salary_scope


async def salary_cost_total(company_id, date_from=None, date_to=None, site_ids=None, staff_id=None, user=None):
    # Whole-record visibility must match payroll lists, including mixed-site slips.
    # Attribution filters alone do not authorize a restricted source.
    from access_control.report_reader import report_context
    context = report_context.get()
    user = user or ((context or {}).get("user"))
    visibility = salary_scope(user) if user else {}
    match = {"company_id": company_id, "financial_contract_version": 2, **visibility}
    if staff_id:
        match["staff_id"] = staff_id
    if date_from or date_to:
        match["salary_date"] = {}
        if date_from:
            match["salary_date"]["$gte"] = date_from
        if date_to:
            match["salary_date"]["$lte"] = date_to
    stages = [{"$match": match}]
    amount = "$salary_cost"
    if site_ids:
        stages += [{"$unwind": "$site_costs"}, {"$match": {"site_costs.site_id": {"$in": site_ids}}}]
        amount = "$site_costs.cost"
    stages += [{"$group": {"_id": None, "total": {"$sum": amount}}}, {"$project": {"_id": 0, "total": 1}}]
    accrued = await db.salary_slips.aggregate(stages, maxTimeMS=10000).to_list(1)
    # Original V1 payroll has no accrual contract; preserve documented old totals
    # and expose the basis, rather than rewriting all earlier company evidence.
    legacy_match = {"company_id": company_id, "financial_contract_version": {"$ne": 2}}
    if staff_id:
        legacy_match["staff_id"] = staff_id
    if date_from or date_to:
        legacy_match["payment_date"] = {}
        if date_from:
            legacy_match["payment_date"]["$gte"] = date_from
        if date_to:
            legacy_match["payment_date"]["$lte"] = date_to
    legacy_pipeline = [{"$match": legacy_match},
        {"$lookup": {"from": "salary_slips", "let": {"slip": "$slip_id"}, "pipeline": [
            {"$match": {"company_id": company_id, **visibility, "$expr": {"$eq": ["$id", "$$slip"]}}},
            {"$project": {"_id": 0, "financial_contract_version": 1, "site_costs": 1, "id": 1}}], "as": "slip"}},
        {"$match": {"slip.financial_contract_version": {"$ne": 2}}}]
    if visibility:
        legacy_pipeline += [{"$match": {"slip.0.id": {"$exists": True}}}]
    if site_ids:
        legacy_pipeline += [{"$unwind": "$slip"}, {"$unwind": "$slip.site_costs"},
            {"$match": {"slip.site_costs.site_id": {"$in": site_ids}}}]
        legacy_amount = {"$multiply": ["$amount", {"$divide": ["$slip.site_costs.allocation_pct", 100]}]}
    else:
        legacy_amount = "$amount"
    legacy_pipeline += [{"$group": {"_id": None, "total": {"$sum": legacy_amount}}}, {"$project": {"_id": 0, "total": 1}}]
    legacy = await db.salary_payments.aggregate(legacy_pipeline, maxTimeMS=10000).to_list(1)
    new_total, old_total = money(accrued[0]["total"] if accrued else 0), money(legacy[0]["total"] if legacy else 0)
    return money(new_total + old_total), {"accrued_salary_cost": new_total, "legacy_cash_basis_cost": old_total,
        "basis": "v2_gross_accrual_plus_explicit_legacy_cash", "excludes": ["advance_principal", "advance_refunds", "advance_recovery", "v2_salary_cash_mirrors"]}


async def staff_party_ledger(user, party, from_date=None, to_date=None, site_ids=None, *, limit=200):
    validate_period(from_date, to_date)
    cid, pid = user["company_id"], party["id"]
    scope = site_scope(user, site_ids)
    staff = await db.salary_staff.find_one({"company_id": cid, "masters_party_id": pid}, {"_id": 0, "id": 1})
    match = {"company_id": cid, "party_id": pid, **scope}
    pay_pipeline = [{"$match": match}, {"$project": {"_id": 0, "entity_id": "$id", "entity_type": {"$literal": "payment"},
        "type": {"$literal": "payment"}, "date": "$payment_date", "ref_no": "$payment_no", "site_id": 1,
        "description": {"$ifNull": ["$remarks", "$payment_type"]}, "checked_status": 1,
        "debit": {"$literal": 0}, "credit": "$amount"}}]
    slip_match = {"company_id": cid, "staff_id": (staff or {}).get("id", "__missing_staff__"), **salary_scope(user, site_ids)}
    if scope:
        slip_match.update({"site_costs.site_id": scope["site_id"]})
    slip_pipeline = [{"$match": slip_match}]
    legacy_recovery = {"$sum": {"$map": {"input": {"$filter": {
        "input": {"$ifNull": ["$deductions", []]}, "as": "row", "cond": {"$or": [
            {"$eq": ["$$row.code", "advance_recovery"]},
            {"$in": [{"$toLower": {"$ifNull": ["$$row.name", ""]}}, ["advance recovery", "advance_recovery"]]}
        ]}}}, "as": "recovery", "in": "$$recovery.amount"}}}
    entitlement = {"$ifNull": ["$salary_entitlement", {"$add": ["$net_salary", legacy_recovery]}]}
    if scope:
        slip_pipeline += [{"$unwind": "$site_costs"}, {"$match": {"site_costs.site_id": scope["site_id"]}}]
        entitlement = {"$multiply": [entitlement, {"$divide": ["$site_costs.allocation_pct", 100]}]}
    slip_pipeline += [{"$project": {"_id": 0, "entity_id": "$id", "entity_type": {"$literal": "salary_slip"},
        "type": {"$literal": "salary_due"}, "date": {"$ifNull": ["$salary_date", {"$dateToString": {
            "format": "%Y-%m-%d", "date": {"$dateSubtract": {"startDate": {"$dateAdd": {
                "startDate": {"$dateFromString": {"dateString": {"$concat": ["$month", "-01"]}}},
                "unit": "month", "amount": 1}}, "unit": "day", "amount": 1}}}}]},
        "ref_no": "$month", "site_id": 1, "description": {"$concat": ["Salary ", "$month"]},
        "checked_status": 1, "debit": entitlement, "credit": {"$literal": 0}}}]
    pipeline = pay_pipeline + [{"$unionWith": {"coll": "salary_slips", "pipeline": slip_pipeline}}]
    pipeline += [{"$unionWith": {"coll": "opening_balances", "pipeline": [
        {"$match": {"company_id": cid, "kind": "salary_arrears", "status": "posted", "staff_party_id": pid, **scope}},
        {"$project": {"_id": 0, "entity_id": "$id", "entity_type": {"$literal": "opening"}, "type": {"$literal": "opening_salary_due"},
            "date": "$effective_date", "ref_no": "$reference", "site_id": 1, "description": {"$literal": "Salary arrears carried forward"},
            "debit": "$amount", "credit": {"$literal": 0}, "checked_status": 1}}]}}]
    if to_date:
        pipeline += [{"$match": {"date": {"$lte": to_date}}}]
    prior = {"$lt": ["$date", from_date]} if from_date else False
    in_period = {"date": {"$gte": from_date}} if from_date else {}
    pipeline += [{"$facet": {
        "totals": [{"$group": {"_id": None,
            "prior": {"$sum": {"$cond": [prior, {"$subtract": ["$debit", "$credit"]}, 0]}},
            "debit": {"$sum": {"$cond": [prior, 0, "$debit"]}},
            "credit": {"$sum": {"$cond": [prior, 0, "$credit"]}},
            "count": {"$sum": {"$cond": [prior, 0, 1]}}}}, {"$project": {"_id": 0}}],
        "rows": [{"$match": in_period}, {"$sort": {"date": 1, "type": 1, "entity_id": 1}}, {"$limit": limit + 1}],
    }}]
    result = (await db.payments.aggregate(pipeline, maxTimeMS=10000).to_list(1))[0]
    total = (result["totals"] or [{"prior": 0, "debit": 0, "credit": 0, "count": 0}])[0]
    opening = money(party.get("opening_balance", 0)) * (-1 if party.get("opening_balance_type") == "dr" else 1)
    if scope and party.get("assigned_site_id") not in scope["site_id"]["$in"]:
        opening = 0
    opening = money(opening + total["prior"])
    running = opening
    rows = result["rows"][:limit]
    for row in rows:
        row["debit"], row["credit"] = money(row["debit"]), money(row["credit"])
        running = money(running + row["debit"] - row["credit"])
        row["balance"] = running
    return {"party": {key: party.get(key) for key in ("id", "name", "party_type", "opening_balance", "opening_balance_type")},
        "entries": rows, "entries_complete": total["count"] <= limit, "total_entries": total["count"],
        "summary": {"opening_balance": opening, "total_debit": money(total["debit"]), "total_credit": money(total["credit"]),
            "closing_balance": money(opening + total["debit"] - total["credit"])},
        "basis": "salary_entitlement_before_advance_recovery_minus_cash_payments_plus_refunds",
        "filters_applied": {"from_date": from_date, "to_date": to_date, "site_ids": scope.get("site_id", {}).get("$in", [])}}