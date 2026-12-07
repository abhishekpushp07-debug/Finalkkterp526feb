"""Current Status salary: earned V2 cost plus labelled original-source cash comparison.
Kharcha Pocket 4 (owner 2026-12-07, flag KHARCHA_STAFF_PAID_V27): the salary kharcha is the salary PAID (at the payment's own site split)
plus the Salary TDS deposited with the Govt (at the slip's site); earned salary stays only the staff member's baaki."""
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
    by_site = defaultdict(lambda: {"earned": 0, "cash": 0, "legacy_cash": 0, "tds_deposited": 0, "count": 0})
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
                "source": "Salary paid" if value >= 0 else "Salary payment reversed", "category": payment.get("staff_name") or "Payroll", "amount": value,
                "source_type": "salary_payment", "party_id": payment.get("staff_party_id"), "checked_status": payment.get("checked_status") or "unchecked",
                "basis": "Original payment/slip allocation; not current staff assignment"})
            if legacy:
                by_site[sid]["legacy_cash"] += value
                by_site[sid]["count"] += 1
                rows.append({**cash_rows[-1], "source": "Legacy salary cash basis"})
    from profit_rules import staff_paid_rule
    paid_rule = staff_paid_rule()
    tds_rows = await tds_deposit_rows(company_id, start, end, selected) if paid_rule else []
    for row in tds_rows:
        by_site[row["site_id"]]["tds_deposited"] += row["amount"]
    for values in by_site.values():
        for key in ("earned", "cash", "legacy_cash", "tds_deposited"):
            values[key] = money(values.get(key, 0))
        values["kharcha"] = money(values["cash"] + values["tds_deposited"]) if paid_rule else money(values["earned"] + values["legacy_cash"])
    if paid_rule:
        kharcha_rows = cash_rows + tds_rows
        counts = defaultdict(int)
        for row in kharcha_rows:
            counts[row["site_id"]] += 1
        for sid, values in by_site.items():
            values["count"] = counts.get(sid, 0)
    return {"by_site": dict(by_site), "rows": kharcha_rows if paid_rule else rows, "earned_rows": rows, "cash_rows": cash_rows,
        "unresolved_source_count": unresolved, "unallocated_earned_cost": money(unallocated),
        "company_level_cost": 0.0 if paid_rule else money(unallocated), "paid_rule": paid_rule,
        "basis": ("Salary paid (payment's site split) + Salary TDS deposited; earned salary is only the staff's baaki." if paid_rule
                  else "Earned payroll; explicit legacy cash fallback. Paid salary shown separately.")}


async def tds_deposit_rows(company_id, start, end, selected):
    """Salary TDS deposited with the Govt in the period, one row per slip line at the slip's site; a cancel is its own minus entry."""
    from rejected_rule import counting
    deposits = await bounded(db.salary_tds_deposits.find(counting({"company_id": company_id, "is_deleted": {"$ne": True},
        "deposit_date": {"$gte": start, "$lte": end}}), {"_id": 0, "id": 1, "deposit_no": 1, "deposit_date": 1, "lines": 1, "reverses_deposit_id": 1,
                                                       "checked_status": 1}))
    rows = []
    for d in deposits:
        for x in d.get("lines") or []:
            if x.get("site_id") in selected and money(x.get("amount") or 0):
                rows.append({"id": d["id"], "site_id": x["site_id"], "date": d["deposit_date"],
                             "source": "Salary TDS deposit cancelled" if d.get("reverses_deposit_id") else "Salary TDS deposited",
                             "category": x.get("staff_name") or "Payroll", "amount": money(x["amount"]), "source_type": "salary_tds",
                             "party_id": x.get("party_id"), "checked_status": d.get("checked_status") or "unchecked",
                             "basis": f"{d.get('deposit_no') or ''} · Salary TDS Govt ko jama (salary ka hissa)".strip(" ·")})
    return rows