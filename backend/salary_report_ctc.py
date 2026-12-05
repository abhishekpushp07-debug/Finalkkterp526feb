"""Employer cost uses payroll-time facts, never today's mutable staff flags."""
from collections import defaultdict
from calendar import monthrange
from datetime import date
from fastapi import HTTPException
from access_control.salary_scope import salary_scope
from financial_report_common import complete, scoped, period_bounds, report
from payment_sources import allocate_salary_cost
from rejected_rule import counting
from supplier_settlement import money


def month_cutoff(month, explicit=None):
    if explicit or not month:
        return explicit
    try:
        day = date.fromisoformat(month + "-01")
        return day.replace(day=monthrange(day.year, day.month)[1]).isoformat()
    except (TypeError, ValueError):
        raise HTTPException(422, "Month must be YYYY-MM")


def employer_snapshot(staff, base):
    # Preserve existing configured product rates; this is not a statutory-rate lookup.
    return {"pf": money(base * .12) if staff.get("pf_enabled") else 0,
        "esi": money(base * .0325) if staff.get("esi_enabled") else 0,
        "base": base, "pf_rate": 12, "esi_rate": 3.25, "basis": "Payroll-time configured employer contribution"}


def slip_cost_shares(slip, selected=None):
    snapshot = slip.get("employer_contributions")
    allocations = slip.get("site_costs", [])
    if not allocations:
        # Company-wide historical records can have known gross but no original
        # allocation. Do not fabricate a site or turn the missing cost into zero.
        return [] if selected else [{"source_id": slip["id"], "source_type": "salary_slip",
            "staff_id": slip["staff_id"], "staff": slip.get("staff_name", ""),
            "site_id": None, "site": "Unallocated", "month": slip["month"], "date": slip.get("salary_date"),
            "gross": slip.get("gross"), "employer_pf": None, "employer_esi": None, "ctc": None,
            "history_status": "Payroll allocation/contribution history unavailable"}]
    gross = {r["site_id"]: amount for r, amount in allocate_salary_cost(slip.get("gross", 0), allocations)}
    pf = {r["site_id"]: amount for r, amount in allocate_salary_cost(snapshot["pf"], allocations)} if snapshot is not None else {}
    esi = {r["site_id"]: amount for r, amount in allocate_salary_cost(snapshot["esi"], allocations)} if snapshot is not None else {}
    rows = []
    for share in allocations:
        sid = share["site_id"]
        if selected and sid not in selected:
            continue
        g = share.get("cost", gross[sid]) if slip.get("financial_contract_version") == 2 else gross[sid]
        rows.append({"source_id": slip["id"], "source_type": "salary_slip", "staff_id": slip["staff_id"],
            "staff": slip.get("staff_name", ""), "site_id": sid, "site": share.get("site_name", sid), "month": slip["month"],
            "date": slip.get("salary_date"), "gross": g, "employer_pf": pf.get(sid), "employer_esi": esi.get(sid),
            "ctc": money(g + pf[sid] + esi[sid]) if snapshot is not None else None,
            "history_status": "Recorded employer contribution" if snapshot is not None else "Employer contribution history unavailable"})
    return rows


def ctc_totals(rows):
    known = all(r["ctc"] is not None for r in rows)
    return {"gross": money(sum(r["gross"] for r in rows)) if all(r["gross"] is not None for r in rows) else None,
        "known_gross": money(sum(r["gross"] or 0 for r in rows)),
        **{key: money(sum(r[key] or 0 for r in rows)) if known else None for key in ("employer_pf", "employer_esi", "ctc")},
        "known_ctc": money(sum(r["ctc"] or 0 for r in rows)), "missing_history_count": len({r["source_id"] for r in rows if r["ctc"] is None}),
        "staff_count": len({r["staff_id"] for r in rows})}


async def ctc_report(view, user, site_id=None, staff_id=None, month=None, date_from=None, date_to=None,
                     designation=None, payment_status=None):
    end, _ = period_bounds(date_from, month_cutoff(month, date_to))
    scope = scoped(user, site_id)
    selected = set(scope.get("site_id", {}).get("$in", []))
    q = {"company_id": user["company_id"], **salary_scope(user, site_id), "$or": [
        {"financial_contract_version": 2, "salary_date": {"$lte": end, **({"$gte": date_from} if date_from else {})}},
        {"financial_contract_version": {"$ne": 2}, "month": {"$lte": end[:7], **({"$gte": date_from[:7]} if date_from else {})}}]}
    if month:
        q["month"] = month
    if staff_id:
        q["staff_id"] = {"$in": staff_id.split(",")}
    if designation:
        q["designation"] = designation
    slips = await complete("salary_slips", counting(q), 5000)
    if payment_status:
        from staff_report_positions import staff_positions
        balances = defaultdict(lambda: {"due": 0, "paid": 0})
        for p in (await staff_positions(user, end, site_id))["salary"]:
            balances[p["source_id"]]["due"] += p["salary_payable"]
            balances[p["source_id"]]["paid"] += p["salary_cash_paid"]
        slips = [s for s in slips if ("unavailable" if s["id"] not in balances else "paid" if balances[s["id"]]["due"] == 0 else "partial" if balances[s["id"]]["paid"] > 0 else "unpaid") == payment_status]
    rows = [r for s in slips for r in slip_cost_shares(s, selected)]
    groups = defaultdict(list)
    for row in rows:
        groups[row["site_id"] if view == "site-wise" else row["month"] if view == "month-wise" else row["staff_id"]].append(row)
    data = [{("site" if view == "site-wise" else "month" if view == "month-wise" else "staff"): values[0]["site"] if view == "site-wise" else key if view == "month-wise" else values[0]["staff"],
        **ctc_totals(values)} for key, values in groups.items()]
    total = ctc_totals(rows)
    summary = {"total_gross": total["gross"], "known_gross": total["known_gross"], "total_ctc": total["ctc"], "known_ctc": total["known_ctc"],
        "total_employer_pf": total["employer_pf"], "total_employer_esi": total["employer_esi"],
        "missing_history_count": total["missing_history_count"], "staff_count": total["staff_count"]}
    result = report(view.capitalize() + " CTC", date_from, end, summary,
        basis="Gross and employer contributions allocated with original payroll shares and exact paise. No arrears opening or salary payout adds CTC. Missing historical employer contributions remain unavailable, never inferred from current staff settings.",
        breakdown=data, sources=rows)
    return {**result, "data": data, "tiles": summary}