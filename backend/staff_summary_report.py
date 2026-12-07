"""Staff salary/advance positions; earnings are not replaced by payout cash."""
from collections import defaultdict

from financial_report_common import complete, inside
from staff_report_positions import staff_positions
from supplier_report_sources import period_bounds
from supplier_settlement import money


PERIOD_KEYS = ("opening_salary_net", "period_entitlement", "period_recovered", "period_paid",
               "opening_advance", "period_advance_given", "period_advance_settled")


def cutoff_totals(positions, selected):
    """Cumulative salary/advance amounts per (staff, site) at one cutoff."""
    out = defaultdict(lambda: defaultdict(float))
    for s in positions["salary"]:
        party = s.get("staff_party_id") or s.get("staff_id")
        if not selected or party in selected:
            t = out[(party, s["site_id"])]
            t["entitlement"] += s["salary_entitlement"]
            t["recovered"] += s["salary_recovered"]
            t["paid"] += s["salary_cash_paid"]
    for a in positions["advances"]:
        if (not selected or a["staff_party_id"] in selected) and a["advance_outstanding"] is not None:
            t = out[(a["staff_party_id"], a["site_id"])]
            t["issued"] += a["issued"]
            t["advance"] += a["advance_outstanding"]
    return out


async def staff_salary_advance_report(user, site_ids=None, party_ids=None, date_from=None, date_to=None):
    end, previous = period_bounds(date_from, date_to)
    start = date_from
    positions = await staff_positions(user, end, site_ids)
    selected = set(filter(None, (part.strip() for part in (party_ids or "").split(","))))
    opening = cutoff_totals(await staff_positions(user, previous, site_ids), selected) if previous else {}
    closing = cutoff_totals(positions, selected)
    rows = defaultdict(lambda: {"salary_earned": 0, "salary_entitlement": 0, "salary_recovered": 0,
                              "salary_paid": 0, "salary_due": 0, "salary_overpayment": 0,
                              "advance_given": 0, "advance_pending": 0, "source_ids": []})
    names = {}
    sources = []
    for key in opening:
        rows[key]
    for source in positions["salary"]:
        party = source.get("staff_party_id") or source.get("staff_id")
        if selected and party not in selected:
            continue
        row = rows[(party, source["site_id"])]
        sources.append({"staff_party_id": party, "site_id": source["site_id"], "source_type": source["source_type"], "source_id": source["source_id"], "date": source["date"]})
        names[party] = source.get("staff", "")
        row["salary_earned"] += source["salary_earned"] if inside(source["date"], start, end) else 0
        for target, field in (("salary_entitlement", "salary_entitlement"), ("salary_recovered", "salary_recovered"),
                              ("salary_paid", "salary_cash_paid"), ("salary_due", "salary_payable"),
                              ("salary_overpayment", "salary_overpayment")):
            row[target] += source[field]
        row["source_ids"].append(source["source_id"])
    for source in positions["advances"]:
        party = source["staff_party_id"]
        if selected and party not in selected:
            continue
        row = rows[(party, source["site_id"])]
        row["advance_given"] += source["issued"]
        if source["advance_outstanding"] is None:
            row["advance_pending"] = None
        elif row["advance_pending"] is not None:
            row["advance_pending"] += source["advance_outstanding"]
        row["source_ids"].append(source["source_id"])
        sources.append({"staff_party_id": party, "site_id": source["site_id"], "source_type": source["source_type"], "source_id": source["source_id"], "date": source["date"]})
    parties = await complete("parties", {"company_id": user["company_id"], "id": {"$in": list({key[0] for key in rows})}})
    sites = await complete("sites", {"company_id": user["company_id"], "id": {"$in": list({key[1] for key in rows})}})
    names.update({row["id"]: row.get("name", "") for row in parties})
    site_names = {row["id"]: row.get("name", "") for row in sites}
    table = []
    for (party, site), row in rows.items():
        o, c = opening.get((party, site), {}), closing.get((party, site), {})
        diff = lambda k: c.get(k, 0) - o.get(k, 0)
        row.update(opening_salary_net=o.get("entitlement", 0) - o.get("recovered", 0) - o.get("paid", 0),
                   period_entitlement=diff("entitlement"), period_recovered=diff("recovered"), period_paid=diff("paid"),
                   opening_advance=o.get("advance", 0), period_advance_given=diff("issued"),
                   period_advance_settled=diff("issued") - diff("advance"))
        for key in row:
            if key != "source_ids" and row[key] is not None:
                row[key] = money(row[key])
        table.append({"staff_party_id": party, "site_id": site, "staff": names.get(party, ""), "site": site_names.get(site, ""),
                      **row, "combined_net": money(row["salary_due"] - row["salary_overpayment"] - row["advance_pending"]) if row["advance_pending"] is not None else None})
    table.sort(key=lambda r: (r["staff"], r["site"]))
    known = lambda key: money(sum(row[key] for row in table if row[key] is not None))
    return {"report_name": "Staff Salary & Advance",
            "basis": "Per staff and site: opening salary due + entitlement in period − recovered from salary − paid in period = closing "
                     "salary due (overpayment shown separately); opening advance + given − settled = advance outstanding. " + earned_words() +
                     " Salary paid / advance given (compatibility) are totals up to the end date.",
            "period": {"from": start, "to": end}, "table": table, "missing_history": positions["missing_history"],
            "sources": sorted(sources, key=lambda r: (r["staff_party_id"] or "", r["site_id"] or "", r["date"], r["source_id"])),
            "tiles": {"staff_count": len({key[0] for key in rows}), "total_salary": known("salary_paid"),
                      "total_salary_earned": known("salary_earned"), "total_salary_entitlement": known("salary_entitlement"),
                      "total_salary_due": known("salary_due"), "total_advance_given": known("advance_given"),
                      "total_advance_pending": known("advance_pending"), "combined_net": known("combined_net"),
                      "total_salary_overpayment": known("salary_overpayment"),
                      **{f"total_{k}": known(k) for k in PERIOD_KEYS}}}

def earned_words():
    from profit_rules import staff_paid_rule
    return ("Earned is the staff's baaki only; salary kharcha = salary paid + Salary TDS jama (Kharcha Pocket 4)." if staff_paid_rule()
            else "Earned is the period salary cost, not cash.")
