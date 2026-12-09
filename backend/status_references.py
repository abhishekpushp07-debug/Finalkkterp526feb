"""Reference amounts only. Never add these balances to the approved Status formula."""
import asyncio
from transaction_queries import site_scope
from financial_report_common import complete, known_sum
from receipt_reports import receipt_report
from loan_reports import loan_report
from instrument_reports import instrument_report
from p2_reporting import sources, position
from supplier_settlement import money
from site_status import counted_sites

KEYS = ("p2_receivables", "bg_amount", "interest_accrued", "retention_outstanding", "jama_outstanding")


async def reference_sources(user, start, end, site_ids=None):
    if site_ids == []:
        return {k: [] for k in KEYS}
    selected = ",".join(site_ids) if isinstance(site_ids, list) else site_ids
    # Owner rule: a site's status never hides its money (flag off = active sites only, as before).
    query = counted_sites({"company_id": user["company_id"]})
    scope = site_scope(user, selected)
    if scope:
        query["id"] = scope["site_id"]
    sites = await complete("sites", query, projection={"_id": 0, "id": 1})
    ids = [s["id"] for s in sites]
    scoped = ",".join(ids) if ids else "__no_authorized_active_sites__"
    if not ids:
        return {k: [] for k in KEYS}
    from jama_book import jama_rows
    receipts, loans, guarantees, p2, jama = await asyncio.gather(
        receipt_report(user, start, end, scoped), loan_report(user, start, end, scoped),
        instrument_report(user, "bg_summary", start, end, scoped), sources(user, end=end), jama_rows(user["company_id"], ids, end))
    rows = {k: [] for k in KEYS}
    rows["jama_outstanding"] = jama   # Phase 2.1c: jama given, not yet back (already kharcha the day given)
    for d in p2[0]:
        sid = d.get("office_site_id") or d.get("site_id")
        if sid in ids:
            p = position(d, end)
            rows["p2_receivables"].append({"source_type": "p2_deal", "source_id": d["id"], "date": d["deal_date"],
                "reference": d.get("deal_no", ""), "site_id": sid, "amount": p["pending"], "status": p["status"]})
    for r in guarantees["sections"]["positions"]:
        rows["bg_amount"].append({"source_type": "bg", "source_id": r["source_id"], "site_id": r["site_id"],
            "reference": r["bg_no"], "amount": r["active_exposure"], "status": r.get("status_as_of")})
    for r in loans["sections"]["positions"]:
        rows["interest_accrued"].append({"source_type": "loan", "source_id": r["source_id"], "site_id": r["site_id"],
            "reference": r.get("loan_no", ""), "amount": r["period_interest_accrued"], "status": r["history_status"]})
    for r in receipts["sections"]["positions"]:
        value = None if r.get("earned_retention") is None else money(r["earned_retention"] + r["deferred_retention"])
        rows["retention_outstanding"].append({"source_type": r["source_type"], "source_id": r["source_id"], "site_id": r["site_id"],
            "reference": r["receipt_no"], "amount": value, "earned": r.get("earned_retention"), "deferred": r.get("deferred_retention"), "status": r["history_status"]})
    return rows


def reference_totals(rows):
    values = {}
    for key, items in rows.items():
        missing = sum(r["amount"] is None for r in items)
        values[key] = None if missing else known_sum(items, "amount")
        values[f"{key}_coverage"] = {"verified_amount": known_sum(items, "amount"), "missing_history_count": missing}
    values["total_interest_accrued"] = values["interest_accrued"]
    return values


async def reference_drilldown(user, field, start, end, site_ids=None):
    if field == "jama_outstanding":
        return await jama_drilldown(user, start, end, site_ids)
    rows = (await reference_sources(user, start, end, site_ids))[field]
    total = known_sum(rows, "amount")
    return {"rows": rows, "count": len(rows), "total": total,
        "meta": {"field": field, "label": field.replace("_", " ").title(), "period": {"from": start, "to": end}, "total": total,
            "columns": ["reference", "amount", "status", "source_type"],
            "formula": "Dated original-source positions; interest is earned within the selected period. Reference only, not added to Current Status.",
            "missing_history_count": sum(r["amount"] is None for r in rows)}}

async def jama_drilldown(user, start, end, site_ids=None):
    """Har jama ki line; Retention (govt ke paas ruka) aur FD ka mool alag lines mein, aaj ki ginti se, jod mein nahi."""
    every = await reference_sources(user, start, end, site_ids)
    rows, total = every["jama_outstanding"], known_sum(every["jama_outstanding"], "amount")
    rows = sorted(rows, key=lambda r: (r.get("due_state") != "overdue", -(r.get("overdue_days") or 0)))   # pocket 4: overdue first, oldest on top
    fd = await instrument_report(user, "fd_summary", start, end, ",".join(site_ids) if isinstance(site_ids, list) else site_ids)
    side = [{"label": "Retention (govt ke paas ruka)", "amount": known_sum(every["retention_outstanding"], "amount"), "field": "retention_outstanding"},
            {"label": "FD mein pada mool", "amount": fd["sections"]["summary"].get("verified_funded_principal_remaining")}]
    return {"rows": rows, "count": len(rows), "total": total,
        "meta": {"field": "jama_outstanding", "label": "Jama (wapas lena hai)", "period": {"from": start, "to": end}, "total": total,
            "info_only": True, "total_column": "amount", "side_lines": side,
            "columns": ["reference", "party", "party_type", "kind", "date", "given", "returned", "amount", "expected_return_date", "due_text"],
            "formula": "Har jama jo diya (usi din kharcha) − jitna wapas aaya = baaki, aaj tak. Sirf jaankari: Total Expense mein alag se nahi judta.",
            "missing_history_count": 0}}
