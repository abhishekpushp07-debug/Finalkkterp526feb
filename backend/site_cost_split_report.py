"""Q07 Site Cost Split / J27 Cost Analysis: the recognised site cost (same population as Q06 and E02) split by kind."""
from collections import defaultdict

from expense_report_sources import expense_sources
from financial_report_common import complete, report
from supplier_settlement import money

BILL_KIND = {"supplier_bill": "material", "labour_bill": "labour", "subcontractor_bill": "subcontract"}
FAMILY_KIND = {"salary": "salary", "interest": "interest"}
COLUMNS = ("material", "labour", "subcontract", "other_bills", "salary", "interest", "other")
OTHER_LABELS = {"payments": "Non-supplier payments", "daily_kharch": "Daily kharch", "wallet": "Wallet kharch (category)", "pc": "PC",
                "commission": "P2 commission", "bg_charges": "BG charges", "government": "Govt receipt deductions", "fd_loss": "FD principal loss",
                "advance": "Staff advances (not yet adjusted)"}


async def cost_split(user, site_ids=None, date_from=None, date_to=None, project_id=None):
    src = await expense_sources(user, date_from, date_to, site_ids)
    rows = src["rows"]
    if project_id:
        sites = {s["id"] for s in await complete("sites", {"company_id": user["company_id"], "project_id": project_id})}
        rows = [r for r in rows if r.get("site_id") in sites]
    bill_ids = [r["source_id"] for r in rows if r["family"] == "supplier_bills"]
    types = {b["id"]: b.get("bill_type") for b in await complete("bills", {"company_id": user["company_id"], "id": {"$in": bill_ids}},
                                                                 projection={"_id": 0, "id": 1, "bill_type": 1})}
    sites = defaultdict(lambda: dict.fromkeys((*COLUMNS, "total"), 0.0))
    names, families = {}, defaultdict(float)
    for r in rows:
        kind = BILL_KIND.get(types.get(r["source_id"]), "other_bills") if r["family"] == "supplier_bills" else FAMILY_KIND.get(r["family"], "other")
        r["cost_kind"] = kind
        target = sites[r.get("site_id")]
        target[kind] += r["amount"]
        target["total"] += r["amount"]
        names[r.get("site_id")] = r.get("site", "Unallocated")
        if kind == "other":
            families[OTHER_LABELS.get(r["family"], r["family"])] += r["amount"]
    table = sorted(({"site": names[sid], "site_id": sid, **{k: money(v) for k, v in values.items()}} for sid, values in sites.items()),
                   key=lambda r: (-r["total"], r["site"]))
    summary = {k: money(sum(r[k] for r in table)) for k in (*COLUMNS, "total")}
    return src, table, summary, {k: money(v) for k, v in sorted(families.items())}


async def site_cost_split_report(user, site_ids=None, date_from=None, date_to=None):
    src, table, summary, other = await cost_split(user, site_ids, date_from, date_to)
    result = report("Site Cost Split", date_from, src["end"], {**summary, "site_count": len(table), "missing_history_count": len(src["missing"])},
        basis="Recognised cost per site in the period, the same source population as Site Money Snapshot and Site-wise Comparison: "
              "bills by type (material, labour, subcontract, other bills), salary earned at the slip's site split, loan interest "
              "accrued, and other cost (non-supplier payments, daily kharch, wallet category kharch, PC, P2 commission, BG charges, govt receipt "
              "deductions, FD principal loss). Supplier payments / advances settle bills and are not a cost. Columns add to total.",
        sites=table, other_cost_breakdown=[{"kind": k, "amount": v} for k, v in other.items()],
        cost_sources=sorted(src["rows"], key=lambda r: (r.get("date") or "", r["source_id"] or "")), missing_history=src["missing"])
    result["tiles"] = {k: summary[k] for k in ("material", "labour", "subcontract", "other_bills", "salary", "interest", "other", "total")}
    result["table"] = table
    return result
