"""Trade payables by original site, including dated releases/remittances."""
from collections import defaultdict

from supplier_reports import supplier_report
from supplier_settlement import money


async def site_due_report(user, site_ids=None, date_from=None, date_to=None):
    source = await supplier_report(user, date_from, date_to, site_ids)
    groups = defaultdict(lambda: {"suppliers_due": 0, "labour_due": 0, "subcontract_due": 0,
                                  "other_due": 0, "payable_now": 0, "held_retention": 0,
                                  "withholding_due": 0, "unapplied_advance": 0})
    types = {"supplier": "suppliers_due", "labour": "labour_due", "labour_contractor": "labour_due", "subcontractor": "subcontract_due"}
    names = {}
    for position in source["table"]:
        sid = position["site_id"]
        names[sid] = position["site"]
        row = groups[sid]
        row[types.get(position["type"], "other_due")] += position["supplier_liability"]
        for target, key in (("payable_now", "payable_now"), ("held_retention", "held_retention"),
                            ("withholding_due", "tax_due"), ("unapplied_advance", "unapplied_advance")):
            row[target] += position[key]
    table = []
    for sid, amounts in groups.items():
        values = {key: money(value) for key, value in amounts.items()}
        # Held retention is already inside supplier/labour/subcontract liability.
        total = money(sum(values[key] for key in ("suppliers_due", "labour_due", "subcontract_due", "other_due", "withholding_due")))
        table.append({"site_id": sid, "site": names[sid], **values, "total_due": total})
    return {"report_name": "Site Trade Dues", "period": source["period"], "coverage": source["coverage"],
            "note": "Cutoff trade liabilities include held retention once. Withholding payable and unapplied advances stay separate; salary and loans are not supplier settlements.",
            "table": sorted(table, key=lambda row: (-row["total_due"], row["site_id"] or "")),
            "tiles": {"total_due": money(sum(row["total_due"] for row in table))},
            "invoice_positions": source["invoice_positions"], "settlement_events": source["settlement_events"],
            "payment_sources": source["payment_sources"]}