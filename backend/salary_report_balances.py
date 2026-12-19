"""Dated salary liability reports, distinct from payroll cost and advance assets."""
from collections import defaultdict
from financial_report_common import complete, scoped, period_bounds, report, inside
from access_control.salary_scope import salary_scope
from staff_report_positions import staff_positions
from rejected_rule import counting
from supplier_settlement import money
from salary_report_ctc import slip_cost_shares, ctc_totals


async def salary_balance_report(user, site_id=None, staff_id=None, date_from=None, date_to=None,
                                designation=None, search=None, name="Total Salary Report"):
    end, previous = period_bounds(date_from, date_to)
    scope = scoped(user, site_id)
    selected = set(scope.get("site_id", {}).get("$in", []))
    current = await staff_positions(user, end, site_id)
    before = await staff_positions(user, previous, site_id) if previous else {"salary": [], "advances": []}
    slips = await complete("salary_slips", counting({"company_id": user["company_id"], **salary_scope(user, site_id), "$or": [
        {"financial_contract_version": 2, "salary_date": {"$lte": end}},
        {"financial_contract_version": {"$ne": 2}, "month": {"$lte": end[:7]}}]}))
    historical_ids = {s["staff_id"] for s in slips} | {s["staff_id"] for s in current["salary"]}
    profiles = await complete("salary_staff", {"company_id": user["company_id"], "record_type": "staff_master", "$or": [
        {"status": "active", **salary_scope(user, site_id, "site_allocations")}, {"id": {"$in": list(historical_ids)}}]}, 5000)
    requested = set(staff_id.split(",")) if staff_id else None
    profiles = [p for p in profiles if (not requested or p["id"] in requested)
        and (not designation or p.get("designation") == designation)
        and (not search or search.casefold() in p.get("name", "").casefold())]
    allowed_ids = {p["id"] for p in profiles}
    grouped, opening, earned = defaultdict(list), defaultdict(list), defaultdict(list)
    for rows, into in ((current["salary"], grouped), (before["salary"], opening)):
        for s in rows:
            into[s["staff_id"]].append(s)
    for s in slips:
        when = s.get("salary_date") or s.get("month", "") + "-01"
        if inside(when, date_from, end):
            earned[s["staff_id"]].append(s)
    missing_ids = {r.get("source_id") for r in current["missing_history"]}
    data = []
    for staff in profiles:
        sid, party = staff["id"], staff.get("masters_party_id")
        source, prior = grouped[sid], opening[sid]
        entitlement = money(sum(r["entitlement_after_dated_recovery"] for r in source))
        paid = money(sum(r["salary_cash_paid"] for r in source))
        balance = money(entitlement - paid)
        advance = money(sum(r["advance_outstanding"] or 0 for r in current["advances"] if r["staff_party_id"] == party))
        prior_due = money(sum(r["entitlement_after_dated_recovery"] - r["salary_cash_paid"] for r in prior))
        arrears = money(sum(r["entitlement_after_dated_recovery"] for r in source if r["source_type"] == "opening" and inside(r["date"], date_from, end)))
        cost = money(sum(sc.get("cost", 0) for s in earned[sid] if s.get("financial_contract_version") == 2
            for sc in s.get("site_costs", []) if not selected or sc["site_id"] in selected))
        incomplete = any(s["id"] in missing_ids for s in slips if s["staff_id"] == sid)
        # Older slips lack employer contribution snapshots. Current staff flags
        # cannot be used to rewrite historical CTC; gross remains available.
        ctc = ctc_totals([r for s in earned[sid] for r in slip_cost_shares(s, selected)])["ctc"]
        data.append({"staff_id": sid, "staff_name": staff["name"], "designation": staff.get("designation", ""),
            "base_salary": staff.get("base_salary", 0), "total_salary_due": None if incomplete else entitlement,
            "total_salary_paid": paid, "total_paid": paid, "balance": None if incomplete else balance,
            "outstanding": None if incomplete else balance, "salary_payable": None if incomplete else max(balance, 0),
            "salary_overpayment": None if incomplete else max(-balance, 0),
            "advance_outstanding": advance, "combined_balance": None if incomplete else money(balance - advance),
            "opening_salary_balance": prior_due,
            "opening_arrears_introduced": arrears,   # NC-18: arrears once (their own column), so opening + arrears + earned − paid = closing on every line
            "period_salary_entitlement_change": money(entitlement - sum(r["entitlement_after_dated_recovery"] for r in prior) - arrears),
            "period_salary_paid": money(paid - sum(r["salary_cash_paid"] for r in prior)),
            "period_earned_salary_cost": cost, "months": len({s["month"] for s in earned[sid]}), "ctc": ctc,
            "ctc_history_status": "Source contribution history available" if ctc is not None else "Employer contribution snapshot unavailable; gross cost shown separately",
            "status": "History incomplete" if incomplete else "Dues" if balance > 0 else "Overpaid" if balance < 0 else "Settled",
            "sources": [{"source_id": r["source_id"], "source_type": r["source_type"]} for r in source]})
    data.sort(key=lambda r: abs(r["balance"] or 0), reverse=True)
    missing = [m for m in current["missing_history"] if m.get("source_id") in {s["id"] for s in slips if s["staff_id"] in allowed_ids}]
    summary = {"total_staff": len(data), "total_salary_due": money(sum(r["total_salary_due"] or 0 for r in data)),
        "total_salary_paid": money(sum(r["total_salary_paid"] for r in data)),
        "total_balance": money(sum(r["balance"] or 0 for r in data)),
        "total_outstanding": money(sum(r["salary_payable"] or 0 for r in data)),
        "total_advance": money(sum(r["advance_outstanding"] for r in data)),
        "total_salary_overpayment": money(sum(r["salary_overpayment"] or 0 for r in data)),
        "period_salary_cost": money(sum(r["period_earned_salary_cost"] for r in data)),
        "total_ctc": None if any(r["ctc"] is None for r in data) else money(sum(r["ctc"] for r in data)),
        "missing_history_count": len(missing), **({} if requested or designation or search else {"advance_outside_staff_list": money(sum(   # NC-17: an Individual's advance with no salary record
            a["advance_outstanding"] or 0 for a in current["advances"] if a["staff_party_id"] not in {p.get("masters_party_id") for p in profiles}))})}
    if missing:
        for key in ("total_salary_due", "total_balance", "total_outstanding"):
            summary["known_" + key] = summary[key]
            summary[key] = None
    result = report(name, date_from, end, summary,
        basis="Closing salary = cumulative entitlement after dated recoveries + arrears opening − salary cash through cutoff. Advance assets remain separate. Period earned salary excludes openings and payouts; historical site allocations retained. Unknown history is not zero.",
        staff=[{k: v for k, v in r.items() if k not in ("total_paid", "outstanding")} for r in data], salary_sources=[s for s in current["salary"] if s["staff_id"] in allowed_ids],
        advance_sources=[a for a in current["advances"] if a["staff_party_id"] in {p.get("masters_party_id") for p in profiles}],
        missing_history=missing)
    return {**result, "data": data, "tiles": summary}