"""S01 register, S02 site cost, S05 components and S06 designation from payroll-time slip facts.

Earned figures (gross, employee deductions, entitlement, employer contributions) come from the slip as run;
recoveries and payouts are dated sources counted through the cash cutoff, so a later payout or reversal never
rewrites an earlier as-of view. Site figures use the slip's stored allocation; today's staff master is not used.
A site filter shows that site's paise share of every amount, so Site A + Site B always equals All Sites.
"""
from collections import defaultdict

from access_control.salary_scope import salary_scope
from financial_report_common import complete, scoped, period_bounds, report
from payment_sources import allocate_salary_cost
from salary_report_ctc import month_cutoff, slip_cost_shares
from staff_report_positions import staff_positions
from rejected_rule import counting
from supplier_settlement import money

RECOVERY_CODE = "advance_recovery"


def earning_window(month, date_from, date_to):
    """Slips earned in the month / date range; cash counted through date_to (default today)."""
    end, _ = period_bounds(date_from, date_to)
    if month:
        return month + "-01", month_cutoff(month), end
    return date_from, end, end


def selected_sites(user, site_id):
    return set(scoped(user, site_id).get("site_id", {}).get("$in", []))


async def period_slips(user, site_id, start, earned_to, designation=None, search=None, staff_id=None):
    when = {"$lte": earned_to, **({"$gte": start} if start else {})}
    q = {"company_id": user["company_id"], **salary_scope(user, site_id), "$or": [
        {"financial_contract_version": 2, "salary_date": when},
        {"financial_contract_version": {"$ne": 2}, "month": {k: v[:7] for k, v in when.items()}}]}
    if designation:
        q["designation"] = designation
    if staff_id:
        q["staff_id"] = {"$in": [s for s in staff_id.split(",") if s]}
    slips = await complete("salary_slips", counting(q), 5000)
    if search:
        slips = [s for s in slips if search.casefold() in s.get("staff_name", "").casefold()]
    return sorted(slips, key=lambda s: (s["month"], s.get("staff_name", "")))


async def dated_positions(user, end, site_id):
    """(slip id → site rows) of dated entitlement/recovery/payout through the cutoff."""
    positions = await staff_positions(user, end, site_id)
    rows = defaultdict(list)
    for row in positions["salary"]:
        rows[row["source_id"]].append(row)
    return rows, {m["source_id"] for m in positions["missing_history"]}


def split_components(rows, allocations, part, target=None):
    """Each component by name; with a site part, its paise share. A rounding paisa sits on the largest component so parts add to target."""
    out = defaultdict(float)
    for row in rows:
        amount = row.get("amount", 0) if part is None else sum(
            value for share, value in allocate_salary_cost(row.get("amount", 0), allocations) if share["site_id"] in part)
        out[row["name"]] = money(out[row["name"]] + amount)
    gap = money(target - sum(out.values())) if part is not None and target is not None and out else 0
    if gap:
        top = max(out, key=out.get)
        out[top] = money(out[top] + gap)
    return dict(out)


def slip_part(slip, selected):
    """Selected sites when they cover only part of the slip; None = the whole slip."""
    sites = {row["site_id"] for row in slip.get("site_costs", [])}
    return selected & sites if selected and not sites <= selected else None


def slip_facts(slip, site_rows, unknown, selected=None):
    """Register line: payroll-time earnings, then dated recovery and cash through the cutoff (site share when filtered)."""
    part = slip_part(slip, selected)
    contributions = slip.get("employer_contributions")
    employee = [d for d in slip.get("deductions", []) if d.get("code") != RECOVERY_CODE]
    known = slip["id"] not in unknown and slip.get("salary_entitlement") is not None
    allocations = slip.get("site_costs", [])
    if part is None:
        gross, entitlement = slip.get("gross"), slip.get("salary_entitlement")
        pf = contributions.get("pf") if contributions else None
        esi = contributions.get("esi") if contributions else None
    else:
        shares = slip_cost_shares(slip, part)
        gross = money(sum(r["gross"] for r in shares))
        entitlement = money(sum(r["salary_entitlement"] for r in site_rows)) if known else None
        pf = money(sum(r["employer_pf"] for r in shares)) if contributions else None
        esi = money(sum(r["employer_esi"] for r in shares)) if contributions else None
    earnings = split_components(slip.get("earnings", []), allocations, part, gross)
    deductions = split_components(employee, allocations, part, money(gross - entitlement) if entitlement is not None else None)
    salary_tds = money(sum(split_components([d for d in employee if d.get("code") == "salary_tds"], allocations, part).values()))
    recovered = money(sum(r["salary_recovered"] for r in site_rows)) if known else None
    paid = money(sum(r["salary_cash_paid"] for r in site_rows)) if known else None
    net = money(entitlement - recovered) if known else None
    residual = money(net - paid) if known else None
    shown = [row for row in allocations if part is None or row["site_id"] in part]
    return {"source_id": slip["id"], "source_type": "salary_slip", "month": slip["month"], "staff_id": slip["staff_id"],
        "staff_name": slip.get("staff_name", ""), "designation": slip.get("designation") or "Unassigned",
        "slip_part": "Whole slip" if part is None else "Site share",
        "sites": ", ".join(f"{s.get('site_name') or s['site_id']} {float(s.get('allocation_pct') or 0):g}%" for s in shown),
        "earnings": earnings, "employee_deduction_components": deductions,
        "gross": gross, "employee_deductions": money(sum(deductions.values())), "salary_tds": salary_tds,
        "entitlement_before_recovery": entitlement, "advance_recovered": recovered, "net_payable": net,
        "paid_through_cutoff": paid, "residual_due": residual,
        "status": "history unavailable" if not known else "paid" if residual <= 0 else "partial" if paid > 0 else "unpaid",
        "employer_pf": pf, "employer_esi": esi, "ctc": money(gross + pf + esi) if contributions and gross is not None else None}


async def with_tds_deposits(user, rows, end):
    """Each line with Salary TDS says whether it is deposited on the cutoff (challan, date) or still to deposit. A line is deposited whole."""
    import salary_tds
    marks = await salary_tds.deposit_marks(user["company_id"], [r["source_id"] for r in rows if r["salary_tds"] > 0], end)
    for r in rows:
        mark = marks.get(r["source_id"])
        r["salary_tds_deposited"] = r["salary_tds"] if mark else 0.0
        r["salary_tds_to_deposit"] = money(r["salary_tds"] - r["salary_tds_deposited"])
        r["salary_tds_status"] = salary_tds.mark_text(r["salary_tds"], mark)
    return rows


def tds_totals(rows):
    return {key: money(sum(r[key] for r in rows)) for key in ("salary_tds", "salary_tds_deposited", "salary_tds_to_deposit")}


def totals(rows, keys):
    return {key: None if any(r[key] is None for r in rows) else money(sum(r[key] for r in rows)) for key in keys}


MONEY = ("gross", "employee_deductions", "entitlement_before_recovery", "advance_recovered", "net_payable",
         "paid_through_cutoff", "residual_due", "employer_pf", "employer_esi", "ctc")
BASIS = ("Earned amounts are the payslip as run. Advance recovery and salary cash are dated sources counted through "
         "the cash cutoff. Net payable = entitlement − recovery; residual = net payable − cash. Employer PF/ESI add to "
         "CTC, not to what the employee receives.")
SITE_BASIS = (" With a site filter every amount is that site's paise share from the slip's stored split, so the sites "
              "add up exactly to All Sites.")


async def register_report(user, month=None, site_id=None, designation=None, payment_status=None, search=None,
                          date_from=None, date_to=None, staff_id=None):
    start, earned_to, end = earning_window(month, date_from, date_to)
    slips = await period_slips(user, site_id, start, earned_to, designation, search, staff_id)
    positions, unknown = await dated_positions(user, end, site_id)
    selected = selected_sites(user, site_id)
    rows = await with_tds_deposits(user, [slip_facts(s, positions[s["id"]], unknown, selected) for s in slips], end)
    if payment_status:
        rows = [r for r in rows if r["status"] == payment_status]
    summary = {"total_slips": len(rows), "staff_count": len({r["staff_id"] for r in rows}), **totals(rows, MONEY), **tds_totals(rows),
        **{f"{k}_count": sum(r["status"] == k for r in rows) for k in ("paid", "partial", "unpaid")}}
    return report("Salary Register", start, end, summary, basis=BASIS + SITE_BASIS,
                  salary_slips=[{k: v for k, v in r.items() if k != "staff_id"} for r in rows])


async def site_cost_report(user, month=None, site_id=None, date_from=None, date_to=None, staff_id=None):
    start, earned_to, end = earning_window(month, date_from, date_to)
    selected = selected_sites(user, site_id)
    slips = await period_slips(user, site_id, start, earned_to, staff_id=staff_id)
    positions, unknown = await dated_positions(user, end, site_id)
    sites = defaultdict(lambda: {"staff": set(), "slips": 0, "gross": 0, "employer_pf": 0, "employer_esi": 0, "ctc": 0,
                                 "entitlement": 0, "advance_recovered": 0, "paid_through_cutoff": 0, "unknown": False})
    for slip in slips:
        for share in slip_cost_shares(slip, selected):
            row = sites[share["site_id"]]
            row["site"] = share["site"]
            row["staff"].add(slip["staff_id"])
            row["slips"] += 1
            for key in ("gross", "employer_pf", "employer_esi", "ctc"):
                if share[key] is None:
                    row["unknown"] = True
                else:
                    row[key] = money(row[key] + share[key])
        if slip["id"] in unknown:
            for share in slip.get("site_costs", []):
                sites[share["site_id"]]["unknown"] = True
        for dated in positions[slip["id"]]:
            row = sites[dated["site_id"]]
            row["entitlement"] = money(row["entitlement"] + dated["salary_entitlement"])
            row["advance_recovered"] = money(row["advance_recovered"] + dated["salary_recovered"])
            row["paid_through_cutoff"] = money(row["paid_through_cutoff"] + dated["salary_cash_paid"])
    data = []
    for site_key, row in sites.items():
        due = money(row["entitlement"] - row["advance_recovered"] - row["paid_through_cutoff"])
        data.append({"site_id": site_key, "site": row.get("site", site_key), "staff_count": len(row["staff"]), "slip_count": row["slips"],
            "gross_salary_cost": row["gross"], "employer_pf": row["employer_pf"], "employer_esi": row["employer_esi"],
            "ctc": None if row["unknown"] else row["ctc"], "entitlement": row["entitlement"],
            "advance_recovered": row["advance_recovered"], "paid_through_cutoff": row["paid_through_cutoff"],
            "salary_due": None if row["unknown"] else due})
    data.sort(key=lambda r: r["site"])
    summary = {"total_sites": len(data), "staff_count": len({s for r in sites.values() for s in r["staff"]}),
        **totals([{**r} for r in data], ("gross_salary_cost", "employer_pf", "employer_esi", "ctc", "entitlement",
                                          "advance_recovered", "paid_through_cutoff", "salary_due"))}
    return report("Site-wise Salary Cost", start, end, summary,
        basis="Gross cost and employer contributions use each payslip's stored site split (exact paise). Entitlement, "
              "recovery and cash are split the same way and counted through the cutoff; due = entitlement − recovery − cash. "
              "Moving staff to another site later never moves past cost.", sites=data)


async def components_report(user, month=None, site_id=None, designation=None, date_from=None, date_to=None, staff_id=None):
    start, earned_to, end = earning_window(month, date_from, date_to)
    slips = await period_slips(user, site_id, start, earned_to, designation, staff_id=staff_id)
    positions, unknown = await dated_positions(user, end, site_id)
    selected = selected_sites(user, site_id)
    facts = await with_tds_deposits(user, [slip_facts(s, positions[s["id"]], unknown, selected) for s in slips], end)
    earnings, deductions = defaultdict(float), defaultdict(float)
    for fact in facts:
        for name, amount in fact["earnings"].items():
            earnings[name] = money(earnings[name] + amount)
        for name, amount in fact["employee_deduction_components"].items():
            deductions[name] = money(deductions[name] + amount)
    summary = {"total_slips": len(slips), "total_earnings": money(sum(earnings.values())), **totals(facts, MONEY[:2]),
        "employee_deductions_by_component": money(sum(deductions.values())), **totals(facts, MONEY[2:5]), **tds_totals(facts),
        **totals(facts, ("employer_pf", "employer_esi", "ctc"))}
    return report("Salary Components Breakdown", start, end, summary,
        basis="Earning components add up to gross. Gross − employee deductions (PF, ESI, Salary TDS, penalty) = entitlement; entitlement − "
              "dated advance recovery = net payable. Recovery is settlement of an advance, not income. " + BASIS.split(". ")[-1] + SITE_BASIS,
        earnings=[{"component": k, "type": "Earning", "amount": v} for k, v in sorted(earnings.items(), key=lambda x: -x[1])],
        employee_deductions=[{"component": k, "type": "Deduction", "amount": v} for k, v in sorted(deductions.items(), key=lambda x: -x[1])],
        employer_contributions=[{"component": "Employer PF", "amount": summary["employer_pf"]},
                                {"component": "Employer ESI", "amount": summary["employer_esi"]}])


async def designation_report(user, month=None, site_id=None, date_from=None, date_to=None, staff_id=None):
    start, earned_to, end = earning_window(month, date_from, date_to)
    slips = await period_slips(user, site_id, start, earned_to, staff_id=staff_id)
    positions, unknown = await dated_positions(user, end, site_id)
    selected = selected_sites(user, site_id)
    groups = defaultdict(list)
    for slip in slips:
        fact = slip_facts(slip, positions[slip["id"]], unknown, selected)
        groups[fact["designation"]].append(fact)
    data = [{"designation": name, "headcount": len({r["staff_id"] for r in rows}), "slip_count": len(rows), **totals(rows, MONEY)}
            for name, rows in sorted(groups.items())]
    summary = {"total_designations": len(data), "staff_count": len({s["staff_id"] for s in slips}),
               "total_slips": len(slips), **totals(data, MONEY)}
    return report("Designation-wise Salary Summary", start, end, summary,
        basis="Grouped by the designation recorded on each payslip, so a later promotion never regroups earlier months. "
              "Headcount counts each staff once per designation. " + BASIS + SITE_BASIS, designations=data)
