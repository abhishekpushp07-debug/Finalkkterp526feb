"""Staff salary/advance positions; earnings are not replaced by payout cash."""
from collections import defaultdict

from financial_report_common import complete, inside
from staff_report_positions import staff_positions
from supplier_report_sources import period_bounds
from supplier_settlement import money


async def staff_salary_advance_report(user, site_ids=None, party_ids=None, date_from=None, date_to=None):
    end, _previous = period_bounds(date_from, date_to)
    start = date_from
    positions = await staff_positions(user, end, site_ids)
    selected = set(filter(None, (part.strip() for part in (party_ids or "").split(","))))
    rows = defaultdict(lambda: {"salary_earned": 0, "salary_entitlement": 0, "salary_recovered": 0,
                              "salary_paid": 0, "salary_due": 0, "salary_overpayment": 0,
                              "advance_given": 0, "advance_pending": 0, "source_ids": []})
    names = {}
    for source in positions["salary"]:
        party = source.get("staff_party_id") or source.get("staff_id")
        if selected and party not in selected:
            continue
        row = rows[(party, source["site_id"])]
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
    parties = await complete("parties", {"company_id": user["company_id"], "id": {"$in": list({key[0] for key in rows})}})
    sites = await complete("sites", {"company_id": user["company_id"], "id": {"$in": list({key[1] for key in rows})}})
    names.update({row["id"]: row.get("name", "") for row in parties})
    site_names = {row["id"]: row.get("name", "") for row in sites}
    table = []
    for (party, site), row in rows.items():
        for key in row:
            if key != "source_ids" and row[key] is not None:
                row[key] = money(row[key])
        table.append({"staff_party_id": party, "site_id": site, "staff": names.get(party, ""), "site": site_names.get(site, ""),
                      **row, "combined_net": money(row["salary_due"] - row["salary_overpayment"] - row["advance_pending"]) if row["advance_pending"] is not None else None})
    known = lambda key: money(sum(row[key] for row in table if row[key] is not None))
    return {"report_name": "Staff Salary & Advance", "basis": "Period earnings; salary payable and advance positions at cutoff. Salary paid is cash, not earned cost.",
            "period": {"from": start, "to": end}, "table": table, "missing_history": positions["missing_history"],
            "tiles": {"staff_count": len({key[0] for key in rows}), "total_salary": known("salary_paid"),
                      "total_salary_earned": known("salary_earned"), "total_salary_entitlement": known("salary_entitlement"),
                      "total_salary_due": known("salary_due"), "total_advance_given": known("advance_given"),
                      "total_advance_pending": known("advance_pending"), "combined_net": known("combined_net")}}