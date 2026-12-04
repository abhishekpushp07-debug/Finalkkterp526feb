"""J29 Resource Utilization, J31 Labour Analysis, J32 Equipment, J33 Subcontractor Performance, J34 Daily, J35 Weekly, J36 Monthly.

Kharcha follows the owner's rule through the same population as E01 / Q18 / Q21 (bill raised, salary earned, advance until adjusted,
interest accrued); paid is cash and never changes kharcha; due is the settlement position. Work quantities, hours and quality are
shown only where they are recorded — never guessed from rupees.
"""
import asyncio
from collections import defaultdict
from datetime import date, timedelta

from company_profit_report import operands, population
from expense_report_sources import FAMILY
from financial_report_common import complete, report, scoped
from supplier_reports import supplier_report
from supplier_settlement import money
from wp_progress_reports import progress
from wp_sources import q3, today
from rejected_rule import counting

OWNER = ("Kharcha = bill raised / salary earned / advance until adjusted / interest accrued (owner's rule, same as Q18 and Q21); "
         "paid = cash, never kharcha; due = what is payable now.")
POSITION_COLS = ("period_invoice_face", "period_cash_paid", "held_retention", "payable_now", "unapplied_advance", "supplier_liability", "net_position")


def party_rows(result):
    return [{"party": r["supplier"], "site": r["site"], "source_id": r["supplier_id"], "type": r["type"], "billed": r["period_invoice_face"],
             "paid": r["period_cash_paid"], "retention_held": r["held_retention"], "payable_now": r["payable_now"], "advance": r["unapplied_advance"],
             "liability": r["supplier_liability"], "net_position": r["net_position"], "unchecked": r.get("unchecked_invoice_face", 0)} for r in result["table"]]


def party_summary(rows):
    keys = ("billed", "paid", "retention_held", "payable_now", "advance", "liability")
    return {**{k: money(sum(r[k] for r in rows)) for k in keys}, "party_count": len({r["source_id"] for r in rows})}


async def monthly_party(user, ids, start, end):
    scope = scoped(user)
    bills, pays = await asyncio.gather(
        complete("bills", counting({**scope, "party_id": {"$in": ids}, "bill_type": {"$ne": "site_transfer_bill"}, "bill_date": {"$gte": start, "$lte": end}}),
                 projection={"_id": 0, "bill_date": 1, "grand_total": 1, "total_amount": 1}),
        complete("payments", counting({**scope, "party_id": {"$in": ids}, "payment_date": {"$gte": start, "$lte": end}}), projection={"_id": 0, "payment_date": 1, "amount": 1}))
    months = defaultdict(lambda: {"billed": 0.0, "paid": 0.0})
    for b in bills:
        months[b["bill_date"][:7]]["billed"] += b.get("grand_total", b.get("total_amount")) or 0
    for p in pays:
        months[p["payment_date"][:7]]["paid"] += p.get("amount") or 0
    return [{"month": k, "billed": money(v["billed"]), "paid": money(v["paid"]), "gap": money(v["billed"] - v["paid"])} for k, v in sorted(months.items())]


async def party_report(user, start, end, types, name, note):
    start = start or f"{(end or today())[:4]}-01-01"
    result = await supplier_report(user, start, end, party_types=",".join(types))
    rows = party_rows(result)
    trend = await monthly_party(user, list({r["source_id"] for r in rows}), start, result["period"]["to"])
    return report(name, start, result["period"]["to"], party_summary(rows), parties=rows, monthly=trend,
                  bills=result["invoice_positions"], basis=f"{OWNER} {note}")


async def labour_analysis(user, start=None, end=None):
    from deps import get_labour_party_types
    types = [t for t in await get_labour_party_types(user["company_id"]) if "labour" in t] or ["labour_contractor"]
    return await party_report(user, start, end, types, "Labour Analysis",
                              "Paid against a bill does not mean that share of work is done; labour headcount / hours are not recorded, so no productivity is shown.")


async def subcontractor_performance(user, start=None, end=None):
    return await party_report(user, start, end, ["subcontractor"], "Subcontractor Performance",
                              "No delay / quality facts are recorded, so no rating or score is given; financial position only.")


async def resource_utilization(user, start=None, end=None):
    from deps import get_payable_party_types
    start = start or f"{(end or today())[:4]}-01-01"
    types = await get_payable_party_types(user["company_id"])
    result, pop = await asyncio.gather(supplier_report(user, start, end, party_types=",".join(types)), population(user, start, end))
    ptype = {r["supplier_id"]: r["type"] for r in result["table"]}
    parties = await complete("parties", {"company_id": user["company_id"]}, projection={"_id": 0, "id": 1, "party_type": 1})
    ptype.update({p["id"]: p.get("party_type") for p in parties})
    label = {"supplier": "Material suppliers", "labour_contractor": "Labour contractors", "subcontractor": "Subcontractors"}
    groups = defaultdict(lambda: {"kharcha": 0.0, "paid": 0.0, "payable_now": 0.0, "advance": 0.0, "entries": 0})
    for r in pop["cost_rows"]:
        if r["family"] in ("supplier_bills", "advance") and r.get("party_id"):
            g = groups[label.get(ptype.get(r["party_id"]), "Other parties")]
        elif r["family"] == "salary":
            g = groups["Staff salary (earned)"]
        else:
            continue
        g["kharcha"] += r["amount"]
        g["entries"] += 1
    for r in result["table"]:
        g = groups[label.get(r["type"], "Other parties")]
        g["paid"] += r["period_cash_paid"]
        g["payable_now"] += r["payable_now"]
        g["advance"] += r["unapplied_advance"]
    equipment = [r for r in pop["cost_rows"] if r.get("source_type") == "expense"]
    eq_ids = {e["id"] for e in await complete("expenses", {**scoped(user), "equipment_id": {"$nin": [None, ""]}, "expense_date": {"$gte": start, "$lte": pop["end"]}},
                                                     projection={"_id": 0, "id": 1})}
    eq = [r for r in equipment if r["source_id"] in eq_ids]
    if eq:
        groups["Equipment charges"].update(kharcha=sum(r["amount"] for r in eq), entries=len(eq))
    rows = [{"resource": k, "kharcha": money(v["kharcha"]), "paid": money(v["paid"]), "payable_now": money(v["payable_now"]),
             "advance": money(v["advance"]), "entries": v["entries"]} for k, v in groups.items()]
    rows.sort(key=lambda r: -r["kharcha"])
    summary = {"kharcha": money(sum(r["kharcha"] for r in rows)), "paid": money(sum(r["paid"] for r in rows)),
               "payable_now": money(sum(r["payable_now"] for r in rows)), "utilisation": "Not recorded"}
    return report("Resource Utilization", start, pop["end"], summary, resources=rows, parties=party_rows(result),
                  basis=f"{OWNER} Utilisation % needs recorded working hours / capacity, which are not kept — so it is not shown (never guessed from cost).")


async def equipment_utilization(user, start=None, end=None):
    start = start or f"{(end or today())[:4]}-01-01"
    end = end or today()
    cid, scope = user["company_id"], scoped(user)
    machines, moves, charges, sites = await asyncio.gather(
        complete("equipment", {"company_id": cid}), complete("equipment_assignments", {"company_id": cid, "effective_date": {"$lte": end}}),
        complete("expenses", counting({**scope, "equipment_id": {"$nin": [None, ""]}, "expense_date": {"$gte": start, "$lte": end}})),
        complete("sites", {"company_id": cid}, projection={"_id": 0, "id": 1, "name": 1}))
    names = {s["id"]: s["name"] for s in sites}
    allowed = set(scope.get("site_id", {}).get("$in", [])) or None
    seen = {c["equipment_id"] for c in charges} | {m["equipment_id"] for m in moves if not allowed or m.get("site_id") in allowed}
    rows = []
    for e in machines:
        if allowed and e["id"] not in seen and e.get("current_site_id") not in allowed:
            continue
        mine = [c for c in charges if c["equipment_id"] == e["id"]]
        rows.append({"equipment": e["name"], "code": e.get("code") or "", "type": e.get("equipment_type", ""), "owner": e.get("owner_type", ""),
                     "current_site": names.get(e.get("current_site_id"), "Not assigned"), "daily_rate": money(e.get("daily_rate") or 0),
                     "charges": money(sum(c.get("amount") or 0 for c in mine)), "charge_count": len(mine),
                     "moves": sum(1 for m in moves if m["equipment_id"] == e["id"] and m["effective_date"] >= start),
                     "usage_hours": "Not recorded", "status": e.get("status", "active")})
    by_id = {e["id"]: e["name"] for e in machines}
    history = [{"date": m["effective_date"], "equipment": by_id.get(m["equipment_id"], ""), "from_site": names.get(m.get("from_site_id"), "—"),
                "to_site": names.get(m.get("site_id"), "Not assigned"), "reason": m.get("reason", "")}
               for m in sorted(moves, key=lambda m: m["effective_date"]) if m["equipment_id"] in by_id and (not allowed or m.get("site_id") in allowed)]
    charge_rows = [{"date": c["expense_date"], "equipment": c.get("equipment_name") or by_id.get(c["equipment_id"], ""), "site": names.get(c.get("site_id"), ""),
                    "ref": c.get("expense_no", ""), "amount": money(c.get("amount") or 0), "source_type": "expense", "source_id": c["id"],
                    "basis": (c.get("equipment_attribution_basis") or "").replace("_", " ")} for c in sorted(charges, key=lambda c: c["expense_date"])]
    summary = {"equipment_count": len(rows), "charges": money(sum(r["charges"] for r in rows)), "move_count": len(history), "utilisation": "Not recorded"}
    return report("Equipment Utilization", start, end, summary, equipment=rows, charges=charge_rows, assignments=history,
                  basis="Charges = expenses linked to the machine (kharcha on their date and charge site; later moves never shift old charges). "
                  "Assignment history = recorded moves. Usage hours / capacity are not recorded, so utilisation % is not shown.")


def activity(pop, pays, cash_in, use):
    lines = defaultdict(lambda: {"entries": 0, "amount": 0.0})
    for r in pop["cost_rows"]:
        g = lines[("Kharcha", FAMILY.get(r["family"], r["family"]))]
        g["entries"] += 1
        g["amount"] += r["amount"]
    for r in pop["rows"]:
        if r["kind"] in ("rg", "oi"):
            g = lines[("Income", "Govt income (owner rule)" if r["kind"] == "rg" else "Other income / FD interest")]
            g["entries"] += 1
            g["amount"] += r["amount"]
    for name, rows, field in (("Paid out (payments)", pays, "amount"), ("Govt money in (cheque / bank)", cash_in, "net_amount")):
        if rows:
            lines[("Cash", name)].update(entries=len(rows), amount=sum(r.get(field) or 0 for r in rows))
    if use:
        lines[("Material", "Material used (net, at stock value)")].update(entries=len(use), amount=sum(u["value"] for u in use))
    order = {"Income": 0, "Kharcha": 1, "Cash": 2, "Material": 3}
    return sorted(({"group": k[0], "line": k[1], "entries": v["entries"], "amount": money(v["amount"])} for k, v in lines.items()),
                  key=lambda r: (order[r["group"]], -abs(r["amount"])))


async def window(user, start, end):
    from wp_sources import stock_use
    scope = scoped(user)
    pop, pays, receipts = await asyncio.gather(
        population(user, start, end), complete("payments", counting({**scope, "payment_date": {"$gte": start, "$lte": end}})),
        complete("govt_receipts", counting({**scope, "receipt_date": {"$gte": start, "$lte": end}})))
    ids = scope.get("site_id", {}).get("$in") or [s["id"] for s in await complete("sites", {"company_id": user["company_id"]}, projection={"_id": 0, "id": 1})]
    use = await stock_use(user["company_id"], ids, {}, start, end)
    s = operands(pop["rows"])
    flows = {"income": s["total_income"], "kharcha": s["total_cost"], "profit_effect": s["net_profit"],
             "paid_out": money(sum(p.get("amount") or 0 for p in pays)), "govt_cash_in": money(sum(r.get("net_amount") or 0 for r in receipts)),
             "material_used_value": money(sum(u["value"] for u in use)), "missing_history_count": len(pop["missing"])}
    entries = [{"date": r["date"], "family": FAMILY.get(r["family"], r["family"]), "site": r.get("site", ""), "party": r.get("party", ""), "ref": r.get("ref", ""),
                "amount": r["amount"], "source_type": r.get("source_type"), "source_id": r.get("source_id")} for r in sorted(pop["cost_rows"], key=lambda r: r["date"])]
    return {"pop": pop, "pays": pays, "receipts": receipts, "use": use, "flows": flows, "entries": entries,
            "activity": activity(pop, pays, [r for r in receipts if r.get("net_amount")], use)}


def material_lines(use):
    out = defaultdict(lambda: {"qty": 0.0, "value": 0.0, "unit": ""})
    for u in use:
        g = out[u["item_name"]]
        g["qty"] += u["qty"]
        g["value"] += u["value"]
        g["unit"] = u["unit"]
    return [{"item_name": k, "unit": v["unit"], "qty": q3(v["qty"]), "value": money(v["value"])} for k, v in sorted(out.items())]


async def daily_progress(user, day=None):
    day = day or today()
    w = await window(user, day, day)
    return report("Daily Progress", day, day, {"day": day, **w["flows"]}, activity=w["activity"], entries=w["entries"], material=material_lines(w["use"]),
                  basis=f"Everything recorded for this one day on its own date. {OWNER} Monthly salary / interest stay on their own dates — never spread "
                  "into days. Physical progress is kept month-wise in the work programme (see Planned vs Achieved).")


async def weekly_summary(user, end=None):
    end = end or today()
    start = (date.fromisoformat(end) - timedelta(days=6)).isoformat()
    w, p = await asyncio.gather(window(user, start, end), progress(user, None, end))
    days = []
    for i in range(7):
        d = (date.fromisoformat(start) + timedelta(days=i)).isoformat()
        rows = [r for r in w["pop"]["rows"] if r["date"] == d]
        s = operands(rows)
        days.append({"date": d, "income": s["total_income"], "kharcha": s["total_cost"], "profit_effect": s["net_profit"],
                     "paid_out": money(sum(x.get("amount") or 0 for x in w["pays"] if x["payment_date"] == d)),
                     "material_used_value": money(sum(u["value"] for u in w["use"] if u["date"] == d))})
    return report("Weekly Summary", start, end, {"week_end": end, **w["flows"]}, by_day=days, activity=w["activity"], progress=p["sites"],
                  material=material_lines(w["use"]), basis=f"Seven days {start} → {end}: flows are added day by day. Progress is the work programme "
                  f"position at week end (cumulative), not a weekly sum. {OWNER}")


def month_range(key):
    from wp_sources import month_bounds
    return month_bounds(key)


async def monthly_review(user, month=None):
    key = (month or today())[:7]
    start, end = month_range(key)
    y, m = int(key[:4]), int(key[5:7])
    prev = f"{y - (m == 1):04d}-{12 if m == 1 else m - 1:02d}"
    p_start, p_end = month_range(prev)
    (cur, before, p) = await asyncio.gather(window(user, start, end), window(user, p_start, p_end), progress(user, None, end))
    a, b = operands(cur["pop"]["rows"]), operands(before["pop"]["rows"])
    lines = [("Govt income (owner rule)", "recognised_revenue"), ("Other income / FD interest", "other_income"), ("Kharcha (excl. interest)", "non_interest_cost"),
             ("Loan interest (accrued)", "interest_cost"), ("Net profit", "net_profit")]
    review = [{"line": name, "this_month": a[k], "previous_month": b[k], "change": money(a[k] - b[k]), "kind": "result" if k == "net_profit" else ""} for name, k in lines]
    fam = defaultdict(lambda: [0.0, 0.0])
    for i, rows in enumerate((cur["pop"]["cost_rows"], before["pop"]["cost_rows"])):
        for r in rows:
            fam[FAMILY.get(r["family"], r["family"])][i] += r["amount"]
    families = [{"family": k, "this_month": money(v[0]), "previous_month": money(v[1]), "change": money(v[0] - v[1])} for k, v in sorted(fam.items(), key=lambda x: -x[1][0])]
    stages = [r for r in p["stages"] if r["month"] == key]
    summary = {"month": key, "income": a["total_income"], "kharcha": a["total_cost"], "net_profit": a["net_profit"], "previous_net_profit": b["net_profit"],
               "change": money(a["net_profit"] - b["net_profit"]), "net_margin_pct": a["net_margin_pct"], "paid_out": cur["flows"]["paid_out"],
               "stages_behind": sum(r["status"] == "behind" for r in stages), "missing_history_count": cur["flows"]["missing_history_count"]}
    return report("Monthly Review", start, end, summary, review=review, families=families, progress=stages, sites=p["sites"], activity=cur["activity"],
                  basis=f"Calendar month {key} beside {prev} (labelled previous month). Margin = month net profit ÷ month income (never an average of "
                  f"site %). Progress: this month's planned / achieved % and the cumulative position at month end. {OWNER}")
