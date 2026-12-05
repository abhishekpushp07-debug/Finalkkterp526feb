"""Gross salary payable and staff advances at cutoff, with immutable allocation shares."""
from collections import defaultdict
from fastapi import HTTPException

from financial_report_common import complete, scoped, requested_sites, group
from access_control.salary_scope import salary_scope
from payment_sources import allocate_salary_cost, running_payout_split
from rejected_rule import counting
from supplier_settlement import money


async def staff_positions(user, end, site_ids=None):
    cid, scope = user["company_id"], scoped(user, site_ids)
    selected = scope.get("site_id", {}).get("$in", [])
    slips = await complete("salary_slips", counting({"company_id": cid, **salary_scope(user, requested_sites(site_ids)), "$or": [
        {"financial_contract_version": 2, "salary_date": {"$lte": end}},
        {"financial_contract_version": {"$ne": 2}, "month": {"$lte": end[:7]}}]}))
    from opening_adapters import salary_openings
    slips.extend(await salary_openings(user, site_ids, end))
    ids = [s["id"] for s in slips]
    staff = await complete("salary_staff", {"company_id": cid, "id": {"$in": [s.get("staff_id") for s in slips]}})
    parties = {s["id"]: s.get("masters_party_id") for s in staff}
    payments = await complete("salary_payments", counting({"company_id": cid, "slip_id": {"$in": ids}, "payment_date": {"$lte": end}}))
    recovery = await complete("staff_advance_settlements", counting({"company_id": cid, "salary_slip_id": {"$in": ids}, "settlement_date": {"$lte": end}}))
    pays, recoveries = group(payments, "slip_id"), group(recovery, "salary_slip_id")
    salary_rows, advance_rows, missing = [], [], []
    for slip in slips:
        if slip.get("financial_contract_version") != 2 or "salary_entitlement" not in slip:
            missing.append({"source_id": slip["id"], "status": "Legacy payroll entitlement/history unavailable"})
            continue
        recovered = money(sum(r["amount"] for r in recoveries[slip["id"]] if str(r.get("settlement_type", "")).startswith("salary_recovery")))
        shares = slip.get("site_costs", [])
        try:
            net = allocate_salary_cost(money(slip["salary_entitlement"] - recovered), shares)
            earned = dict((share["site_id"], amount) for share, amount in
                          allocate_salary_cost(money(slip.get("salary_cost", 0)), shares))
            entitled = dict((share["site_id"], amount) for share, amount in
                            allocate_salary_cost(money(slip["salary_entitlement"]), shares))
            paid = defaultdict(float)
            for parts in running_payout_split(pays[slip["id"]], shares).values():
                for site, amount in parts:
                    paid[site] += amount
        except HTTPException as error:
            missing.append({"source_id": slip["id"], "status": str(error.detail)})
            continue
        for share, entitlement in net:
            sid = share["site_id"]
            if selected and sid not in selected:
                continue
            due = money(entitlement - paid[sid])
            salary_rows.append({"source_id": slip["id"], "source_type": "opening" if slip.get("source_opening_balance_id") else "salary_slip", "staff_id": slip.get("staff_id"),
                "staff": slip.get("staff_name", ""), "staff_party_id": slip.get("staff_party_id") or parties.get(slip.get("staff_id")), "site_id": sid, "date": slip["salary_date"],
                "entitlement_after_dated_recovery": entitlement, "salary_cash_paid": money(paid[sid]),
                "salary_earned": 0 if slip.get("source_opening_balance_id") else earned[sid],
                "salary_entitlement": entitled[sid], "salary_recovered": money(entitled[sid] - entitlement),
                "salary_payable": max(due, 0), "salary_overpayment": max(-due, 0)})
    advances = await complete("staff_advances", counting({**scope, "advance_date": {"$lte": end}}))
    settlements = await complete("staff_advance_settlements", counting({"company_id": cid, "advance_id": {"$in": [a["id"] for a in advances]}, "settlement_date": {"$lte": end}}))
    grouped = group(settlements, "advance_id")
    for advance in advances:
        supported = advance.get("financial_contract_version") == 2
        row = {"source_id": advance["id"], "source_type": "opening" if advance.get("source_opening_balance_id") else "staff_advance", "staff_party_id": advance.get("staff_party_id"), "site_id": advance.get("site_id"),
            "date": advance["advance_date"], "issued": money(advance["amount"]),
            "advance_outstanding": money(advance["amount"] - sum(s["amount"] for s in grouped[advance["id"]])) if supported else None}
        advance_rows.append(row)
        if not supported:
            missing.append({"source_id": advance["id"], "status": "Legacy advance settlement history unavailable"})
    return {"salary": salary_rows, "advances": advance_rows, "missing_history": missing}