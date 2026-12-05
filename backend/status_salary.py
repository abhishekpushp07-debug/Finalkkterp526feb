"""Current Status salary: earned V2 cost plus labelled original-source cash comparison."""
from collections import defaultdict
from fastapi import HTTPException
from deps import db
from access_control.salary_scope import salary_share_scope, salary_payment_pipeline, restricted_salary_sites
from payment_sources import allocate_salary_cost
from supplier_settlement import money


async def bounded(cursor):
    rows = await cursor.to_list(10001)
    if len(rows) > 10000:
        raise HTTPException(409, "Narrow salary report filters; complete source detail exceeds 10000 rows")
    return rows


async def salary_components(company_id, start, end, site_ids, user=None):
    actor = user or {"company_id": company_id, "is_owner": True}
    # Single-site actors get their own site's share of mixed-site payroll, never other sites' shares.
    allowed = restricted_salary_sites(actor)
    selected = set(site_ids) & set(allowed) if allowed else set(site_ids)
    from rejected_rule import counting
    slips = await bounded(db.salary_slips.find(counting({"company_id": company_id, "financial_contract_version": 2,
        "salary_date": {"$gte": start, "$lte": end}, **salary_share_scope(actor)}), {"_id": 0}))
    payments = await bounded(db.salary_payments.aggregate(salary_payment_pipeline(actor,
        counting({"payment_date": {"$gte": start, "$lte": end}}), share=True) + [{"$project": {"_id": 0}}]))
    parent_ids = list({row.get("slip_id") for row in payments if row.get("slip_id")})
    parents = await bounded(db.salary_slips.find({"company_id": company_id, "id": {"$in": parent_ids},
        **salary_share_scope(actor)}, {"_id": 0})) if parent_ids else []
    parents = {row["id"]: row for row in parents}
    by_site = defaultdict(lambda: {"earned": 0, "cash": 0, "legacy_cash": 0, "count": 0})
    rows, cash_rows, unresolved = [], [], 0
    unallocated = 0
    for slip in slips:
        allocations = slip.get("site_costs") or []
        if not allocations:
            unresolved += 1
            unallocated += slip.get("salary_cost", 0)
        for share in allocations:
            if share.get("site_id") not in selected:
                continue
            value = share.get("cost")
            if value is None:
                unresolved += 1
                continue
            sid = share["site_id"]
            by_site[sid]["earned"] += value
            by_site[sid]["count"] += 1
            rows.append({"id": slip["id"], "site_id": sid, "date": slip["salary_date"], "source": "Salary earned",
                "category": slip.get("staff_name") or "Payroll", "amount": money(value), "basis": "Original slip allocation"})
    for payment in payments:
        parent = parents.get(payment.get("slip_id"), {})
        allocations = payment.get("site_costs") or parent.get("site_costs") or []
        if not allocations:
            unresolved += 1
            continue
        try:
            shares = allocate_salary_cost(money(payment.get("amount", 0)), allocations)
        except HTTPException:
            unresolved += 1
            continue
        legacy = parent.get("financial_contract_version") != 2 and payment.get("financial_contract_version") != 2
        for share, value in shares:
            sid = share.get("site_id")
            if sid not in selected:
                continue
            by_site[sid]["cash"] += value
            cash_rows.append({"id": payment["id"], "site_id": sid, "date": payment["payment_date"],
                "source": "Salary paid", "category": payment.get("staff_name") or "Payroll", "amount": value,
                "basis": "Original payment/slip allocation; not current staff assignment"})
            if legacy:
                by_site[sid]["legacy_cash"] += value
                by_site[sid]["count"] += 1
                rows.append({**cash_rows[-1], "source": "Legacy salary cash basis"})
    for values in by_site.values():
        for key in ("earned", "cash", "legacy_cash"):
            values[key] = money(values[key])
    return {"by_site": dict(by_site), "rows": rows, "cash_rows": cash_rows,
        "unresolved_source_count": unresolved, "unallocated_earned_cost": money(unallocated),
        "basis": "Earned payroll; explicit legacy cash fallback. Paid salary shown separately."}