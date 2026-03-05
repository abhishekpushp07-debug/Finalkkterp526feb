"""
Simple Reports: 5 sections x 5 reports = 25 total.
Phase 5: Dynamic multi-select filtering. Phase 6: Simple UI reports.
All labels in simple English. Unchecked items flagged.
"""
from fastapi import APIRouter, Depends, Query
from typing import Optional, List
from datetime import datetime, timezone, timedelta
from collections import defaultdict
import asyncio

import logging
from deps import db, get_current_user, get_payable_party_types, get_labour_party_types
from profit_engine import calculate_profit, calculate_profit_by_site
from cache import report_cache, cache_key
from feature_flags import flag_enabled, flag_state

_canon_logger = logging.getLogger("canonical.shadow")

router = APIRouter(prefix="/api/simple-reports", tags=["Simple Reports"])


# ── Reusable filter parser ──────────────────────────────────
def parse_multi(val: Optional[str]) -> list:
    """Parse comma-separated IDs into list. Empty/None = ALL."""
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


def apply_multi(query: dict, field: str, values: list):
    if values:
        query[field] = {"$in": values}


def apply_date_range(query: dict, field: str, date_from: Optional[str], date_to: Optional[str]):
    if date_from:
        query[field] = {"$gte": date_from}
    if date_to:
        query.setdefault(field, {})["$lte"] = date_to


def apply_checked(query: dict, checked: Optional[str]):
    if checked and checked.lower() not in ("all", ""):
        query["checked_status"] = checked.lower()


async def party_name_map(company_id):
    parties = await db.parties.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1, "party_type": 1}).to_list(5000)
    return {p["id"]: p for p in parties}


async def site_name_map(company_id):
    sites = await db.sites.find({"company_id": company_id}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    return {s["id"]: s["name"] for s in sites}


# ══════════════════════════════════════════════════════════════
# SECTION A: SUPPLIERS (5 reports)
# ══════════════════════════════════════════════════════════════

@router.get("/suppliers/due-summary")
async def a1_supplier_due_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, supplier_ids: Optional[str] = None,
    item_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """A1: Supplier Due Summary - Who owes how much"""
    from report_shadow import shadow_run_nonblocking, get_rpt_mode
    from report_pipelines import pipeline_supplier_due_summary

    cid = user["company_id"]
    sites = parse_multi(site_ids)
    suppliers = parse_multi(supplier_ids)
    mode = get_rpt_mode("RPT_SUPPLIER_DUE_SUMMARY_MODE")

    # If mode=on, use new pipeline directly
    if mode == "on":
        return await pipeline_supplier_due_summary(cid, sites, suppliers, date_from, date_to)

    pm = await party_name_map(cid)
    sm = await site_name_map(cid)

    # FIX D008: Dynamic party types instead of hardcoded
    payable_types = await get_payable_party_types(cid)
    party_q = {"company_id": cid, "party_type": {"$in": payable_types}, "status": "active"}
    if suppliers:
        party_q["id"] = {"$in": suppliers}
    all_parties = await db.parties.find(party_q, {"_id": 0}).to_list(5000)

    results = []
    total_due = 0
    total_bills_amt = 0
    total_paid_amt = 0
    unchecked_amt = 0

    # Bulk prefetch ALL bills and payments for these parties (eliminates N+1)
    party_id_list = [p["id"] for p in all_parties]
    bulk_bill_q = {"company_id": cid, "party_id": {"$in": party_id_list}}
    bulk_pay_q = {"company_id": cid, "party_id": {"$in": party_id_list}}
    if sites: bulk_bill_q["site_id"] = {"$in": sites}; bulk_pay_q["site_id"] = {"$in": sites}
    apply_date_range(bulk_bill_q, "bill_date", date_from, date_to)
    apply_date_range(bulk_pay_q, "payment_date", date_from, date_to)
    if checked and checked.lower() not in ("all", ""):
        bulk_bill_q["checked_status"] = checked.lower()
    # CANONICAL FIX: exclude site_transfer_bill (internal, not external payable)
    # Flag: A1_SUPPLIER_DUE_EXCLUDE_TRANSFERS_V2
    from feature_flags import flag_enabled
    if flag_enabled("A1_SUPPLIER_DUE_EXCLUDE_TRANSFERS_V2"):
        bulk_bill_q["bill_type"] = {"$ne": "site_transfer_bill"}

    all_bills = await db.bills.find(bulk_bill_q, {"_id": 0, "party_id": 1, "total_amount": 1, "grand_total": 1, "bill_date": 1, "checked_status": 1}).to_list(50000)
    all_payments = await db.payments.find(bulk_pay_q, {"_id": 0, "party_id": 1, "amount": 1, "payment_date": 1}).to_list(50000)

    # Group by party_id
    from collections import defaultdict as _dd
    bills_by_party = _dd(list)
    for b in all_bills:
        bills_by_party[b.get("party_id")].append(b)
    pays_by_party = _dd(list)
    for p in all_payments:
        pays_by_party[p.get("party_id")].append(p)

    for p in all_parties:
        bills = bills_by_party.get(p["id"], [])
        payments = pays_by_party.get(p["id"], [])

        billed = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
        paid = sum(x.get("amount", 0) for x in payments)
        opening = p.get("opening_balance", 0) * (1 if p.get("opening_balance_type") != "cr" else -1)
        due = opening + billed - paid
        unchecked = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("checked_status") != "checked")

        oldest_days = 0
        if bills:
            oldest_date = min(b.get("bill_date", "") for b in bills)
            if oldest_date:
                try:
                    oldest_days = (datetime.now(timezone.utc) - datetime.fromisoformat(oldest_date.replace("Z", "+00:00"))).days
                except Exception:
                    pass
        last_payment = max((x.get("payment_date", "") for x in payments), default="") if payments else ""

        if billed > 0 or paid > 0 or abs(due) > 0:
            results.append({"supplier": p["name"], "type": p.get("party_type", ""), "bills": billed, "paid": paid, "due": due, "oldest_due_days": oldest_days, "last_payment": last_payment, "unchecked": unchecked})
            total_due += due
            total_bills_amt += billed
            total_paid_amt += paid
            unchecked_amt += unchecked

    results.sort(key=lambda x: abs(x["due"]), reverse=True)
    result = {
        "tiles": {"total_due": total_due, "total_bills": total_bills_amt, "total_paid": total_paid_amt, "unchecked_amount": unchecked_amt},
        "table": results
    }

    # Shadow mode: run new pipeline in background, compare, log diffs
    if mode == "shadow":
        shadow_run_nonblocking("RPT-A1", result,
            pipeline_supplier_due_summary(cid, sites, suppliers, date_from, date_to))

    return result


@router.get("/suppliers/transactions")
async def a2_supplier_transactions(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, supplier_ids: Optional[str] = None,
    checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """A2: Supplier Transactions (Simple)"""
    cid = user["company_id"]
    sites = parse_multi(site_ids)
    suppliers = parse_multi(supplier_ids)
    pm = await party_name_map(cid)
    sm = await site_name_map(cid)

    bq = {"company_id": cid}
    pq = {"company_id": cid}
    if suppliers: bq["party_id"] = {"$in": suppliers}; pq["party_id"] = {"$in": suppliers}
    if sites: bq["site_id"] = {"$in": sites}; pq["site_id"] = {"$in": sites}
    apply_date_range(bq, "bill_date", date_from, date_to)
    apply_date_range(pq, "payment_date", date_from, date_to)
    apply_checked(bq, checked)

    bills = await db.bills.find(bq, {"_id": 0}).to_list(10000)
    payments = await db.payments.find(pq, {"_id": 0}).to_list(10000)

    rows = []
    running_due = defaultdict(float)
    for b in bills:
        pid = b.get("party_id", "")
        amt = b.get("grand_total", b.get("total_amount", 0))
        running_due[pid] += amt
        rows.append({"date": b.get("bill_date"), "site": sm.get(b.get("site_id"), ""), "supplier": pm.get(pid, {}).get("name", ""), "bill": amt, "payment": 0, "due_after": running_due[pid], "checked": b.get("checked_status", "unchecked")})
    for p in payments:
        pid = p.get("party_id", "")
        running_due[pid] -= p.get("amount", 0)
        rows.append({"date": p.get("payment_date"), "site": sm.get(p.get("site_id"), ""), "supplier": pm.get(pid, {}).get("name", ""), "bill": 0, "payment": p.get("amount", 0), "due_after": running_due[pid], "checked": p.get("checked_status", "checked")})

    rows.sort(key=lambda x: x["date"] or "", reverse=True)
    return {"table": rows[:500]}


@router.get("/suppliers/item-spend")
async def a3_supplier_item_spend(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, supplier_ids: Optional[str] = None,
    item_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """A3: Supplier Item Spend"""
    cid = user["company_id"]
    sites = parse_multi(site_ids)
    suppliers = parse_multi(supplier_ids)
    items = parse_multi(item_ids)
    pm = await party_name_map(cid)

    bq = {"company_id": cid}
    if suppliers: bq["party_id"] = {"$in": suppliers}
    if sites: bq["site_id"] = {"$in": sites}
    apply_date_range(bq, "bill_date", date_from, date_to)

    bills = await db.bills.find(bq, {"_id": 0}).to_list(10000)
    challans = await db.challans.find({**{k: v for k, v in bq.items() if k != "bill_date"}, **({} if not date_from and not date_to else {"challan_date": bq.get("bill_date", {})})}, {"_id": 0}).to_list(10000)

    spend = defaultdict(lambda: {"qty": 0, "amount": 0, "rates": [], "sites": set()})
    for doc in bills + challans:
        pid = doc.get("party_id", "")
        sid = doc.get("site_id", "")
        for li in doc.get("line_items", []):
            iid = li.get("item_id") or li.get("item_name", "")
            if items and iid not in items and li.get("item_name", "") not in items:
                continue
            key = f"{pid}||{li.get('item_name', iid)}"
            spend[key]["supplier"] = pm.get(pid, {}).get("name", "")
            spend[key]["item"] = li.get("item_name", "")
            spend[key]["qty"] += li.get("quantity", 0)
            spend[key]["amount"] += li.get("amount", 0)
            if li.get("rate", 0) > 0:
                spend[key]["rates"].append(li["rate"])
            spend[key]["sites"].add(sid)

    rows = [{"supplier": v["supplier"], "item": v["item"], "qty": v["qty"], "amount": v["amount"], "avg_rate": round(sum(v["rates"]) / len(v["rates"]), 2) if v["rates"] else 0, "sites_count": len(v["sites"])} for v in spend.values()]
    rows.sort(key=lambda x: x["amount"], reverse=True)
    return {"table": rows[:200]}


@router.get("/suppliers/rate-compare")
async def a4_supplier_rate_compare(
    item_ids: Optional[str] = None, supplier_ids: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """A4: Supplier Rate Compare"""
    cid = user["company_id"]
    items = parse_multi(item_ids)
    suppliers = parse_multi(supplier_ids)
    sites = parse_multi(site_ids)
    pm = await party_name_map(cid)
    sm = await site_name_map(cid)

    cq = {"company_id": cid}
    if suppliers: cq["party_id"] = {"$in": suppliers}
    if sites: cq["site_id"] = {"$in": sites}
    challans = await db.challans.find(cq, {"_id": 0}).to_list(10000)

    rows = []
    for c in challans:
        for li in c.get("line_items", []):
            if items and li.get("item_id") not in items and li.get("item_name") not in items:
                continue
            if li.get("rate", 0) > 0:
                rows.append({"item": li.get("item_name", ""), "supplier": pm.get(c.get("party_id"), {}).get("name", ""), "rate": li["rate"], "unit": li.get("unit", ""), "site": sm.get(c.get("site_id"), ""), "date": c.get("challan_date", "")})

    rows.sort(key=lambda x: (x["item"], x["rate"]))
    return {"table": rows[:300]}


@router.get("/suppliers/unchecked")
async def a5_supplier_unchecked(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, supplier_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """A5: Supplier Unchecked List"""
    cid = user["company_id"]
    sites = parse_multi(site_ids)
    suppliers = parse_multi(supplier_ids)
    pm = await party_name_map(cid)
    sm = await site_name_map(cid)

    rows = []
    from feature_flags import flag_enabled
    for coll_name, date_field, type_label in [("challans", "challan_date", "Challan"), ("bills", "bill_date", "Bill"), ("payments", "payment_date", "Payment")]:
        q = {"company_id": cid, "checked_status": {"$ne": "checked"}}
        if suppliers: q["party_id"] = {"$in": suppliers}
        if sites: q["site_id"] = {"$in": sites}
        apply_date_range(q, date_field, date_from, date_to)
        # CANONICAL FIX: exclude site_transfer_bill from unchecked list
        # Reason: site transfers create no external dues — destination auto-records income
        # Flag: A5_UNCHECKED_EXCLUDE_TRANSFERS_V2
        if coll_name == "bills" and flag_enabled("A5_UNCHECKED_EXCLUDE_TRANSFERS_V2"):
            q["bill_type"] = {"$ne": "site_transfer_bill"}
        docs = await db[coll_name].find(q, {"_id": 0}).to_list(5000)
        for d in docs:
            rows.append({"date": d.get(date_field, ""), "site": sm.get(d.get("site_id"), ""), "supplier": pm.get(d.get("party_id"), {}).get("name", ""), "type": type_label, "amount": d.get("grand_total", d.get("total_amount", d.get("amount", 0))), "status": d.get("checked_status", "unchecked")})

    rows.sort(key=lambda x: x["date"] or "", reverse=True)
    return {"table": rows[:500]}


# ══════════════════════════════════════════════════════════════
# SECTION B: SITES / PROJECTS (5 reports)
# ══════════════════════════════════════════════════════════════

@router.get("/sites/money-snapshot")
async def b1_site_money_snapshot(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """B1: Site Money Snapshot"""
    from report_shadow import shadow_run_nonblocking, get_rpt_mode
    from report_pipelines import pipeline_site_money_snapshot

    cid = user["company_id"]
    sites_filter = parse_multi(site_ids)
    mode = get_rpt_mode("RPT_SITE_MONEY_SNAPSHOT_MODE")

    # If mode=on, use new pipeline directly
    if mode == "on":
        return await pipeline_site_money_snapshot(cid, sites_filter, date_from, date_to)

    sm = await site_name_map(cid)
    all_sites = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)

    total_received = 0; total_paid = 0; total_due = 0
    rows = []
    for site in all_sites:
        if sites_filter and site["id"] not in sites_filter:
            continue
        rq = {"company_id": cid, "site_id": site["id"]}
        bq = {"company_id": cid, "site_id": site["id"]}
        pq = {"company_id": cid, "site_id": site["id"]}
        apply_date_range(rq, "receipt_date", date_from, date_to)
        apply_date_range(bq, "bill_date", date_from, date_to)
        apply_date_range(pq, "payment_date", date_from, date_to)

        receipts = await db.govt_receipts.find(rq, {"_id": 0, "net_amount": 1}).to_list(10000)
        # CANONICAL FIX: exclude site_transfer_bill (internal, not external P&L)
        # Flag: B1_SITE_SNAPSHOT_EXCLUDE_TRANSFERS_V2
        from feature_flags import flag_enabled
        if flag_enabled("B1_SITE_SNAPSHOT_EXCLUDE_TRANSFERS_V2"):
            bq["bill_type"] = {"$ne": "site_transfer_bill"}
        bills = await db.bills.find(bq, {"_id": 0, "total_amount": 1, "grand_total": 1, "checked_status": 1}).to_list(10000)
        payments = await db.payments.find(pq, {"_id": 0, "amount": 1}).to_list(10000)

        received = sum(r.get("net_amount", 0) for r in receipts)
        billed = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
        paid = sum(p.get("amount", 0) for p in payments)
        due = billed - paid
        unchecked = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("checked_status") != "checked")

        if received > 0 or billed > 0 or paid > 0:
            rows.append({"site": site["name"], "received": received, "paid": paid, "due": due, "net": received - paid, "unchecked": unchecked})
            total_received += received; total_paid += paid; total_due += due

    result = {
        "tiles": {"received": total_received, "paid": total_paid, "due": total_due, "net": total_received - total_paid},
        "table": sorted(rows, key=lambda x: x["net"], reverse=True)
    }

    # Shadow mode
    if mode == "shadow":
        shadow_run_nonblocking("RPT-B1", result,
            pipeline_site_money_snapshot(cid, sites_filter, date_from, date_to))

    return result


@router.get("/sites/cost-split")
async def b2_site_cost_split(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """B2: Site Cost Split - Material/Labour/Subcontract/Other"""
    from report_shadow import shadow_run_nonblocking, get_rpt_mode
    from report_pipelines import pipeline_site_cost_split

    cid = user["company_id"]
    sites_filter = parse_multi(site_ids)
    mode = get_rpt_mode("RPT_SITE_COST_SPLIT_MODE")

    # If mode=on, use new pipeline directly
    if mode == "on":
        return await pipeline_site_cost_split(cid, sites_filter, date_from, date_to)

    all_sites = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)
    t_mat = 0; t_lab = 0; t_sub = 0; t_other = 0
    rows = []
    for site in all_sites:
        if sites_filter and site["id"] not in sites_filter: continue
        bq = {"company_id": cid, "site_id": site["id"]}
        apply_date_range(bq, "bill_date", date_from, date_to)
        bills = await db.bills.find(bq, {"_id": 0, "bill_type": 1, "grand_total": 1, "total_amount": 1, "transport_charge": 1, "labour_charge": 1, "other_charge": 1}).to_list(10000)
        eq = {"company_id": cid, "site_id": site["id"], "expense_type": {"$ne": "salary"}}  # CANONICAL: exclude salary (salary_payments is canonical source)
        apply_date_range(eq, "expense_date", date_from, date_to)
        expenses = await db.expenses.find(eq, {"_id": 0, "amount": 1, "category": 1}).to_list(10000)

        mat = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("bill_type") == "supplier_bill")
        lab = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("bill_type") == "labour_bill")
        sub = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("bill_type") == "subcontractor_bill")
        # Exclude site_transfer_bill from other — internal transfers are not site costs
        other_bills = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("bill_type") not in ("supplier_bill", "labour_bill", "subcontractor_bill", "site_transfer_bill"))
        exp_total = sum(e.get("amount", 0) for e in expenses)
        other = other_bills + exp_total

        if mat or lab or sub or other:
            rows.append({"site": site["name"], "material": mat, "labour": lab, "subcontract": sub, "other": other, "total": mat + lab + sub + other})
            t_mat += mat; t_lab += lab; t_sub += sub; t_other += other

    result = {
        "tiles": {"material": t_mat, "labour": t_lab, "subcontract": t_sub, "other": t_other},
        "table": sorted(rows, key=lambda x: x["total"], reverse=True)
    }

    # Shadow mode
    if mode == "shadow":
        shadow_run_nonblocking("RPT-B2", result,
            pipeline_site_cost_split(cid, sites_filter, date_from, date_to))

    return result


@router.get("/sites/material-summary")
async def b3_site_material_summary(
    site_ids: Optional[str] = None, item_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """B3: Site Material Summary"""
    cid = user["company_id"]
    sites_filter = parse_multi(site_ids)
    items_filter = parse_multi(item_ids)
    sm = await site_name_map(cid)

    sq = {"company_id": cid}
    if sites_filter: sq["site_id"] = {"$in": sites_filter}
    if items_filter: sq["item_id"] = {"$in": items_filter}
    stocks = await db.inventory_stock.find(sq, {"_id": 0}).to_list(10000)

    total_in = 0; total_out = 0
    rows = []
    for s in stocks:
        rows.append({"site": sm.get(s.get("site_id"), ""), "item": s.get("item_name", ""), "in_stock": s.get("quantity", 0), "avg_rate": s.get("avg_rate", 0), "value": s.get("value", 0)})

    return {
        "tiles": {"total_items": len(rows), "total_value": sum(r["value"] for r in rows), "low_stock": len([r for r in rows if r["in_stock"] <= 0])},
        "table": sorted(rows, key=lambda x: x["value"], reverse=True)
    }


@router.get("/sites/due-snapshot")
async def b4_site_due_snapshot(
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """B4: Site Due Snapshot"""
    cid = user["company_id"]
    sites_filter = parse_multi(site_ids)
    all_sites = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)

    rows = []
    from feature_flags import flag_enabled
    for site in all_sites:
        if sites_filter and site["id"] not in sites_filter: continue
        # CANONICAL FIX: exclude site_transfer_bill from due snapshot
        # Reason: destination site auto-records income from transfer — no external dues created
        # Flag: B4_SITE_DUE_EXCLUDE_TRANSFERS_V2
        bill_q = {"company_id": cid, "site_id": site["id"]}
        if flag_enabled("B4_SITE_DUE_EXCLUDE_TRANSFERS_V2"):
            bill_q["bill_type"] = {"$ne": "site_transfer_bill"}
        bills = await db.bills.find(bill_q, {"_id": 0, "total_amount": 1, "grand_total": 1, "bill_type": 1}).to_list(10000)
        payments = await db.payments.find({"company_id": cid, "site_id": site["id"]}, {"_id": 0, "amount": 1, "payment_type": 1}).to_list(10000)

        billed_by_type = defaultdict(float)
        for b in bills:
            billed_by_type[b.get("bill_type", "other")] += b.get("grand_total", b.get("total_amount", 0))
        paid_by_type = defaultdict(float)
        for p in payments:
            paid_by_type[p.get("payment_type", "other")] += p.get("amount", 0)

        sup_due = billed_by_type.get("supplier_bill", 0) - paid_by_type.get("supplier_payment", 0)
        lab_due = billed_by_type.get("labour_bill", 0) - paid_by_type.get("labour_payment", 0)
        sub_due = billed_by_type.get("subcontractor_bill", 0) - paid_by_type.get("subcontractor_payment", 0)

        if sup_due or lab_due or sub_due:
            rows.append({"site": site["name"], "suppliers_due": sup_due, "labour_due": lab_due, "subcontract_due": sub_due, "total_due": sup_due + lab_due + sub_due})

    return {"table": sorted(rows, key=lambda x: x["total_due"], reverse=True)}


@router.get("/sites/unchecked-control")
async def b5_site_unchecked_control(
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """B5: Site Unchecked Control"""
    cid = user["company_id"]
    sites_filter = parse_multi(site_ids)
    all_sites = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)

    rows = []
    for site in all_sites:
        if sites_filter and site["id"] not in sites_filter: continue
        sid = site["id"]
        uc = lambda coll: db[coll].count_documents({"company_id": cid, "site_id": sid, "checked_status": {"$ne": "checked"}})
        ch_c = await uc("challans")
        bi_c = await uc("bills")
        pa_c = await uc("payments")
        st_c = await uc("stock_transactions")
        rows.append({"site": site["name"], "challans": ch_c, "bills": bi_c, "payments": pa_c, "inventory": st_c, "total": ch_c + bi_c + pa_c + st_c})

    return {"table": sorted(rows, key=lambda x: x["total"], reverse=True)}


# ══════════════════════════════════════════════════════════════
# SECTION C: PEOPLE / INDIVIDUALS (5 reports)
# ══════════════════════════════════════════════════════════════

@router.get("/people/party-summary")
async def c1_party_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    party_type: Optional[str] = None, party_ids: Optional[str] = None,
    site_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """C1: Party Summary (Any type)"""
    cid = user["company_id"]
    p_filter = parse_multi(party_ids)
    s_filter = parse_multi(site_ids)
    pt_filter = parse_multi(party_type)

    pq = {"company_id": cid, "status": "active"}
    if p_filter: pq["id"] = {"$in": p_filter}
    if pt_filter: pq["party_type"] = {"$in": pt_filter}
    parties = await db.parties.find(pq, {"_id": 0}).to_list(5000)

    total_bills = 0; total_paid = 0; total_due = 0; total_unc = 0
    rows = []
    from feature_flags import flag_enabled
    for p in parties:
        bq = {"company_id": cid, "party_id": p["id"]}
        paq = {"company_id": cid, "party_id": p["id"]}
        if s_filter: bq["site_id"] = {"$in": s_filter}; paq["site_id"] = {"$in": s_filter}
        apply_date_range(bq, "bill_date", date_from, date_to)
        apply_date_range(paq, "payment_date", date_from, date_to)
        # CANONICAL FIX: exclude site_transfer_bill (no external dues from internal transfers)
        # Flag: C1_PARTY_SUMMARY_EXCLUDE_TRANSFERS_V2
        if flag_enabled("C1_PARTY_SUMMARY_EXCLUDE_TRANSFERS_V2"):
            bq["bill_type"] = {"$ne": "site_transfer_bill"}

        bills = await db.bills.find(bq, {"_id": 0, "total_amount": 1, "grand_total": 1, "checked_status": 1, "bill_date": 1}).to_list(5000)
        pays = await db.payments.find(paq, {"_id": 0, "amount": 1, "payment_date": 1}).to_list(5000)

        billed = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
        paid = sum(x.get("amount", 0) for x in pays)
        due = billed - paid + p.get("opening_balance", 0) * (1 if p.get("opening_balance_type") != "cr" else -1)
        unc = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills if b.get("checked_status") != "checked")
        last = max([b.get("bill_date", "") for b in bills] + [x.get("payment_date", "") for x in pays], default="")

        if billed or paid or abs(due) > 0:
            rows.append({"party": p["name"], "type": p.get("party_type", ""), "bills": billed, "paid": paid, "due": due, "last_activity": last, "unchecked": unc})
            total_bills += billed; total_paid += paid; total_due += due; total_unc += unc

    rows.sort(key=lambda x: abs(x["due"]), reverse=True)
    return {
        "tiles": {"total_bills": total_bills, "total_paid": total_paid, "total_due": total_due, "unchecked": total_unc},
        "table": rows
    }


@router.get("/people/transactions")
async def c2_party_transactions(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    party_ids: Optional[str] = None, site_ids: Optional[str] = None,
    checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """C2: Party Transactions"""
    cid = user["company_id"]
    p_filter = parse_multi(party_ids)
    s_filter = parse_multi(site_ids)
    pm = await party_name_map(cid)
    sm = await site_name_map(cid)

    bq = {"company_id": cid}
    pq = {"company_id": cid}
    if p_filter: bq["party_id"] = {"$in": p_filter}; pq["party_id"] = {"$in": p_filter}
    if s_filter: bq["site_id"] = {"$in": s_filter}; pq["site_id"] = {"$in": s_filter}
    apply_date_range(bq, "bill_date", date_from, date_to)
    apply_date_range(pq, "payment_date", date_from, date_to)
    apply_checked(bq, checked)

    bills = await db.bills.find(bq, {"_id": 0}).to_list(5000)
    payments = await db.payments.find(pq, {"_id": 0}).to_list(5000)

    rows = []
    for b in bills:
        rows.append({"date": b.get("bill_date"), "site": sm.get(b.get("site_id"), ""), "party": pm.get(b.get("party_id"), {}).get("name", ""), "bill": b.get("grand_total", b.get("total_amount", 0)), "payment": 0, "checked": b.get("checked_status", "unchecked")})
    for p in payments:
        rows.append({"date": p.get("payment_date"), "site": sm.get(p.get("site_id"), ""), "party": pm.get(p.get("party_id"), {}).get("name", ""), "bill": 0, "payment": p.get("amount", 0), "checked": p.get("checked_status", "checked")})

    rows.sort(key=lambda x: x["date"] or "", reverse=True)
    return {"table": rows[:500]}


@router.get("/people/staff-advance")
async def c3_staff_advance(
    site_ids: Optional[str] = None, party_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """C3: Staff Salary & Advance"""
    cid = user["company_id"]
    pm = await party_name_map(cid)
    sm = await site_name_map(cid)
    s_filter = parse_multi(site_ids)
    p_filter = parse_multi(party_ids)

    aq = {"company_id": cid}
    if p_filter: aq["staff_party_id"] = {"$in": p_filter}
    advances = await db.staff_advances.find(aq, {"_id": 0}).to_list(5000)

    # Canonical salary source: salary_payments collection (Salary Module)
    spq = {"company_id": cid}
    if p_filter: spq["staff_id"] = {"$in": p_filter}
    salary_payments = await db.salary_payments.find(spq, {"_id": 0}).to_list(5000)

    # Also fetch salary_staff to resolve staff_id → party_id mapping
    staff_docs = await db.salary_staff.find({"company_id": cid}, {"_id": 0, "id": 1, "party_id": 1, "site_allocations": 1}).to_list(1000)
    staff_to_party = {s["id"]: s.get("party_id", s["id"]) for s in staff_docs}
    staff_site_map = {}
    for s in staff_docs:
        allocs = s.get("site_allocations", [])
        if allocs:
            staff_site_map[s["id"]] = allocs[0].get("site_id", "")

    staff_data = defaultdict(lambda: {"salary_paid": 0, "advance_given": 0, "advance_pending": 0, "last_payment": "", "site": ""})
    for a in advances:
        sid = a.get("staff_party_id", "")
        staff_data[sid]["advance_given"] += a.get("amount", 0)
        staff_data[sid]["advance_pending"] += a.get("amount", 0) - a.get("settled_amount", 0)
    for p in salary_payments:
        raw_sid = p.get("staff_id", "")
        # Map salary_staff.id → party_id for display
        pid = staff_to_party.get(raw_sid, raw_sid)
        staff_data[pid]["salary_paid"] += p.get("amount", 0)
        if p.get("payment_date", "") > staff_data[pid]["last_payment"]:
            staff_data[pid]["last_payment"] = p.get("payment_date", "")
            site_id = staff_site_map.get(raw_sid, "")
            if site_id:
                staff_data[pid]["site"] = sm.get(site_id, "")

    rows = [{"staff": pm.get(k, {}).get("name", "Unknown"), "salary_paid": v["salary_paid"], "advance_given": v["advance_given"], "advance_pending": v["advance_pending"], "last_payment": v["last_payment"], "site": v["site"]} for k, v in staff_data.items()]
    rows.sort(key=lambda x: x["salary_paid"] + x["advance_given"], reverse=True)
    return {"tiles": {"total_salary": sum(r["salary_paid"] for r in rows), "total_advance_given": sum(r["advance_given"] for r in rows), "total_advance_pending": sum(r["advance_pending"] for r in rows)}, "table": rows}


@router.get("/people/labour-subcontract")
async def c4_labour_subcontract(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    party_ids: Optional[str] = None, site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """C4: Labour/Subcontract Summary"""
    cid = user["company_id"]
    p_filter = parse_multi(party_ids)
    s_filter = parse_multi(site_ids)
    pm = await party_name_map(cid)
    sm = await site_name_map(cid)

    # FIX D008: Dynamic labour party types
    labour_types = await get_labour_party_types(cid)
    pq = {"company_id": cid, "party_type": {"$in": labour_types}, "status": "active"}
    if p_filter: pq["id"] = {"$in": p_filter}
    parties = await db.parties.find(pq, {"_id": 0}).to_list(5000)

    rows = []
    from feature_flags import flag_enabled
    for p in parties:
        bq = {"company_id": cid, "party_id": p["id"]}
        paq = {"company_id": cid, "party_id": p["id"]}
        if s_filter: bq["site_id"] = {"$in": s_filter}; paq["site_id"] = {"$in": s_filter}
        apply_date_range(bq, "bill_date", date_from, date_to)
        apply_date_range(paq, "payment_date", date_from, date_to)
        # CANONICAL FIX: exclude site_transfer_bill
        # Flag: C4_LABOUR_EXCLUDE_TRANSFERS_V2
        if flag_enabled("C4_LABOUR_EXCLUDE_TRANSFERS_V2"):
            bq["bill_type"] = {"$ne": "site_transfer_bill"}
        bills = await db.bills.find(bq, {"_id": 0, "total_amount": 1, "grand_total": 1, "site_id": 1, "bill_date": 1}).to_list(5000)
        pays = await db.payments.find(paq, {"_id": 0, "amount": 1}).to_list(5000)
        billed = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
        paid = sum(x.get("amount", 0) for x in pays)
        ob = p.get("opening_balance", 0) * (1 if p.get("opening_balance_type") != "cr" else -1)
        due = billed - paid + ob
        last_bill = max((b.get("bill_date", "") for b in bills), default="")
        site_set = set(b.get("site_id") for b in bills)
        site_names = ", ".join(sm.get(s, "") for s in site_set if sm.get(s))
        if billed or paid or abs(due) > 0:
            rows.append({"party": p["name"], "site": site_names, "bill": billed, "paid": paid, "due": due, "opening_balance": ob, "last_bill": last_bill})

    rows.sort(key=lambda x: x["due"], reverse=True)
    return {"table": rows}


@router.get("/people/lender-interest")
async def c5_lender_interest(user: dict = Depends(get_current_user)):
    """C5: Lender & Interest — canonical source: loans_v2 + loan_schedule_v2 (Loan Module)"""
    cid = user["company_id"]
    pm = await party_name_map(cid)

    # Use canonical Loan Module collections
    loans = await db.loans_v2.find({"company_id": cid}, {"_id": 0}).to_list(100)

    rows = []
    for loan in loans:
        # Aggregate interest from loan_schedule_v2
        sched = await db.loan_schedule_v2.find(
            {"loan_id": loan["id"]}, {"_id": 0, "interest_due_final": 1, "interest_paid": 1}
        ).to_list(1000)
        int_accrued = sum(e.get("interest_due_final", 0) for e in sched)
        int_paid    = sum(e.get("interest_paid", 0) for e in sched)
        rows.append({
            "lender":        pm.get(loan.get("lender_party_id"), {}).get("name", ""),
            "principal":     loan.get("principal_amount", 0),
            "interest_due":  round(int_accrued, 2),
            "paid":          round(int_paid, 2),
            "due":           round(int_accrued - int_paid, 2),
            "status":        loan.get("status", ""),
        })

    return {"tiles": {"total_principal": sum(r["principal"] for r in rows), "total_interest_due": sum(r["interest_due"] for r in rows), "total_paid": sum(r["paid"] for r in rows), "total_outstanding": sum(r["due"] for r in rows)}, "table": rows}


# ══════════════════════════════════════════════════════════════
# SECTION D: COMPANY PROFIT & SUMMARY (5 reports)
# ══════════════════════════════════════════════════════════════

@router.get("/company/money-summary")
async def d1_company_money_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """D1: Company Money Summary — RPT-W02
    REPORTS_AGG_MODE=off|shadow|on controls pipeline selection.
    off/shadow → Python to_list (always safe). on → MongoDB $group pipeline.
    Shadow: runs new pipeline in background, compares, logs diff (never changes output).
    """
    import asyncio
    from feature_flags import flag_enabled
    from report_shadow import shadow_run_nonblocking, get_rpt_mode
    from report_pipelines import pipeline_money_summary

    cid = user["company_id"]
    s_filter = parse_multi(site_ids)
    mode = get_rpt_mode("RPT_MONEY_SUMMARY_MODE")  # per-endpoint flag

    # ── on mode: use new pipeline (only after gate passes) ──────────────
    if mode == "on":
        return await pipeline_money_summary(cid, s_filter, date_from, date_to)

    # ── off / shadow: use OLD Python path (always safe, source of truth) ──
    rq = {"company_id": cid}
    pq = {"company_id": cid}
    if s_filter: rq["site_id"] = {"$in": s_filter}; pq["site_id"] = {"$in": s_filter}
    apply_date_range(rq, "receipt_date", date_from, date_to)
    apply_date_range(pq, "payment_date", date_from, date_to)

    receipts = await db.govt_receipts.find(rq, {"_id": 0}).to_list(10000)
    payments = await db.payments.find(pq, {"_id": 0}).to_list(10000)
    # CANONICAL FIX: exclude site_transfer_bill from total_due (internal, not external P&L)
    # Flag: D1_COMPANY_SUMMARY_EXCLUDE_TRANSFERS_V2
    from feature_flags import flag_enabled
    bq_d1 = {"company_id": cid, **({"site_id": {"$in": s_filter}} if s_filter else {})}
    if flag_enabled("D1_COMPANY_SUMMARY_EXCLUDE_TRANSFERS_V2"):
        bq_d1["bill_type"] = {"$ne": "site_transfer_bill"}
    bills = await db.bills.find(bq_d1, {"_id": 0, "total_amount": 1, "grand_total": 1, "checked_status": 1, "site_id": 1}).to_list(10000)
    banks = await db.bank_accounts.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(100)

    t_received = sum(r.get("net_amount", 0) for r in receipts)
    t_paid = sum(p.get("amount", 0) for p in payments)
    t_billed = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
    t_due = t_billed - t_paid
    bank_bal = sum(b.get("opening_balance", 0) for b in banks)
    cash_paid = sum(p.get("amount", 0) for p in payments if p.get("is_cash"))
    bank_paid = sum(p.get("amount", 0) for p in payments if not p.get("is_cash"))

    sm = await site_name_map(cid)
    site_rows = defaultdict(lambda: {"received": 0, "paid": 0, "due": 0, "net": 0, "unchecked": 0})
    for r in receipts:
        site_rows[r.get("site_id")]["received"] += r.get("net_amount", 0)
    for p in payments:
        site_rows[p.get("site_id")]["paid"] += p.get("amount", 0)
    for b in bills:
        site_rows[b.get("site_id")]["due"] += b.get("grand_total", b.get("total_amount", 0))
        if b.get("checked_status") != "checked":
            site_rows[b.get("site_id")]["unchecked"] += b.get("grand_total", b.get("total_amount", 0))

    rows = [{"site": sm.get(k, "Unknown"), "received": v["received"], "paid": v["paid"], "due": v["due"] - v["paid"] + v["received"], "net": v["received"] - v["paid"], "unchecked": v["unchecked"]} for k, v in site_rows.items() if k]

    result = {
        "tiles": {"total_received": t_received, "total_paid": t_paid, "total_due": t_due, "bank_balance": bank_bal, "cash_balance": 0},
        "table": sorted(rows, key=lambda x: x["net"], reverse=True)
    }

    # Shadow: sampled 10%, non-blocking, circuit-broken, 5s timeout
    if mode == "shadow":
        import asyncio as _aio
        shadow_run_nonblocking(
            "RPT-W02", result,
            pipeline_money_summary(cid, s_filter, date_from, date_to),
            sample_rate=0.10
        )

    return result


@router.get("/company/gross-profit")
async def d2_gross_profit(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """D2: Corrected Gross Profit (Site-wise). Uses profit engine."""
    s_filter = parse_multi(site_ids)
    sites = await calculate_profit_by_site(user["company_id"], date_from=date_from, date_to=date_to, checked=checked or "all")
    if s_filter:
        sites = [s for s in sites if s["site_id"] in s_filter]
    t_rev = sum(s["revenue"] for s in sites)
    t_direct = sum(s["direct_cost"] for s in sites)
    rows = [{"site": s["site_name"], "revenue": s["revenue"], "supplier_bills": s["supplier_bills"], "labour_subcon_payments": s["non_supplier_payments"], "daily_kharch": s["daily_kharch"], "direct_cost": s["direct_cost"], "gross_profit": s["gross_profit"], "gp_pct": s["gross_margin_pct"]} for s in sites if s["revenue"] or s["total_expense"]]
    return {
        "tiles": {"revenue": t_rev, "direct_cost": t_direct, "gross_profit": t_rev - t_direct},
        "table": rows,
        "note": "Expense = Supplier Bills (accrual) + Non-supplier Payments (cash) + Daily Kharch. Challans excluded."
    }


@router.get("/company/net-profit")
async def d3_net_profit(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    checked: Optional[str] = None,
    debug: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """D3: Corrected Net Profit (Company). Uses profit engine.
    Add ?debug=1 to see canonical sources + reconciliation proof."""
    cid = user["company_id"]
    p = await calculate_profit(cid, date_from=date_from, date_to=date_to, checked=checked or "all")

    result = {
        "tiles": {"gross_profit": p["profit"]["gross_profit"], "overhead": p["cost_breakdown"]["overhead"], "interest": p["cost_breakdown"]["interest"], "net_profit": p["profit"]["net_profit"]},
        "table": [
            {"item": f"Revenue ({p['revenue']['basis'].title()} Receipts)", "amount": p["revenue"]["total"]},
            {"item": "Supplier Bills (Accrual)", "amount": p["expenses"]["supplier_bills"]},
            {"item": "Non-supplier Payments (Cash)", "amount": p["expenses"]["non_supplier_payments"]},
            {"item": "Direct Cost", "amount": p["cost_breakdown"]["direct_cost"]},
            {"item": "Gross Profit", "amount": p["profit"]["gross_profit"]},
            {"item": "Daily Kharch", "amount": p["expenses"]["daily_kharch"]},
            {"item": "Overhead", "amount": p["cost_breakdown"]["overhead"]},
            {"item": "Interest", "amount": p["cost_breakdown"]["interest"]},
            {"item": "Net Profit", "amount": p["profit"]["net_profit"]},
        ],
        "note": "Challans excluded. Supplier expense = Bills. Non-supplier expense = Payments."
    }

    if debug == "1":
        # Reconciliation proof
        breakdown_sum = round(
            p["expenses"]["supplier_bills"] + p["expenses"]["non_supplier_payments"] +
            p["cost_breakdown"]["overhead"] + p["cost_breakdown"]["interest"], 2
        )
        np_from_formula = round(p["revenue"]["total"] - breakdown_sum, 2)
        overhead_check = round(
            p["expenses"]["daily_kharch"] + p["expenses"]["salary"] +
            p["expenses"]["roznamcha"] + p["expenses"]["p2_commission"] +
            p["expenses"]["bg_charges"], 2
        )
        result["debug"] = {
            "canonical_used": [
                "calculate_profit (profit_engine.py)",
                "Source: bills.grand_total WHERE bill_type != site_transfer_bill",
                "Source: salary_payments (Salary Module, FROZEN)",
                "Source: loan_schedule_v2 (Loan Module, FROZEN)",
                "Source: expenses WHERE expense_type != salary (Daily Kharch)",
                "Source: bg_expenses (BG charges)",
                "Source: roznamcha_expenses (Wallet)",
                "Source: p2_deals.commission_amount (P2, FROZEN)",
            ],
            "filters_applied": {
                "company_id": cid,
                "date_from": date_from,
                "date_to": date_to,
                "checked": checked or "all",
                "site_ids": "ALL (company-level)",
            },
            "data_sources": {
                "bills": "bills collection",
                "salary": "salary_payments collection (FROZEN)",
                "interest": "loan_schedule_v2 collection (FROZEN)",
                "dk": "expenses WHERE expense_type != salary",
                "bg": "bg_expenses",
                "roznamcha": "roznamcha_expenses",
                "p2": "p2_deals",
                "revenue": "govt_receipts.net_amount + other_income.total_amount",
            },
            "reconciliation": {
                "total": p["profit"]["net_profit"],
                "formula_check": np_from_formula,
                "diff": round(abs(p["profit"]["net_profit"] - np_from_formula), 2),
                "diff_ok": abs(p["profit"]["net_profit"] - np_from_formula) < 2.0,
                "overhead_breakdown": {
                    "dk": p["expenses"]["daily_kharch"],
                    "salary": p["expenses"]["salary"],
                    "roznamcha": p["expenses"]["roznamcha"],
                    "p2_commission": p["expenses"]["p2_commission"],
                    "bg_charges": p["expenses"]["bg_charges"],
                    "sum": overhead_check,
                    "reported_overhead": p["cost_breakdown"]["overhead"],
                    "diff": round(abs(overhead_check - p["cost_breakdown"]["overhead"]), 2),
                },
            },
            "counts": p.get("counts", {}),
            "canonical_version": "2.0.0",
        }

    return result


@router.get("/company/where-money-went")
async def d4_where_money_went(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Where Money Went — canonical cost breakdown by category.
    Uses: bills (all types for cost analysis), salary_payments (module), DK, roznamcha, p2, bg, interest.
    """
    cid = user["company_id"]
    s_filter = parse_multi(site_ids)

    costs: dict = defaultdict(lambda: {"amount": 0.0, "sites": set(), "unchecked": 0.0})

    # Bills — ALL types (for cost analysis, show transfers separately)
    bq: dict = {"company_id": cid}
    if s_filter: bq["site_id"] = {"$in": s_filter}
    apply_date_range(bq, "bill_date", date_from, date_to)
    bills = await db.bills.find(bq, {"_id": 0, "bill_type": 1, "grand_total": 1,
                                      "total_amount": 1, "site_id": 1, "checked_status": 1}).to_list(10000)
    type_labels = {
        "supplier_bill":     "Material / Supplier",
        "labour_bill":       "Labour",
        "subcontractor_bill":"Subcontractor",
        "staff_claim":       "Staff Claims",
        "office_expense":    "Office Expense",
        "site_transfer_bill":"Site Transfers (Internal)",
    }
    for b in bills:
        label = type_labels.get(b.get("bill_type"), b.get("bill_type", "Other Bills"))
        amt = b.get("grand_total", b.get("total_amount", 0))
        costs[label]["amount"] += amt
        costs[label]["sites"].add(b.get("site_id"))
        if b.get("checked_status") != "checked":
            costs[label]["unchecked"] += amt

    # Daily Kharch (non-salary)
    eq: dict = {"company_id": cid, "expense_type": {"$ne": "salary"}}
    if s_filter: eq["site_id"] = {"$in": s_filter}
    apply_date_range(eq, "expense_date", date_from, date_to)
    exps = await db.expenses.find(eq, {"_id": 0, "category": 1, "amount": 1,
                                        "site_id": 1, "checked_status": 1}).to_list(10000)
    for e in exps:
        label = e.get("category", "Daily Kharch")
        costs[label]["amount"] += e.get("amount", 0)
        costs[label]["sites"].add(e.get("site_id"))
        if e.get("checked_status") != "checked":
            costs[label]["unchecked"] += e.get("amount", 0)

    # Salary — from Salary Module (salary_payments)
    spq: dict = {"company_id": cid}
    apply_date_range(spq, "payment_date", date_from, date_to)
    sal_pmts = await db.salary_payments.find(spq, {"_id": 0, "amount": 1}).to_list(10000)
    sal_total = sum(p.get("amount", 0) for p in sal_pmts)
    if sal_total > 0:
        costs["Salaries"]["amount"] += sal_total
        costs["Salaries"]["sites"].add("company")

    # Roznamcha / Wallet
    rzq: dict = {"company_id": cid}
    if s_filter: rzq["site_id"] = {"$in": s_filter}
    roz_docs = await db.roznamcha_expenses.find(rzq, {"_id": 0, "amount": 1,
                                                        "entry_date": 1, "expense_date": 1, "site_id": 1}).to_list(10000)
    if date_from or date_to:
        def _in(d):
            ed = d.get("entry_date") or d.get("expense_date") or ""
            return (not date_from or ed >= date_from) and (not date_to or ed <= date_to)
        roz_docs = [r for r in roz_docs if _in(r)]
    roz_total = sum(r.get("amount", 0) for r in roz_docs)
    if roz_total > 0:
        costs["Roznamcha / Wallet"]["amount"] += roz_total
        costs["Roznamcha / Wallet"]["sites"].update({r.get("site_id") for r in roz_docs})

    # P2 Commission
    p2q: dict = {"company_id": cid}
    if s_filter: p2q["site_id"] = {"$in": s_filter}
    apply_date_range(p2q, "deal_date", date_from, date_to)
    p2_docs = await db.p2_deals.find(p2q, {"_id": 0, "commission_amount": 1}).to_list(10000)
    p2_total = sum(d.get("commission_amount", 0) for d in p2_docs)
    if p2_total > 0:
        costs["P2 Commission"]["amount"] += p2_total

    # BG Charges
    bgq: dict = {"company_id": cid}
    if s_filter: bgq["site_id"] = {"$in": s_filter}
    apply_date_range(bgq, "expense_date", date_from, date_to)
    bg_docs = await db.bg_expenses.find(bgq, {"_id": 0, "amount": 1}).to_list(10000)
    bg_total = sum(b.get("amount", 0) for b in bg_docs)
    if bg_total > 0:
        costs["BG Charges"]["amount"] += bg_total

    # Loan Interest (accrued — company level, via oracle)
    if not s_filter:
        from report_logic_canonical.oracle import canonical_interest
        interest, _ = await canonical_interest(cid, date_from, date_to)
        if interest > 0:
            costs["Loan Interest (Accrued)"]["amount"] += interest

    rows = sorted([{
        "cost_head":   k,
        "amount":      round(v["amount"], 2),
        "sites_count": len(v["sites"]),
        "unchecked":   round(v["unchecked"], 2),
    } for k, v in costs.items()], key=lambda x: x["amount"], reverse=True)

    grand_total = sum(r["amount"] for r in rows)
    return {
        "tiles": {"grand_total": round(grand_total, 2), "categories": len(rows)},
        "table": rows,
    }


@router.get("/company/cashflow")
async def d5_cashflow(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Cash Flow — actual cash in / cash out.
    Canonical sources:
    - Cash IN:  govt_receipts.net_amount (actual cash received)
    - Cash OUT: payments.amount (all party types, actual cash paid)
                salary_payments.amount (from Salary Module)
                expenses.amount WHERE type != salary (Daily Kharch cash)
                roznamcha_expenses.amount (wallet cash)
                bg_expenses.amount (BG charge payments)
    """
    cid = user["company_id"]
    s_filter = parse_multi(site_ids)

    # Cash IN
    rq: dict = {"company_id": cid}
    if s_filter: rq["site_id"] = {"$in": s_filter}
    apply_date_range(rq, "receipt_date", date_from, date_to)
    receipts = await db.govt_receipts.find(rq, {"_id": 0, "net_amount": 1}).to_list(10000)

    # Also include Other Income received
    oiq: dict = {"company_id": cid}
    if s_filter: oiq["site_id"] = {"$in": s_filter}
    apply_date_range(oiq, "income_date", date_from, date_to)
    other_income_docs = await db.other_income.find(oiq, {"_id": 0, "total_amount": 1}).to_list(10000)

    # Cash OUT — all payment types (exclude dual-write salary/loan to avoid double-count with sal_pmts)
    pq: dict = {"company_id": cid, "source_module": {"$nin": ["salary", "loan"]}}
    if s_filter: pq["site_id"] = {"$in": s_filter}
    apply_date_range(pq, "payment_date", date_from, date_to)
    payments = await db.payments.find(pq, {"_id": 0, "amount": 1, "party_type": 1}).to_list(10000)

    # Salary payments (Salary Module)
    spq: dict = {"company_id": cid}
    apply_date_range(spq, "payment_date", date_from, date_to)
    sal_pmts = await db.salary_payments.find(spq, {"_id": 0, "amount": 1}).to_list(10000)

    # Daily Kharch (non-salary expenses)
    eq: dict = {"company_id": cid, "expense_type": {"$ne": "salary"}}
    if s_filter: eq["site_id"] = {"$in": s_filter}
    apply_date_range(eq, "expense_date", date_from, date_to)
    dk_exps = await db.expenses.find(eq, {"_id": 0, "amount": 1}).to_list(10000)

    # Roznamcha / Wallet
    rzq: dict = {"company_id": cid}
    if s_filter: rzq["site_id"] = {"$in": s_filter}
    roz_docs = await db.roznamcha_expenses.find(rzq, {"_id": 0, "amount": 1, "entry_date": 1, "expense_date": 1}).to_list(10000)
    if date_from or date_to:
        def _in(d):
            ed = d.get("entry_date") or d.get("expense_date") or ""
            return (not date_from or ed >= date_from) and (not date_to or ed <= date_to)
        roz_docs = [r for r in roz_docs if _in(r)]

    # BG Charges
    bgq: dict = {"company_id": cid}
    if s_filter: bgq["site_id"] = {"$in": s_filter}
    apply_date_range(bgq, "expense_date", date_from, date_to)
    bg_docs = await db.bg_expenses.find(bgq, {"_id": 0, "amount": 1}).to_list(10000)

    # Totals
    money_in   = round(sum(r.get("net_amount", 0) for r in receipts), 2)
    other_in   = round(sum(d.get("total_amount", 0) for d in other_income_docs), 2)
    total_in   = money_in + other_in

    pay_out    = round(sum(p.get("amount", 0) for p in payments), 2)
    sal_out    = round(sum(p.get("amount", 0) for p in sal_pmts), 2)
    dk_out     = round(sum(e.get("amount", 0) for e in dk_exps), 2)
    roz_out    = round(sum(r.get("amount", 0) for r in roz_docs), 2)
    bg_out     = round(sum(b.get("amount", 0) for b in bg_docs), 2)
    total_out  = round(pay_out + sal_out + dk_out + roz_out + bg_out, 2)
    net_cash   = round(total_in - total_out, 2)

    return {
        "tiles": {"money_in": total_in, "money_out": total_out, "net_cash": net_cash,
                  "govt_receipts": money_in, "other_income": other_in},
        "table": [
            {"item": "Govt Receipts (Net)",       "category": "Cash In",  "amount": money_in},
            {"item": "Other Income Received",      "category": "Cash In",  "amount": other_in},
            {"item": "Payments to Parties",        "category": "Cash Out", "amount": pay_out},
            {"item": "Salary Payments",            "category": "Cash Out", "amount": sal_out},
            {"item": "Daily Kharch",               "category": "Cash Out", "amount": dk_out},
            {"item": "Roznamcha / Wallet",         "category": "Cash Out", "amount": roz_out},
            {"item": "BG Charges",                 "category": "Cash Out", "amount": bg_out},
            {"item": "Net Cash Flow",              "category": "Net",      "amount": net_cash},
        ]
    }


# ══════════════════════════════════════════════════════════════
# SECTION E: PAYMENTS (5 reports)
# ══════════════════════════════════════════════════════════════

@router.get("/payments/summary")
async def e1_payment_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, payment_types: Optional[str] = None,
    party_types: Optional[str] = None, party_ids: Optional[str] = None,
    bank_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """E1: Payment Summary"""
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(site_ids))
    apply_multi(q, "payment_type", parse_multi(payment_types))
    apply_multi(q, "party_type", parse_multi(party_types))
    apply_multi(q, "party_id", parse_multi(party_ids))
    apply_multi(q, "bank_account_id", parse_multi(bank_ids))
    apply_date_range(q, "payment_date", date_from, date_to)
    apply_checked(q, checked)

    payments = await db.payments.find(q, {"_id": 0}).to_list(10000)
    pm = await party_name_map(cid)
    sm = await site_name_map(cid)

    total = sum(p.get("amount", 0) for p in payments)
    unc_total = sum(p.get("amount", 0) for p in payments if p.get("checked_status") != "checked")
    cash_total = sum(p.get("amount", 0) for p in payments if p.get("is_cash"))
    bank_total = sum(p.get("amount", 0) for p in payments if not p.get("is_cash"))

    rows = [{"date": p.get("payment_date"), "site": sm.get(p.get("site_id"), ""), "paid_to": pm.get(p.get("party_id"), {}).get("name", ""), "type": p.get("payment_type", ""), "amount": p.get("amount", 0), "status": p.get("checked_status", "unchecked")} for p in sorted(payments, key=lambda x: x.get("payment_date", ""), reverse=True)]

    return {
        "tiles": {"total_paid": total, "unchecked_paid": unc_total, "count": len(payments), "avg_payment": round(total / len(payments), 0) if payments else 0, "bank_paid": bank_total, "cash_paid": cash_total},
        "table": rows[:500]
    }


@router.get("/payments/by-bank")
async def e2_by_bank(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    bank_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """E2: Payments by Bank Account"""
    cid = user["company_id"]
    banks = await db.bank_accounts.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(100)
    b_filter = parse_multi(bank_ids)

    rows = []
    for bank in banks:
        if b_filter and bank["id"] not in b_filter: continue
        q = {"company_id": cid, "bank_account_id": bank["id"], "is_cash": False}
        apply_date_range(q, "payment_date", date_from, date_to)
        apply_checked(q, checked)
        payments = await db.payments.find(q, {"_id": 0, "amount": 1, "payment_date": 1, "checked_status": 1}).to_list(10000)
        if payments:
            total_paid = sum(p.get("amount", 0) for p in payments)
            unc = len([p for p in payments if p.get("checked_status") != "checked"])
            rows.append({"bank_account": f"{bank['bank_name']} - {bank.get('account_no', '')[-4:]}", "paid": total_paid, "count": len(payments), "largest": max(p.get("amount", 0) for p in payments), "last_date": max(p.get("payment_date", "") for p in payments), "unchecked": unc})

    return {"table": sorted(rows, key=lambda x: x["paid"], reverse=True)}


@router.get("/payments/by-party-type")
async def e3_by_party_type(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, checked: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """E3: Payments by Party Type"""
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "site_id", parse_multi(site_ids))
    apply_date_range(q, "payment_date", date_from, date_to)
    apply_checked(q, checked)

    payments = await db.payments.find(q, {"_id": 0}).to_list(10000)
    pm = await party_name_map(cid)
    sm = await site_name_map(cid)

    by_type = defaultdict(lambda: {"paid": 0, "count": 0, "parties": defaultdict(float), "sites": defaultdict(float), "unchecked": 0})
    for p in payments:
        pt = (p.get("party_type") or "other").replace("_", " ").title()
        by_type[pt]["paid"] += p.get("amount", 0)
        by_type[pt]["count"] += 1
        by_type[pt]["parties"][p.get("party_id", "")] += p.get("amount", 0)
        by_type[pt]["sites"][p.get("site_id", "")] += p.get("amount", 0)
        if p.get("checked_status") != "checked":
            by_type[pt]["unchecked"] += p.get("amount", 0)

    tiles = {}
    rows = []
    for pt, data in by_type.items():
        top_party_id = max(data["parties"], key=data["parties"].get, default="")
        top_site_id = max(data["sites"], key=data["sites"].get, default="")
        rows.append({"party_type": pt, "paid": data["paid"], "count": data["count"], "top_party": pm.get(top_party_id, {}).get("name", ""), "top_site": sm.get(top_site_id, ""), "unchecked": data["unchecked"]})
        tiles[pt.lower().replace(" ", "_") + "_paid"] = data["paid"]

    return {"tiles": tiles, "table": sorted(rows, key=lambda x: x["paid"], reverse=True)}


@router.get("/payments/due-vs-paid")
async def e4_due_vs_paid(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, party_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """E4: Payments Due vs Paid"""
    cid = user["company_id"]
    s_filter = parse_multi(site_ids)
    p_filter = parse_multi(party_ids)
    pm = await party_name_map(cid)
    sm = await site_name_map(cid)

    # FIX D008: Dynamic payable party types
    payable_types = await get_payable_party_types(cid)
    pq = {"company_id": cid, "party_type": {"$in": payable_types}, "status": "active"}
    if p_filter: pq["id"] = {"$in": p_filter}
    parties = await db.parties.find(pq, {"_id": 0}).to_list(5000)

    total_due = 0; total_paid = 0
    rows = []
    from feature_flags import flag_enabled
    for p in parties:
        bq = {"company_id": cid, "party_id": p["id"]}
        payq = {"company_id": cid, "party_id": p["id"]}
        if s_filter: bq["site_id"] = {"$in": s_filter}; payq["site_id"] = {"$in": s_filter}
        apply_date_range(payq, "payment_date", date_from, date_to)
        # CANONICAL FIX: exclude site_transfer_bill (no external dues from transfers)
        # Flag: E4_DUE_VS_PAID_EXCLUDE_TRANSFERS_V2
        if flag_enabled("E4_DUE_VS_PAID_EXCLUDE_TRANSFERS_V2"):
            bq["bill_type"] = {"$ne": "site_transfer_bill"}

        bills = await db.bills.find(bq, {"_id": 0, "total_amount": 1, "grand_total": 1}).to_list(5000)
        pays = await db.payments.find(payq, {"_id": 0, "amount": 1, "payment_date": 1}).to_list(5000)

        billed = sum(b.get("grand_total", b.get("total_amount", 0)) for b in bills)
        paid_period = sum(x.get("amount", 0) for x in pays)
        due = billed - paid_period + p.get("opening_balance", 0) * (1 if p.get("opening_balance_type") != "cr" else -1)
        last_paid = max((x.get("payment_date", "") for x in pays), default="")

        if billed or paid_period or abs(due) > 0:
            rows.append({"party": p["name"], "due": due, "paid_period": paid_period, "remaining": due, "last_paid": last_paid})
            total_due += due; total_paid += paid_period

    rows.sort(key=lambda x: x["due"], reverse=True)
    return {
        "tiles": {"total_due": total_due, "total_paid": total_paid, "remaining": total_due, "highest_due_party": rows[0]["party"] if rows else ""},
        "table": rows
    }


@router.get("/payments/recent")
async def e5_recent_payments(
    party_types: Optional[str] = None, site_ids: Optional[str] = None,
    limit: int = 50,
    user: dict = Depends(get_current_user)
):
    """E5: Recent Payments"""
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_multi(q, "party_type", parse_multi(party_types))
    apply_multi(q, "site_id", parse_multi(site_ids))
    pm = await party_name_map(cid)
    sm = await site_name_map(cid)

    payments = await db.payments.find(q, {"_id": 0}).sort("payment_date", -1).limit(min(limit, 500)).to_list(min(limit, 500))

    rows = [{"date": p.get("payment_date"), "site": sm.get(p.get("site_id"), ""), "paid_to": pm.get(p.get("party_id"), {}).get("name", ""), "type": (p.get("payment_type") or "").replace("_", " ").title(), "amount": p.get("amount", 0), "mode": "Cash" if p.get("is_cash") else "Bank", "status": p.get("checked_status", "unchecked")} for p in payments]

    return {"table": rows, "total": len(rows)}


# ═══════════════════════════════════════════════════════════════
# COMPANY DETAILED — 40-POINT ANALYSIS + SITE SUMMARY TABLE
# ═══════════════════════════════════════════════════════════════

@router.get("/company/detailed-analysis")
async def company_detailed_analysis(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    party_types: Optional[str] = None,   # comma-sep: supplier,subcontractor,labour_contractor
    include_office: str = "true",
    user: dict = Depends(get_current_user),
):
    """Company Analysis: Redesigned KPIs + 9-Column Site Summary."""
    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = date_from or fy_start
    dt = date_to or now.strftime("%Y-%m-%d")
    sites_filter = [s.strip() for s in site_ids.split(",") if s.strip()] if site_ids else None
    party_type_filter = [p.strip() for p in party_types.split(",") if p.strip()] if party_types else None
    show_office = include_office.lower() != "false"

    # FIX C001: Dynamic payable type codes from DB (replaces hardcoded "supplier")
    _payable_types = await get_payable_party_types(cid)

    # ── CACHING: 3 minute TTL for repeated requests ────────────────────
    ck = cache_key("company:detailed", cid, sites=sites_filter or [], df=df, dt=dt, pt=party_type_filter or [], office=show_office)
    cached = await report_cache.get(ck)
    if cached:
        return cached

    # ── All active sites ──────────────────────────────────────────────
    all_sites = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)
    target_sites = all_sites
    if sites_filter:
        target_sites = [s for s in all_sites if s["id"] in sites_filter]
    if not show_office:
        target_sites = [s for s in target_sites if not s.get("is_office")]

    active_site_ids = [s["id"] for s in target_sites]
    non_office_ids  = [s["id"] for s in target_sites if not s.get("is_office")]
    office_site     = next((s for s in target_sites if s.get("is_office")), None)

    # ── 1. Govt Receipts aggregation (Group 1 KPIs) ───────────────────
    rec_q = {"company_id": cid, "receipt_date": {"$gte": df, "$lte": dt}}
    if active_site_ids:
        rec_q["site_id"] = {"$in": active_site_ids}
    all_receipts = await db.govt_receipts.find(rec_q, {"_id": 0,
        "site_id": 1, "gross_amount": 1, "tds_deduction": 1, "gst_deduction": 1,
        "retention_deduction": 1, "other_deduction": 1, "net_amount": 1}).to_list(50000)

    gr_gross      = round(sum(r.get("gross_amount", 0)        for r in all_receipts), 2)
    gr_tds        = round(sum(r.get("tds_deduction", 0)       for r in all_receipts), 2)
    gr_gst        = round(sum(r.get("gst_deduction", 0)       for r in all_receipts), 2)
    gr_retention  = round(sum(r.get("retention_deduction", 0) for r in all_receipts), 2)
    gr_other_ded  = round(sum(r.get("other_deduction", 0)     for r in all_receipts), 2)
    gr_net        = round(sum(r.get("net_amount", 0)          for r in all_receipts), 2)

    # ── 2. Bills (excl. site-to-site) all active sites ────────────────
    bill_q = {"company_id": cid, "bill_date": {"$gte": df, "$lte": dt},
              "bill_type": {"$ne": "site_transfer_bill"}}
    if active_site_ids:
        bill_q["site_id"] = {"$in": active_site_ids}
    # FIX D006: Dynamic bill type mapping instead of hardcoded
    if party_type_filter:
        from deps import get_bill_type_for_party
        allowed_bill_types = []
        for pt in party_type_filter:
            bt = await get_bill_type_for_party(cid, pt)
            allowed_bill_types.append(bt)
        if allowed_bill_types:
            bill_q["bill_type"] = {"$in": allowed_bill_types}
    all_bills = await db.bills.find(bill_q, {"_id": 0, "grand_total": 1, "total_amount": 1, "site_id": 1}).to_list(50000)

    # ── 3. Dynamic Payments by party_type ──────────────────────────────
    # Exclude dual-write payments (salary/loan already in Other Cost/Interest)
    pay_q = {"company_id": cid, "payment_date": {"$gte": df, "$lte": dt},
             "source_module": {"$nin": ["salary", "loan"]}}
    if active_site_ids:
        pay_q["site_id"] = {"$in": active_site_ids}
    if party_type_filter:
        pay_q["party_type"] = {"$in": party_type_filter}
    all_payments = await db.payments.find(pay_q, {"_id": 0, "amount": 1, "party_type": 1, "site_id": 1}).to_list(50000)

    payments_by_type: dict = defaultdict(float)
    for p in all_payments:
        pt = p.get("party_type") or "other"
        payments_by_type[pt] += p.get("amount", 0)

    total_payments_all = round(sum(payments_by_type.values()), 2)

    # ── 4. Supplier outstanding dues ──────────────────────────────────
    # Party-type dues: bills vs payments (from party_types master)
    from routers.party_types import ensure_defaults
    await ensure_defaults(cid)
    pt_master_docs = await db.party_types.find({"company_id": cid, "is_active": True}, {"_id": 0, "code": 1}).sort("sort_order", 1).to_list(100)
    all_party_types = [p["code"] for p in pt_master_docs]
    dues_by_type: dict = {}
    for pt in all_party_types:
        pt_parties = await db.parties.find(
            {"company_id": cid, "party_type": pt, "status": "active"},
            {"_id": 0, "id": 1}
        ).to_list(1000)
        pt_ids = [p["id"] for p in pt_parties]
        if not pt_ids:
            dues_by_type[pt] = 0.0
            continue
        bq = {"company_id": cid, "party_id": {"$in": pt_ids}, "bill_type": {"$ne": "site_transfer_bill"}}
        pq = {"company_id": cid, "party_id": {"$in": pt_ids}}
        billed = await db.bills.aggregate([
            {"$match": bq},
            {"$group": {"_id": None, "t": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}
        ]).to_list(1)
        paid = await db.payments.aggregate([
            {"$match": pq},
            {"$group": {"_id": None, "t": {"$sum": "$amount"}}}
        ]).to_list(1)
        b_val = billed[0]["t"] if billed else 0
        p_val = paid[0]["t"] if paid else 0
        dues_by_type[pt] = round(max(0, b_val - p_val), 2)

    # For lender party type: override dues with actual loan interest due (unpaid) from loans_v2
    # Lenders don't have bills in the bills module — their "dues" = unpaid loan interest
    _lender_loan_ids = [l["id"] for l in await db.loans_v2.find(
        {"company_id": cid, "status": "active"}, {"_id": 0, "id": 1}).to_list(500)]
    if _lender_loan_ids:
        lender_int_agg = await db.loan_schedule_v2.aggregate([
            {"$match": {"loan_id": {"$in": _lender_loan_ids}, "status": {"$in": ["DUE", "PARTIAL"]}}},
            {"$group": {"_id": None, "total_due": {"$sum": {"$subtract": ["$interest_due_final", "$interest_paid"]}}}}
        ]).to_list(1)
        loan_int_due = round(lender_int_agg[0]["total_due"] if lender_int_agg else 0, 2)
        if loan_int_due > 0:
            dues_by_type["lender"] = loan_int_due  # replace bills-based 0 with actual interest due

    total_dues_all = round(sum(dues_by_type.values()), 2)

    # ── 5. Daily Kharch (non-salary expenses) ─────────────────────────
    dk_q = {"company_id": cid, "expense_type": {"$ne": "salary"}, "expense_date": {"$gte": df, "$lte": dt}}
    if active_site_ids:
        dk_q["site_id"] = {"$in": active_site_ids}
    dk_entries = await db.expenses.find(dk_q, {"_id": 0, "amount": 1, "site_id": 1}).to_list(50000)
    total_daily_kharch = round(sum(e.get("amount", 0) for e in dk_entries), 2)

    # ── 6. Roznamcha/Wallet expenses ──────────────────────────────────
    roz_q = {"company_id": cid}
    if active_site_ids:
        roz_q["site_id"] = {"$in": active_site_ids}
    roz_entries = await db.roznamcha_expenses.find(
        roz_q, {"_id": 0, "amount": 1, "site_id": 1, "entry_date": 1, "expense_date": 1}
    ).to_list(50000)
    total_wallet = round(sum(e.get("amount", 0) for e in roz_entries), 2)

    # ── 7. Salary paid ────────────────────────────────────────────────
    sal_q = {"company_id": cid, "payment_date": {"$gte": df, "$lte": dt}}
    sal_entries = await db.salary_payments.find(sal_q, {"_id": 0, "amount": 1}).to_list(10000)
    total_salary = round(sum(s.get("amount", 0) for s in sal_entries), 2)

    # ── 8. Part-B per-site aggregation ───────────────────────────────
    # (used for Part-B cards AND for Total Expense / Other Cost KPIs)
    site_rows = []
    part_b_total_bills      = 0.0
    part_b_total_payments   = 0.0
    part_b_other_cost       = 0.0

    # Salary from Salary Module (salary_payments + site_allocations)
    # salary_payments has staff_id → salary_staff.site_allocations → {site_id, allocation_pct}
    # This is the canonical source — NOT expenses WHERE type=salary (old/legacy)
    sal_pmt_q = {"company_id": cid, "payment_date": {"$gte": df, "$lte": dt}}
    sal_pmts_all = await db.salary_payments.find(
        sal_pmt_q, {"_id": 0, "amount": 1, "staff_id": 1}
    ).to_list(10000)

    # Build staff → site allocation map
    staff_ids_in_pmts = {p["staff_id"] for p in sal_pmts_all if p.get("staff_id")}
    staff_alloc_map: dict = {}   # staff_id → [{site_id, allocation_pct}]
    if staff_ids_in_pmts:
        staff_docs = await db.salary_staff.find(
            {"id": {"$in": list(staff_ids_in_pmts)}, "company_id": cid},
            {"_id": 0, "id": 1, "site_allocations": 1}
        ).to_list(500)
        for s in staff_docs:
            staff_alloc_map[s["id"]] = s.get("site_allocations", [])

    # Distribute salary to sites by allocation_pct
    salary_by_site: dict = defaultdict(float)
    salary_company_level = 0.0  # staff with no site allocation → company-level cost
    for pmt in sal_pmts_all:
        amt = pmt.get("amount", 0) or 0
        allocs = staff_alloc_map.get(pmt.get("staff_id", ""), [])
        if not allocs:
            salary_company_level += amt
        else:
            total_pct = sum(a.get("allocation_pct", 0) for a in allocs) or 100
            for alloc in allocs:
                sid_ = alloc.get("site_id", "")
                pct  = alloc.get("allocation_pct", 0) / total_pct
                salary_by_site[sid_] += amt * pct
    for k in salary_by_site:
        salary_by_site[k] = round(salary_by_site[k], 2)
    salary_company_level = round(salary_company_level, 2)

    p2_q = {"company_id": cid}
    if active_site_ids:
        p2_q["site_id"] = {"$in": active_site_ids}
    p2_deals_all = await db.p2_deals.find(p2_q, {"_id": 0, "commission_amount": 1, "site_id": 1}).to_list(5000)

    # Site transfers for Part-B
    tr_q = {"company_id": cid, "transfer_date": {"$gte": df, "$lte": dt}}
    if active_site_ids:
        tr_q["$or"] = [{"source_site_id": {"$in": active_site_ids}}, {"destination_site_id": {"$in": active_site_ids}}]
    all_transfers = await db.site_transfers_v2.find(tr_q, {"_id": 0,
        "source_site_id": 1, "destination_site_id": 1, "total_amount": 1}).to_list(5000)
    transfer_sent_by_site: dict = defaultdict(float)
    transfer_recv_by_site: dict = defaultdict(float)
    for t in all_transfers:
        val = t.get("total_amount", 0)
        src, dst = t.get("source_site_id", ""), t.get("destination_site_id", "")
        if not active_site_ids or src in active_site_ids:
            transfer_sent_by_site[src] += val
        if not active_site_ids or dst in active_site_ids:
            transfer_recv_by_site[dst] += val

    # Other income by site
    oi_q = {"company_id": cid, "income_date": {"$gte": df, "$lte": dt}}
    if active_site_ids:
        oi_q["site_id"] = {"$in": active_site_ids}
    oi_entries = await db.other_income.find(oi_q, {"_id": 0, "total_amount": 1, "site_id": 1, "income_source": 1}).to_list(10000)
    other_income_by_site: dict = defaultdict(float)
    other_income_by_source: dict = defaultdict(float)
    for e in oi_entries:
        other_income_by_site[e.get("site_id", "")] += e.get("total_amount", 0)
        src = e.get("income_source") or "Other"
        other_income_by_source[src] += e.get("total_amount", 0)
    total_other_income = round(sum(other_income_by_source.values()), 2)

    target_sites_sorted = sorted(target_sites, key=lambda x: (1 if x.get("is_office") else 0, x["name"]))

    # ── Pre-compute Other Expense per site — same definition as "Other Expenses" sidebar module ─
    # Components (site-tagged): Daily Kharch + Salary (Salary Module) + Wallet/Roznamcha + P2 Commission
    # Company-level (not site-tagged): Loan Interest + BG Charges + salary_company_level
    other_expense_by_site: dict = defaultdict(float)

    # DK (non-salary expenses from Daily Kharch)
    for e in dk_entries:
        other_expense_by_site[e.get("site_id", "")] += e.get("amount", 0)

    # Salary — from Salary Module (salary_payments distributed by site_allocations)
    # salary_by_site already computed above; salary_company_level goes into company_other_cost
    for sid_, sal_amt in salary_by_site.items():
        other_expense_by_site[sid_] += sal_amt

    # Wallet / Roznamcha (date-filtered)
    roz_date_entries = [
        e for e in roz_entries
        if (e.get("entry_date") or e.get("expense_date") or "") >= df
        and (e.get("entry_date") or e.get("expense_date") or "9999") <= dt
    ]
    for e in roz_date_entries:
        other_expense_by_site[e.get("site_id", "")] += e.get("amount", 0)

    # P2 Commission (site-tagged)
    for d in p2_deals_all:
        other_expense_by_site[d.get("site_id", "")] += d.get("commission_amount", 0)

    # BG Charges (site-tagged — from FD/BG module, filtered by expense_date in period)
    bg_q_site = {"company_id": cid, "expense_date": {"$gte": df, "$lte": dt}}
    if active_site_ids:
        bg_q_site["site_id"] = {"$in": active_site_ids}
    bg_site_entries = await db.bg_expenses.find(
        bg_q_site, {"_id": 0, "amount": 1, "site_id": 1}
    ).to_list(5000)
    for e in bg_site_entries:
        other_expense_by_site[e.get("site_id", "")] += e.get("amount", 0)

    # ── Govt Expense per site (TDS + GST + Other Deductions — NOT Retention) ──
    # Rule 3: TDS/GST/Other from Gross Receipt are permanent govt deductions = real expense.
    # Retention is a receivable (money will come back) — excluded from expense.
    govt_expense_by_site: dict = defaultdict(float)
    for r in all_receipts:
        sid_r = r.get("site_id", "")
        govt_expense_by_site[sid_r] += (
            r.get("tds_deduction", 0) + r.get("gst_deduction", 0) + r.get("other_deduction", 0)
        )
    total_govt_expense = round(gr_tds + gr_gst + gr_other_ded, 2)
    for sid_r, ge_val in govt_expense_by_site.items():
        other_expense_by_site[sid_r] += ge_val

    # Round
    for k in other_expense_by_site:
        other_expense_by_site[k] = round(other_expense_by_site[k], 2)

    for idx, site in enumerate(target_sites_sorted):
        sid = site["id"]
        # Bills
        sbq = {"company_id": cid, "site_id": sid, "bill_date": {"$gte": df, "$lte": dt},
               "bill_type": {"$ne": "site_transfer_bill"}}
        site_bills = await db.bills.find(sbq, {"_id": 0, "grand_total": 1, "total_amount": 1}).to_list(5000)
        s_bills = round(sum(b.get("grand_total", b.get("total_amount", 0)) for b in site_bills), 2)

        # Payments — NON-SUPPLIER ONLY
        # Supplier payments settle supplier bills (already in Bill Value) — not double-counted
        # Exclude dual-write payments (salary/loan already in Other Cost/Interest)
        spq = {"company_id": cid, "site_id": sid, "payment_date": {"$gte": df, "$lte": dt},
               "party_type": {"$nin": _payable_types},
               "source_module": {"$nin": ["salary", "loan"]}}
        site_pays = await db.payments.find(spq, {"_id": 0, "amount": 1}).to_list(5000)
        s_payments = round(sum(p.get("amount", 0) for p in site_pays), 2)

        # Other Expense — from pre-computed dict (same definition as Other Expenses sidebar module)
        # Site-tagged: DK + Salary + Wallet + P2 Commission
        s_other_expense = other_expense_by_site.get(sid, 0.0)

        # Transfer net
        s_sent = round(transfer_sent_by_site.get(sid, 0), 2)
        s_recv = round(transfer_recv_by_site.get(sid, 0), 2)
        s_transfer_net = round(s_sent - s_recv, 2)

        # Receipts
        rq = {"company_id": cid, "site_id": sid, "receipt_date": {"$gte": df, "$lte": dt}}
        site_recs = await db.govt_receipts.find(rq, {"_id": 0, "gross_amount": 1, "net_amount": 1, "retention_deduction": 1}).to_list(5000)
        s_gross_recv = round(sum(r.get("gross_amount", 0) for r in site_recs), 2)
        s_cheque     = round(sum(r.get("net_amount", 0)   for r in site_recs), 2)
        s_retention  = round(s_gross_recv - s_cheque, 2)
        # Effective Revenue = Gross - Retention (Rule 3: govt deductions now in Other Cost,
        # so revenue base must be Gross-Retention to avoid double-counting)
        s_effective_revenue = round(s_gross_recv - round(
            sum(r.get("retention_deduction", 0) for r in site_recs), 2
        ), 2)
        s_govt_expense = round(govt_expense_by_site.get(sid, 0), 2)

        s_income_src = round(other_income_by_site.get(sid, 0), 2)

        # Data #5 — Total Cost = Non-Supplier Payments (Data #2) + Other Expense (Data #3)
        total_cost = round(s_payments + s_other_expense, 2)

        # Data #10 — Total Expense = Bill Value (Data #1) + Total Cost (Data #5)
        s_total_expense = round(s_bills + total_cost, 2)

        # Status formula: Use Effective Revenue (Gross-Retention) because Other Cost now
        # includes govt deductions. This keeps status mathematically identical to before.
        if s_transfer_net >= 0:
            status_val = round((s_effective_revenue + s_income_src + s_transfer_net) - s_total_expense, 2)
        else:
            status_val = round((s_effective_revenue + s_income_src) - (s_total_expense + abs(s_transfer_net)), 2)

        part_b_total_bills    += s_bills
        part_b_total_payments += s_payments
        part_b_other_cost     += s_other_expense

        site_rows.append({
            "sl_no": idx + 1,
            "site_id": sid,
            "site_name": site["name"],
            "is_office": site.get("is_office", False),
            "total_bill_value":    s_bills,
            "non_supplier_cost":   s_payments,       # Data #2: non-supplier payments only
            "other_cost":          s_other_expense,  # Data #3: from Other Expenses module definition (now incl. Govt Expense)
            "govt_expense":        s_govt_expense,   # Govt deduction component (subset of other_cost)
            "transfer_sent":       s_sent,
            "transfer_received":   s_recv,
            "transfer_net_effect": s_transfer_net,
            "total_cost":          total_cost,        # Data #5: #2 + #3
            "total_expense":       s_total_expense,   # Data #10: #1 + #5
            "gross_received":      s_gross_recv,
            "cheque_received":     s_cheque,
            "effective_revenue":   s_effective_revenue,  # Gross - Retention (for profit calc)
            "retention_money":     s_retention,
            "income_from_source":  s_income_src,
            "status_value":        status_val,
            "status":              "green" if status_val >= 0 else "red",
            "status_label":        "Surplus" if status_val >= 0 else "Deficit",
        })

    part_b_total_bills    = round(part_b_total_bills, 2)
    part_b_total_payments = round(part_b_total_payments, 2)
    part_b_other_cost     = round(part_b_other_cost, 2)  # site-level Other Expense (DK+Sal+Wallet+P2/site)

    # ── Interest cost — use ACCRUED interest due from new loan module (v2) ───
    # Fetch from loan_schedule_v2 (new module) — interest_due_final for period_end within FY
    # Interest cost — ALWAYS from sidebar Loans module (loan_schedule_v2). No old fallback.
    loan_ids_v2 = [l["id"] for l in await db.loans_v2.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1}).to_list(500)]
    total_interest_cost   = 0.0
    total_interest_paid   = 0.0
    interest_accrued_v2   = 0.0

    if loan_ids_v2:
        sched_q = {"loan_id": {"$in": loan_ids_v2}, "period_end_date": {"$gte": df, "$lte": dt}}
        int_agg = await db.loan_schedule_v2.aggregate([
            {"$match": sched_q},
            {"$group": {"_id": None, "total": {"$sum": "$interest_due_final"}, "paid": {"$sum": "$interest_paid"}}}
        ]).to_list(1)
        sm = int_agg[0] if int_agg else {}
        interest_accrued_v2  = round(sm.get("total", 0), 2)
        total_interest_paid  = round(sm.get("paid",  0), 2)
        total_interest_cost  = interest_accrued_v2

    # BG Charges — now site-tagged (in other_expense_by_site), keep for grand_totals reporting
    # total_bg_charges is used for KPI labels/display; NOT added separately to company_other_cost
    bg_expense_entries = await db.bg_expenses.find({"company_id": cid}, {"_id": 0, "amount": 1}).to_list(1000)
    total_bg_charges = round(sum(e.get("amount", 0) for e in bg_expense_entries), 2)

    # ── Company Other Expense = site-level OE + company-level items ──────────────────────
    # site-level (in part_b_other_cost): DK + Salary(allocated) + Wallet + P2 + BG + Govt Expense(TDS+GST+Other) — all site-tagged
    # company-level: Loan Interest Accrued + salary_company_level (staff with no site allocation)
    # NOTE: BG is now site-tagged → already inside part_b_other_cost, NOT added here separately
    # NOTE: Govt Expense (Rule 3) is now site-tagged → already inside part_b_other_cost
    total_p2_commission = round(sum(d.get("commission_amount", 0) for d in p2_deals_all), 2)
    company_other_cost = round(part_b_other_cost + total_interest_cost + salary_company_level, 2)

    # ── 9. Profit calculations ─────────────────────────────────────────────────────────────
    # Revenue base for profit = Effective Revenue = Gross - Retention (NOT Net)
    # because govt deductions (TDS+GST+Other) are now included in Other Cost.
    # Using Net would double-count them. Using (Gross - Retention) keeps profit identical.
    effective_revenue_all = round(gr_gross - gr_retention, 2)

    # Non-office totals for Gross Profit
    bills_excl_office      = sum(r["total_bill_value"]  for r in site_rows if not r["is_office"])
    payments_excl_office   = sum(r["non_supplier_cost"] for r in site_rows if not r["is_office"])
    other_cost_excl_office = sum(r["other_cost"]        for r in site_rows if not r["is_office"])

    gross_profit    = round(effective_revenue_all - bills_excl_office - payments_excl_office - other_cost_excl_office - total_interest_cost - salary_company_level, 2)
    gross_margin_pct= round((gross_profit / effective_revenue_all * 100) if effective_revenue_all else 0, 1)

    # Total revenue = Effective Revenue + Other Income
    total_revenue   = round(effective_revenue_all + total_other_income, 2)
    net_profit      = round(total_revenue - part_b_total_bills - part_b_total_payments - company_other_cost, 2)
    net_margin_pct  = round((net_profit / total_revenue * 100) if total_revenue else 0, 1)

    # ── 10. Bills as % of Net Receipt ─────────────────────────────────
    bills_pct_of_receipt = round((part_b_total_bills / gr_net * 100) if gr_net else 0, 1)

    # ── 11. Total Expense (from Part B + company-level) ───────────────
    # Company Total Expense = Bills + Non-Supplier Payments + Company Other Expense
    # Company Other Expense = site-level (DK+Sal+Wallet+P2) + Loan Interest + BG Charges
    total_expense = round(part_b_total_bills + part_b_total_payments + company_other_cost, 2)

    # Company-level Total Cost (Data #5 for company card) = Non-Supplier Payments + Company Other Expense
    company_total_cost = round(part_b_total_payments + company_other_cost, 2)

    # Company-level Total Expense (Data for company card) = Bills + Company Total Cost
    company_total_expense = round(part_b_total_bills + company_total_cost, 2)

    # ── 12. FD / BG / Loans ──────────────────────────────────────────
    active_fds = await db.fd_master.find(
        {"company_id": cid, "status": "ACTIVE"}, {"_id": 0, "principal_amount": 1}).to_list(500)
    fd_count      = len(active_fds)
    fd_total_val  = round(sum(f.get("principal_amount", 0) for f in active_fds), 2)

    active_bgs = await db.bg_master.find(
        {"company_id": cid, "status": "ACTIVE"}, {"_id": 0, "bg_amount": 1}).to_list(500)
    bg_count    = len(active_bgs)
    bg_total_val= round(sum(b.get("bg_amount", 0) for b in active_bgs), 2)

    # Active Loans — use canonical loans_v2 module ONLY (no fallback to legacy db.loans)
    loans_v2_cursor = await db.loans_v2.find(
        {"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "loan_name": 1, "principal_amount": 1}).to_list(500)
    all_active_loans = loans_v2_cursor
    active_loans_count = len(all_active_loans)
    total_loan_amount  = round(sum(loan.get("principal_amount", 0) for loan in all_active_loans), 2)
    loans_cursor = all_active_loans  # keep reference for drilldown

    # ── 13. Material Recent Rates (from supplier bills line items) ─────
    # ── Site name map (needed for all drilldowns below) ──────────────
    site_name_map = {s["id"]: s["name"] for s in all_sites}

    # ── Per-site receipt breakdown for drilldown ─────────────────────
    site_receipt_breakdown = {}
    for r in all_receipts:
        sid = r.get("site_id", "")
        sname = site_name_map.get(sid, sid)
        if sid not in site_receipt_breakdown:
            site_receipt_breakdown[sid] = {"site": sname, "gross": 0, "tds": 0, "gst": 0, "retention": 0, "other": 0, "net": 0}
        site_receipt_breakdown[sid]["gross"]     += r.get("gross_amount", 0)
        site_receipt_breakdown[sid]["tds"]       += r.get("tds_deduction", 0)
        site_receipt_breakdown[sid]["gst"]       += r.get("gst_deduction", 0)
        site_receipt_breakdown[sid]["retention"] += r.get("retention_deduction", 0)
        site_receipt_breakdown[sid]["other"]     += r.get("other_deduction", 0)
        site_receipt_breakdown[sid]["net"]       += r.get("net_amount", 0)
    for v in site_receipt_breakdown.values():
        for k in v:
            if k != "site":
                v[k] = round(v[k], 2)
    site_receipt_list = sorted(site_receipt_breakdown.values(), key=lambda x: -x["gross"])

    # helper — details factory
    def detail(formula, data_source, note, site_breakdown, extra_sections=None):
        return {
            "formula": formula,
            "data_source": data_source,
            "note": note,
            "site_breakdown": site_breakdown,
            "extra_sections": extra_sections or [],
        }

    # ── 13. Material Recent Rates (from supplier bills line items) ─────
    recent_rates: dict = {}
    bill_q2 = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"},
               "bill_date": {"$gte": df, "$lte": dt}}
    if active_site_ids:
        bill_q2["site_id"] = {"$in": active_site_ids}
    rate_bills = await db.bills.find(bill_q2, {"_id": 0,
        "bill_date": 1, "site_id": 1, "line_items": 1}).to_list(10000)
    for bill in sorted(rate_bills, key=lambda x: x.get("bill_date", ""), reverse=True):
        bdate = bill.get("bill_date", "")
        for li in bill.get("line_items", []):
            iid = li.get("item_id")
            if not iid or iid in recent_rates:
                continue
            recent_rates[iid] = {
                "item_id":   iid,
                "item_name": li.get("item_name", ""),
                "rate":      li.get("rate", 0),
                "unit":      li.get("unit", ""),
                "site_id":   bill.get("site_id", ""),
                "site_name": site_name_map.get(bill.get("site_id", ""), ""),
                "date":      bdate,
            }
    material_rates = sorted(recent_rates.values(), key=lambda x: x["item_name"])

    # ── BUILD KPIs (dynamic) ──────────────────────────────────────────
    kpis = []
    n = 1

    # Group 1: Revenue / Receipts
    kpis.append({"no": n, "group": "Revenue", "label": "Gross Govt Receipt", "value": gr_gross, "type": "currency", "drilldown_type": "revenue_gross",
        "details": detail("SUM(gross_amount) from Govt Receipts", "Govt Receipts module", "Total government payment received before any deductions.",
            [{"site": v["site"], "value": v["gross"]} for v in site_receipt_list])}); n += 1

    kpis.append({"no": n, "group": "Revenue", "label": "Retention Amount", "value": gr_retention, "type": "currency", "drilldown_type": "revenue_retention",
        "details": detail("SUM(retention_deduction) from Govt Receipts", "Govt Receipts module", "Amount held back by government as security/retention.",
            [{"site": v["site"], "value": v["retention"]} for v in site_receipt_list])}); n += 1

    kpis.append({"no": n, "group": "Revenue", "label": "Net Govt Receipt", "value": gr_net, "type": "currency", "drilldown_type": "revenue_net",
        "details": detail("SUM(net_amount) from Govt Receipts = Gross − TDS − GST − Retention − Other Deductions",
            "Govt Receipts module", "Actual amount received in hand after all deductions.",
            [{"site": v["site"], "value": v["net"]} for v in site_receipt_list],
            [{"title": "Deduction Breakdown", "rows": [
                {"label": "TDS Deduction",       "value": gr_tds},
                {"label": "GST Deduction",        "value": gr_gst},
                {"label": "Retention Amount",     "value": gr_retention},
                {"label": "Other Deductions",     "value": gr_other_ded},
                {"label": "Total Deductions",     "value": round(gr_tds + gr_gst + gr_retention + gr_other_ded, 2)},
            ]}])}); n += 1

    kpis.append({"no": n, "group": "Revenue", "label": "GST Deduction", "value": gr_gst, "type": "currency", "drilldown_type": "revenue_gst",
        "details": detail("SUM(gst_deduction) from Govt Receipts", "Govt Receipts module", "GST amount deducted by government at source.",
            [{"site": v["site"], "value": v["gst"]} for v in site_receipt_list])}); n += 1

    kpis.append({"no": n, "group": "Revenue", "label": "TDS Deduction", "value": gr_tds, "type": "currency", "drilldown_type": "revenue_tds",
        "details": detail("SUM(tds_deduction) from Govt Receipts", "Govt Receipts module", "Tax Deducted at Source by the government client.",
            [{"site": v["site"], "value": v["tds"]} for v in site_receipt_list])}); n += 1

    kpis.append({"no": n, "group": "Revenue", "label": "Other Deductions", "value": gr_other_ded, "type": "currency", "drilldown_type": "revenue_other_ded",
        "details": detail("SUM(other_deduction) from Govt Receipts", "Govt Receipts module", "Miscellaneous deductions not classified as TDS/GST/Retention.",
            [{"site": v["site"], "value": v["other"]} for v in site_receipt_list])}); n += 1

    # Group 2: Bills
    bills_site_bd = [{"site": r["site_name"], "value": r["total_bill_value"]} for r in sorted(site_rows, key=lambda x: -x["total_bill_value"])]
    kpis.append({"no": n, "group": "Bills", "label": "Total Supplier Bills (excl. Transfer)", "value": part_b_total_bills, "type": "currency", "drilldown_type": "supplier_aggregate",
        "details": detail("SUM(grand_total) from Bills WHERE bill_type ≠ 'site_transfer_bill'",
            "Bills module", "All supplier bills across active sites, excluding internal site-to-site transfers to prevent double counting.",
            bills_site_bd)}); n += 1

    # Group 3: Dynamic payments by party type
    pay_site_bd = [{"site": r["site_name"], "value": r["non_supplier_cost"]} for r in sorted(site_rows, key=lambda x: -x["non_supplier_cost"])]
    for pt in sorted(payments_by_type.keys()):
        pt_val = round(payments_by_type[pt], 2)
        kpis.append({"no": n, "group": "Payments", "label": f"Total Payment — {pt.title()}", "value": pt_val, "type": "currency", "drilldown_type": "payment_by_type", "drilldown_party_type": pt,
            "details": detail(f"SUM(amount) from Payments WHERE party_type = '{pt}'",
                "Payments module", f"All payments made to {pt.title()} parties across active sites.",
                pay_site_bd)}); n += 1
    kpis.append({"no": n, "group": "Payments", "label": "Total Payments (All Party Types)", "value": total_payments_all, "type": "currency", "drilldown_type": "payment_all",
        "details": detail("SUM of all party-type payment totals", "Payments module", "Grand total of all payments made to all party types.",
            pay_site_bd,
            [{"title": "By Party Type", "rows": [{"label": pt.title(), "value": round(v, 2)} for pt, v in sorted(payments_by_type.items())]}])}); n += 1

    # Group 4: Other Costs
    dk_site_bd = [{"site": r["site_name"], "value": round(sum(e.get("amount",0) for e in dk_entries if e.get("site_id")==r["site_id"]), 2)} for r in site_rows]
    kpis.append({"no": n, "group": "Cost", "label": "Daily Kharch (Total)", "value": total_daily_kharch, "type": "currency", "drilldown_type": "cost_dk",
        "details": detail("SUM(amount) from Expenses WHERE expense_type ≠ 'salary' (Daily Kharch module)",
            "Daily Kharch / Expenses module", "Day-to-day operational expenses across all active sites.",
            sorted(dk_site_bd, key=lambda x: -x["value"]))}); n += 1

    roz_site_bd = [{"site": r["site_name"], "value": round(sum(e.get("amount",0) for e in roz_entries if e.get("site_id")==r["site_id"]), 2)} for r in site_rows]
    kpis.append({"no": n, "group": "Cost", "label": "Wallet / Roznamcha Expenses", "value": total_wallet, "type": "currency", "drilldown_type": "cost_wallet",
        "details": detail("SUM(amount) from Roznamcha Expenses (wallet-based entries)",
            "Roznamcha / Wallet module", "Petty cash and wallet-based expense entries across active sites.",
            sorted(roz_site_bd, key=lambda x: -x["value"]))}); n += 1

    kpis.append({"no": n, "group": "Cost", "label": "Total Salary Paid", "value": total_salary, "type": "currency", "drilldown_type": "cost_salary",
        "details": detail("SUM(amount) from Salary Payments (all staff, all sites)",
            "Salary Payments module", "Total salary disbursements to all staff members.",
            [])}); n += 1

    # NEW KPI #13 — Total P2 Commission (company-level, not site-specific)
    p2_site_bd = []
    for sid_key in set(d.get("site_id","") for d in p2_deals_all):
        sname = next((r["site_name"] for r in site_rows if r["site_id"]==sid_key), sid_key)
        val   = round(sum(d.get("commission_amount",0) for d in p2_deals_all if d.get("site_id")==sid_key), 2)
        if val: p2_site_bd.append({"site": sname, "value": val})
    kpis.append({"no": n, "group": "Cost", "label": "Total P2 Commission", "value": total_p2_commission, "type": "currency", "drilldown_type": "cost_p2",
        "details": detail("SUM(commission_amount) from P2 Deals (all sites)",
            "P2 Module (p2_deals)", "Total commission earned/incurred across all P2 deals for the company. This is a company-level expense, not distributed to individual site cards.",
            sorted(p2_site_bd, key=lambda x: -x["value"]),
            [{"title": "Note", "rows": [{"label": "P2 Commission is company-level", "value": "Not included in site card Other Cost"}]}])}); n += 1

    # KPI #14 — Other Cost to Company (site-level + P2 commission + interest paid)
    other_cost_bd = [{"site": r["site_name"], "value": r["other_cost"]} for r in sorted(site_rows, key=lambda x: -x["other_cost"])]
    kpis.append({"no": n, "group": "Cost", "label": "Other Cost to Company", "value": company_other_cost, "type": "currency", "drilldown_type": "cost_other",
        "details": detail("Site-level Other Cost (DK+Salary+Wallet+P2+BG+Govt Expense) + Interest + Unalloc Salary",
            "Expenses + Salary + Roznamcha + P2 + Interest + Govt Receipts modules",
            "Total company other costs. Govt Expense (TDS+GST+Other deductions) is now included per Rule 3 — these are permanent govt deductions that will never come back. Retention excluded (receivable).",
            other_cost_bd,
            [{"title": "Formula Breakdown", "rows": [
                {"label": "Daily Kharch (all sites)",        "value": total_daily_kharch},
                {"label": "Salary Expense (all sites)",      "value": total_salary},
                {"label": "Wallet / Roznamcha (all sites)",  "value": total_wallet},
                {"label": "P2 Commission (company)",         "value": total_p2_commission},
                {"label": "BG Charges (all sites)",          "value": total_bg_charges},
                {"label": "Govt Expense (TDS+GST+Other)",    "value": total_govt_expense},
                {"label": "  ↳ TDS Deduction",              "value": gr_tds},
                {"label": "  ↳ GST Deduction",              "value": gr_gst},
                {"label": "  ↳ Other Deductions",           "value": gr_other_ded},
                {"label": "Interest Accrued (company)",      "value": total_interest_cost},
                {"label": "Unallocated Salary (no site)",    "value": salary_company_level},
                {"label": "= OTHER COST TO COMPANY",         "value": company_other_cost},
            ]}])}); n += 1

    kpis.append({"no": n, "group": "Cost", "label": "Total Expense (Bills + Payments + Other Cost)", "value": total_expense, "type": "currency", "drilldown_type": "cost_total_expense",
        "details": detail("Total Bills + Total Payments (All Types) + Other Cost to Company (incl. Govt Expense)",
            "Bills + Payments + Expenses + Govt Receipts modules", "Comprehensive total of all company expenditure. Govt deductions (TDS+GST+Other) included in Other Cost.",
            [{"site": r["site_name"], "value": r["total_bill_value"] + r["non_supplier_cost"] + r["other_cost"]} for r in sorted(site_rows, key=lambda x: -(x["total_bill_value"]+x["non_supplier_cost"]+x["other_cost"]))],
            [{"title": "Formula Breakdown", "rows": [
                {"label": "Total Supplier Bills",            "value": part_b_total_bills},
                {"label": "Total Payments (All Types)",      "value": total_payments_all},
                {"label": "Other Cost to Company",           "value": company_other_cost},
                {"label": "  ↳ incl. Govt Expense (TDS+GST+Other)", "value": total_govt_expense},
                {"label": "= TOTAL EXPENSE",                 "value": total_expense},
            ]}])}); n += 1

    # Group 5: Profit
    profit_bd_excl = [{"site": r["site_name"], "value": r["effective_revenue"] - r["total_bill_value"] - r["non_supplier_cost"] - r["other_cost"]}
                      for r in sorted(site_rows, key=lambda x: -(x["effective_revenue"]-x["total_bill_value"]-x["non_supplier_cost"]-x["other_cost"])) if not r["is_office"]]
    kpis.append({"no": n, "group": "Profit", "label": "Gross Profit (Office Excluded)", "value": gross_profit, "type": "currency", "drilldown_type": "profit_gross",
        "details": detail("Effective Revenue (Gross − Retention) − Bills − Payments − Other Cost (incl. Govt Expense) − Interest − Unalloc Salary",
            "Govt Receipts + Bills + Payments + Expenses + P2 + Loan Module", "Profitability of field operations. Office site costs excluded. Govt deductions (TDS+GST+Other) are in Other Cost; Revenue adjusted to Gross−Retention to avoid double-counting.",
            profit_bd_excl,
            [{"title": "Formula Components", "rows": [
                {"label": "Gross Govt Receipt",                        "value": gr_gross},
                {"label": "− Retention (receivable, not expense)",     "value": -gr_retention},
                {"label": "= Effective Revenue (Gross − Retention)",   "value": effective_revenue_all},
                {"label": "− Bills (excl. office site)",               "value": -round(bills_excl_office,2)},
                {"label": "− Payments (excl. office site)",            "value": -round(payments_excl_office,2)},
                {"label": "− Other Cost (excl. office, incl. Govt Exp)","value": -round(other_cost_excl_office,2)},
                {"label": "  ↳ of which Govt Expense (TDS+GST+Other)","value": total_govt_expense},
                {"label": "− Interest Accrued (Loan Module)",          "value": -total_interest_cost},
                {"label": "− Unallocated Salary (no site)",            "value": -salary_company_level},
                {"label": "= GROSS PROFIT",                            "value": gross_profit},
            ]}])}); n += 1

    kpis.append({"no": n, "group": "Profit", "label": "Gross Margin %", "value": gross_margin_pct, "type": "percent", "drilldown_type": "profit_gross_pct",
        "details": detail("Gross Profit ÷ Effective Revenue × 100",
            "Derived from Gross Profit and Effective Revenue (Gross − Retention)", "Percentage of effective revenue retained as gross profit after all field costs including govt deductions.",
            [],
            [{"title": "Calculation", "rows": [
                {"label": "Gross Profit",        "value": gross_profit},
                {"label": "Effective Revenue",   "value": effective_revenue_all},
                {"label": "= Gross Margin %",    "value": f"{gross_margin_pct}%"},
            ]}])}); n += 1

    profit_bd_incl = [{"site": r["site_name"], "value": r["effective_revenue"] + r.get("income_from_source",0) - r["total_bill_value"] - r["non_supplier_cost"] - r["other_cost"]}
                      for r in sorted(site_rows, key=lambda x: -(x["effective_revenue"]+x.get("income_from_source",0)-x["total_bill_value"]-x["non_supplier_cost"]-x["other_cost"]))]
    kpis.append({"no": n, "group": "Profit", "label": "Net Profit (All Income − All Cost)", "value": net_profit, "type": "currency", "drilldown_type": "profit_net",
        "details": detail("(Effective Revenue + Other Income) − Bills − Payments − Other Cost to Company (incl. Govt Expense + Interest)",
            "All modules", "True net profitability. Revenue = Gross − Retention. Costs include Govt Deductions, P2, Interest, Office.",
            profit_bd_incl,
            [{"title": "Formula Components", "rows": [
                {"label": "Effective Revenue (Gross − Retention)",    "value": effective_revenue_all},
                {"label": "+ Other Income (all sources)",             "value": total_other_income},
                {"label": "= Total Revenue",                          "value": total_revenue},
                {"label": "− Total Bills (incl. office)",             "value": -part_b_total_bills},
                {"label": "− Total Payments (incl. office)",          "value": -part_b_total_payments},
                {"label": "− Other Cost (DK+Wallet+Salary+Govt Exp)","value": -part_b_other_cost},
                {"label": "  ↳ of which Govt Expense (TDS+GST+Other)","value": total_govt_expense},
                {"label": "− Interest Accrued (Loan Module)",         "value": -total_interest_cost},
                {"label": "− Unallocated Salary",                     "value": -salary_company_level},
                {"label": "= NET PROFIT",                             "value": net_profit},
            ]}])}); n += 1

    kpis.append({"no": n, "group": "Profit", "label": "Net Margin %", "value": net_margin_pct, "type": "percent", "drilldown_type": "profit_net_pct",
        "details": detail("Net Profit ÷ Total Revenue × 100",
            "Derived from Net Profit and Total Revenue (Effective Revenue + Other Income)", "Percentage of total revenue retained after all costs including govt deductions, office overhead, P2 and interest.",
            [],
            [{"title": "Calculation", "rows": [
                {"label": "Net Profit",       "value": net_profit},
                {"label": "Total Revenue",    "value": total_revenue},
                {"label": "  (Effective Revenue + Other Income)", "value": ""},
                {"label": "= Net Margin %",   "value": f"{net_margin_pct}%"},
            ]}])}); n += 1

    # Group 6: Dynamic dues by party type
    for pt in sorted(dues_by_type.keys()):
        kpis.append({"no": n, "group": "Dues", "label": f"Dues — {pt.title()}", "value": dues_by_type[pt], "type": "currency", "drilldown_type": "dues_by_type", "drilldown_party_type": pt,
            "details": detail(f"SUM(bills_to_{pt}) − SUM(payments_to_{pt}) WHERE outstanding > 0",
                f"Bills + Payments modules (party_type = '{pt}')", f"Outstanding unpaid amount owed to {pt.title()} parties.",
                [])}); n += 1
    kpis.append({"no": n, "group": "Dues", "label": "Total Dues (All Party Types)", "value": total_dues_all, "type": "currency",
        "drilldown_type": "total_party_dues",
        "details": detail("SUM of all party-type dues", "Bills + Payments modules",
            "Total outstanding dues across all party types — the company's total payable position.",
            [],
            [{"title": "By Party Type", "rows": [{"label": pt.title(), "value": v} for pt, v in sorted(dues_by_type.items())]}])}); n += 1

    # Group 7: Salary
    kpis.append({"no": n, "group": "Salary", "label": "Total Salary Paid (All Staff)", "value": total_salary, "type": "currency", "drilldown_type": "salary_all",
        "details": detail("SUM(amount) from Salary Payments across all staff and all sites",
            "Salary Payments module", "Total salary disbursed to all employees during the period.",
            [])}); n += 1

    # Group 8: Analysis
    kpis.append({"no": n, "group": "Analysis", "label": "Bills as % of Net Receipt", "value": bills_pct_of_receipt, "type": "percent", "drilldown_type": "analysis_bill_pct",
        "details": detail("(Total Supplier Bills ÷ Net Receipt) × 100",
            "Bills + Govt Receipts modules", "Indicates what proportion of received money was spent on supplier bills. >100% means bills exceed receipts.",
            bills_site_bd,
            [{"title": "Calculation", "rows": [
                {"label": "Total Supplier Bills", "value": part_b_total_bills},
                {"label": "Net Receipt",          "value": gr_net},
                {"label": "= Bills as % of Receipt", "value": f"{bills_pct_of_receipt}%"},
            ]}])}); n += 1

    # Group 9: FD / BG / Loans
    kpis.append({"no": n, "group": "Finance", "label": f"Active Fixed Deposits ({fd_count} FDs)", "value": fd_total_val, "type": "currency", "drilldown_type": "finance_fd",
        "details": detail("COUNT + SUM(principal_amount) from FD Master WHERE status = 'ACTIVE'",
            "Fixed Deposit module", f"Company has {fd_count} active Fixed Deposit(s) with a total locked principal.",
            [],
            [{"title": f"{fd_count} Active FD(s)", "rows": [{"label": f"FD #{i+1}", "value": f.get("principal_amount",0)} for i, f in enumerate(active_fds)]}])}); n += 1

    kpis.append({"no": n, "group": "Finance", "label": f"Active Bank Guarantees ({bg_count} BGs)", "value": bg_total_val, "type": "currency", "drilldown_type": "finance_bg",
        "details": detail("COUNT + SUM(bg_amount) from BG Master WHERE status = 'ACTIVE'",
            "Bank Guarantee module", f"Company has {bg_count} active Bank Guarantee(s) issued.",
            [],
            [{"title": f"{bg_count} Active BG(s)", "rows": [{"label": f"BG #{i+1}", "value": b.get("bg_amount",0)} for i, b in enumerate(active_bgs)]}])}); n += 1

    kpis.append({"no": n, "group": "Finance", "label": f"Active Loans ({active_loans_count} Loans)", "value": total_loan_amount, "type": "currency", "drilldown_type": "loan_aggregate",
        "details": detail("COUNT + SUM(principal_amount) from Loans WHERE status ≠ 'closed'",
            "Loans module", f"Company has {active_loans_count} active loan(s) with total principal amount.",
            [],
            [{"title": f"{active_loans_count} Active Loan(s)", "rows": [{"label": f"Loan #{i+1}", "value": loan_item.get("principal_amount",0)} for i, loan_item in enumerate(loans_cursor)]}])}); n += 1

    kpis.append({"no": n, "group": "Finance", "label": "Interest Expense (Accrued — Loan Module)", "value": total_interest_cost, "type": "currency", "drilldown_type": "finance_interest",
        "details": detail("SUM(interest_due_final) from loan_schedule_v2 WHERE period_end within date range (accrual basis)",
            "Loan Module v2 (loan_schedule_v2)", "Total interest accrued on all active loans during the period. Uses accrual basis (interest due, not just paid). Included in Total Other Cost and Gross/Net Profit calculations.",
            [])}); n += 1

    # Group 10: Other Income
    kpis.append({"no": n, "group": "Income", "label": "Total Income from Other Source", "value": total_other_income, "type": "currency", "drilldown_type": "income_total",
        "details": detail("SUM(total_amount) from Other Income module",
            "Income from Other Source module", "Non-government income such as FD interest, rental, consultancy etc. Internal site-transfer entries excluded.",
            [{"site": r["site_name"], "value": r["income_from_source"]} for r in sorted(site_rows, key=lambda x: -x["income_from_source"])],
            [{"title": "By Income Source", "rows": [{"label": src, "value": round(v,2)} for src, v in sorted(other_income_by_source.items(), key=lambda x: -x[1])]}])}); n += 1
    for src in sorted(other_income_by_source.keys()):
        kpis.append({"no": n, "group": "Income", "label": f"Other Income — {src}", "value": round(other_income_by_source[src], 2), "type": "currency", "drilldown_type": "income_by_source", "drilldown_source_key": src,
            "details": detail(f"SUM(total_amount) from Other Income WHERE income_source = '{src}'",
                "Income from Other Source module", f"Total income received from source: {src}.",
                [])}); n += 1

    # Group 11: Material Recent Rates (click-to-view)
    kpis.append({"no": n, "group": "Materials", "label": f"Material Recent Rates ({len(material_rates)} items)", "value": len(material_rates), "type": "number", "drilldown_type": "material_rates",
        "details": detail(f"Most recent purchase rate per item from supplier bills across all active sites",
            "Bills module (line_items)", "Shows the latest purchase rate for each material. If same item is bought on different dates across sites, only the most recent is shown.",
            [],
            [{"title": "Recent Material Rates", "rows": [{"label": f"{m['item_name']} ({m['unit']}) — {m['site_name']} [{m['date']}]", "value": m["rate"]} for m in material_rates]}])}); n += 1

    # KPI #34 — Supplier Aggregate Report
    sup_count = await db.parties.count_documents({"company_id": cid, "party_type": {"$in": _payable_types}, "status": "active"})
    kpis.append({"no": n, "group": "Suppliers", "label": f"Concurrent Supplier Report ({sup_count} suppliers)", "value": sup_count, "type": "number", "drilldown_type": "supplier_aggregate",
        "details": detail("Site-wise Bills vs Payments per supplier — click to view full report",
            "Bills + Payments modules (party_type = supplier)", "Shows each supplier's total bills, payments, outstanding due or advance for every active site. Supplier subtotals and grand total included.",
            [{"site": r["site_name"], "value": r["total_bill_value"]} for r in sorted(site_rows, key=lambda x: -x["total_bill_value"])],
            [{"title": "How to Read", "rows": [
                {"label": "Status = Payment − Bill", "value": ""},
                {"label": "Status < 0 → DUE",        "value": ""},
                {"label": "Status > 0 → ADVANCE",     "value": ""},
                {"label": "Status = 0 → SETTLED",     "value": ""},
            ]}])}); n += 1

    # KPI #35 — Individual Aggregate (all party types EXCEPT supplier + salary staff)
    all_party_count = await db.parties.count_documents({"company_id": cid, "status": "active", "party_type": {"$nin": _payable_types}})
    all_pt = await db.parties.distinct("party_type", {"company_id": cid, "status": "active", "party_type": {"$nin": _payable_types}})
    sal_staff_count = await db.salary_staff.count_documents({"company_id": cid})
    kpis.append({"no": n, "group": "Parties", "label": f"Concurrent Party (Except Suppliers) ({all_party_count} parties + {sal_staff_count} staff)", "value": all_party_count + sal_staff_count, "type": "number", "drilldown_type": "party_individual_aggregate",
        "details": detail("Party Type → Individual → Site-wise Bills vs Payments (excludes suppliers; includes salary staff)",
            "Bills + Payments + Salary modules (all party types except supplier)", "All individual parties (lender, staff, contractor etc.) with bills, payments and salary staff with due vs paid salary.",
            [],
            [{"title": "Party Types Included", "rows": [{"label": pt.title(), "value": 0} for pt in sorted(all_pt)] + [{"label": "Staff (Salary)", "value": sal_staff_count}]}])}); n += 1

    # KPI #36 — Concurrent Supplier
    kpis.append({"no": n, "group": "Suppliers", "label": "Concurrent Site Report (Site-wise)", "value": 0, "type": "number", "drilldown_type": "concurrent_suppliers",
        "details": detail("Select sites → See all suppliers active on those sites with bill/payment/status",
            "Bills + Payments modules (supplier party type)", "Site-filter driven supplier view. Select one/multiple/all sites to see which suppliers worked there and their outstanding status.",
            [{"site": r["site_name"], "value": r["total_bill_value"]} for r in sorted(site_rows, key=lambda x: -x["total_bill_value"])],
            [{"title": "How to Use", "rows": [{"label": "Select site(s) in the report", "value": ""}, {"label": "Grand total shows at top", "value": ""}]}])}); n += 1

    # KPI #37 — Concurrent Party
    kpis.append({"no": n, "group": "Parties", "label": "Concurrent Party Report (Site-wise)", "value": 0, "type": "number", "drilldown_type": "concurrent_parties",
        "details": detail("Select sites → See all parties (all types) active on those sites with bill/payment/status",
            "Bills + Payments modules (all party types)", "Site-filter driven all-party view. Select one/multiple/all sites to see who worked there and their outstanding status.",
            [],
            [{"title": "How to Use", "rows": [{"label": "Select site(s) in the report", "value": ""}, {"label": "Party type shown as sub-label", "value": ""}]}])}); n += 1

    # ── KPI #40 — Loan Aggregate Report ──────────────────────────────────────
    active_loans_v2 = await db.loans_v2.find(
        {"company_id": cid, "status": "active"},
        {"_id": 0}
    ).to_list(500)

    # Enrich each loan with schedule summary
    loan_summaries = []
    bank_ids_loan   = {l["lender_bank_id"]  for l in active_loans_v2 if l.get("lender_bank_id")}
    party_ids_loan  = {l["lender_party_id"] for l in active_loans_v2 if l.get("lender_party_id")}
    bank_name_map2  = {b["id"]: b["name"] for b in await db.bank_accounts.find({"id": {"$in": list(bank_ids_loan)}},  {"_id":0,"id":1,"name":1}).to_list(100)} if bank_ids_loan  else {}
    party_name_map2 = {p["id"]: p["name"] for p in await db.parties.find(     {"id": {"$in": list(party_ids_loan)}}, {"_id":0,"id":1,"name":1}).to_list(100)} if party_ids_loan else {}

    for loan in active_loans_v2:
        lid = loan["id"]
        lt  = loan.get("lender_type", "PARTY")
        lender_disp = (bank_name_map2.get(loan.get("lender_bank_id",""), "Unknown Bank") if lt == "BANK"
                       else party_name_map2.get(loan.get("lender_party_id",""), loan.get("lender_name","Unknown")))

        sched_sum = await db.loan_schedule_v2.aggregate([
            {"$match": {"loan_id": lid}},
            {"$group": {
                "_id": None,
                "total_accrued":  {"$sum": "$interest_due_final"},
                "total_paid":     {"$sum": "$interest_paid"},
                "due_unpaid":     {"$sum": {"$cond": [{"$in": ["$status",["DUE","PARTIAL"]]},
                                             {"$subtract": ["$interest_due_final","$interest_paid"]}, 0]}},
                "periods_due":    {"$sum": {"$cond": [{"$in": ["$status",["DUE","PARTIAL"]]}, 1, 0]}},
                "periods_total":  {"$sum": 1},
            }}
        ]).to_list(1)
        sm = sched_sum[0] if sched_sum else {}

        disb_agg = await db.loan_disbursements_v2.aggregate([
            {"$match": {"loan_id": lid}},
            {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
        ]).to_list(1)
        pay_agg = await db.loan_payments_v2.aggregate([
            {"$match": {"loan_id": lid}},
            {"$group": {"_id": None, "total": {"$sum": "$amount_total"}, "prin": {"$sum": "$allocation_principal"}}}
        ]).to_list(1)
        disb_total = round((disb_agg[0]["total"] if disb_agg else 0) or loan.get("principal_amount", 0), 2)
        pay_total  = round(pay_agg[0]["total"] if pay_agg else 0, 2)
        prin_repaid = round(pay_agg[0]["prin"]  if pay_agg else 0, 2)

        today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        # Next due date from schedule
        nxt = await db.loan_schedule_v2.find_one(
            {"loan_id": lid, "status": {"$in": ["DUE","UPCOMING"]}, "due_date": {"$gte": today_str}},
            {"_id": 0, "due_date": 1, "interest_due_final": 1},
            sort=[("due_date", 1)]
        )

        loan_summaries.append({
            "loan_id":            lid,
            "loan_no":            loan.get("loan_no",""),
            "loan_name":          loan.get("loan_name",""),
            "lender_name":        lender_disp,
            "lender_type":        lt,
            "start_date":         loan.get("start_date",""),
            "principal_amount":   loan.get("principal_amount", 0),
            "interest_rate":      loan.get("interest_rate", 0),
            "interest_frequency": loan.get("interest_frequency","MONTHLY"),
            "day_count_convention": loan.get("day_count_convention","ACTUAL/365"),
            "tenure_months":      loan.get("tenure_months"),
            "repayment_type":     loan.get("repayment_type","INTEREST_ONLY"),
            "principal_disbursed":  disb_total,
            "principal_outstanding": round(max(0, disb_total - prin_repaid), 2),
            "principal_repaid":     prin_repaid,
            "total_interest_accrued": round(sm.get("total_accrued",0), 2),
            "interest_due_unpaid":    round(sm.get("due_unpaid",0), 2),
            "interest_paid_total":    round(sm.get("total_paid",0), 2),
            "payments_made_total":    pay_total,
            "periods_due":            sm.get("periods_due", 0),
            "periods_total":          sm.get("periods_total", 0),
            "next_due_date":          nxt["due_date"] if nxt else None,
            "next_due_amount":        nxt["interest_due_final"] if nxt else 0,
            "status":                 loan.get("status","active"),
            "notes":                  loan.get("notes",""),
        })

    total_outstanding_all = sum(l["principal_outstanding"] for l in loan_summaries)
    total_int_due_all     = sum(l["interest_due_unpaid"]   for l in loan_summaries)

    kpis.append({"no": n, "group": "Loans", "label": f"Loan Aggregate Report ({len(loan_summaries)} active loans)", "value": len(loan_summaries), "type": "number", "drilldown_type": "loan_aggregate",
        "details": detail(f"All active loans from Loan Module — principal, interest schedule, outstanding, next due",
            "Loan Module v2 (loans_v2 + loan_schedule_v2)", f"{len(loan_summaries)} active loan(s). Total outstanding principal: ₹{total_outstanding_all:,.0f}. Total interest due unpaid: ₹{total_int_due_all:,.0f}.",
            [],
            [{"title": "Summary", "rows": [
                {"label": "Active Loans",             "value": len(loan_summaries)},
                {"label": "Total Principal Outstanding","value": total_outstanding_all},
                {"label": "Total Interest Due Unpaid", "value": total_int_due_all},
            ]}]),
        "loan_summaries": loan_summaries}); n += 1

    # ── KPI #41 — Aggregate All Expense ──────────────────────────────────────
    # Components (already computed above):
    # 2. total bills excl transfer = part_b_total_bills
    # 3. total payments all        = total_payments_all
    # 4. P2 commission             = total_p2_commission
    # 3. NON-SUPPLIER payments only (supplier bills already counted in #2)
    payments_non_supplier = round(sum(v for pt, v in payments_by_type.items() if pt != "supplier"), 2)
    supplier_payments_excl = round(payments_by_type.get("supplier", 0), 2)

    # 4. p2_commission, 5. interest_cost, 6. dk, 7. wallet, 8. salary, 9. govt_expense — already computed
    # CORRECT formula: bills + non-supplier pays + p2 + interest + dk + wallet + salary + govt_expense
    agg_expense_total = round(
        part_b_total_bills + payments_non_supplier + total_p2_commission +
        total_interest_cost + total_daily_kharch + total_wallet + total_salary + total_govt_expense, 2
    )
    expense_breakdown = {
        "total":                    agg_expense_total,
        "bills":                    round(part_b_total_bills, 2),
        "payments_non_supplier":    payments_non_supplier,
        "supplier_payments_excl":   supplier_payments_excl,   # info only, not in total
        "p2_commission":            round(total_p2_commission, 2),
        "interest":                 round(total_interest_cost, 2),
        "daily_kharch":             round(total_daily_kharch, 2),
        "wallet":                   round(total_wallet, 2),
        "salary":                   round(total_salary, 2),
        "govt_expense":             total_govt_expense,
        "govt_expense_tds":         gr_tds,
        "govt_expense_gst":         gr_gst,
        "govt_expense_other":       gr_other_ded,
        "period":                   {"from": df, "to": dt},
    }
    kpis.append({"no": n, "group": "Expense", "label": "Aggregate All Expense Report", "value": agg_expense_total, "type": "currency", "drilldown_type": "expense_aggregate",
        "details": detail(
            "Bills + Non-Supplier Payments + P2 + Interest + DK + Wallet + Salary + Govt Expense (TDS+GST+Other)",
            "Bills + Payments(non-supplier) + P2 + Loans + Expenses + Roznamcha + Salary + Govt Receipts modules",
            "Total company expense. Govt deductions (TDS+GST+Other from gross receipts) included as 'Govt Expense' — money that never comes back. Retention excluded (receivable). Supplier payments excluded (already in Bills).",
            [{"site": r["site_name"], "value": r["total_bill_value"]+r["non_supplier_cost"]+r["other_cost"]} for r in sorted(site_rows, key=lambda x: -(x["total_bill_value"]+x["non_supplier_cost"]+x["other_cost"]))],
            [{"title": "Expense Breakdown (No Double Count)", "rows": [
                {"label": "2. Bills (excl. site-to-site transfer)", "value": round(part_b_total_bills, 2)},
                {"label": "3. Payments — Non-Supplier only",        "value": payments_non_supplier},
                {"label": "4. P2 Commission (active deals)",        "value": round(total_p2_commission, 2)},
                {"label": "5. Interest Accrued (loan module)",      "value": round(total_interest_cost, 2)},
                {"label": "6. Daily Kharch",                        "value": round(total_daily_kharch, 2)},
                {"label": "7. Wallet / Roznamcha",                  "value": round(total_wallet, 2)},
                {"label": "8. Salary Expense",                      "value": round(total_salary, 2)},
                {"label": "9. Govt Expense (TDS+GST+Other)",        "value": total_govt_expense},
                {"label": "   ↳ TDS Deduction",                    "value": gr_tds},
                {"label": "   ↳ GST Deduction",                    "value": gr_gst},
                {"label": "   ↳ Other Deductions",                 "value": gr_other_ded},
                {"label": "= 1. TOTAL EXPENSE",                     "value": agg_expense_total},
                {"label": "--- Excluded ---",                        "value": ""},
                {"label": "Supplier Payments (already in Bills)",    "value": supplier_payments_excl},
                {"label": "Retention (receivable, will come back)",  "value": gr_retention},
            ]}]),
        "expense_breakdown": expense_breakdown}); n += 1


    # ── Grand totals ─────────────────────────────────────────────────
    # P2 net receivables (pending_amount = net_receivable - received so far)
    p2_deals_all_rec = await db.p2_deals.find(
        {"company_id": cid}, {"_id": 0, "pending_amount": 1}).to_list(5000)
    p2_receivables = round(sum(d.get("pending_amount", 0) for d in p2_deals_all_rec), 2)

    grand = {
        "total_bill_value":      sum(r["total_bill_value"]   for r in site_rows),
        "non_supplier_cost":     sum(r["non_supplier_cost"]  for r in site_rows),  # Data #2
        "other_cost":            company_other_cost,   # Data #3: FULL = site OE + Interest + BG (matches Other Expenses sidebar)
        "other_cost_site_only":  sum(r["other_cost"]   for r in site_rows),  # site-tagged portion only
        "transfer_sent":         sum(r["transfer_sent"]      for r in site_rows),
        "transfer_received":     sum(r["transfer_received"]  for r in site_rows),
        "transfer_net_effect":   sum(r["transfer_net_effect"]for r in site_rows),
        "total_cost":            company_total_cost,           # Data #5: Non-SupPmt + CompanyOtherExp
        "total_expense":         company_total_expense,        # Data for company card = Bills + Total Cost
        "gross_received":        sum(r["gross_received"]     for r in site_rows),
        "cheque_received":       sum(r["cheque_received"]    for r in site_rows),
        "retention_money":       sum(r["retention_money"]    for r in site_rows),
        "income_from_source":    sum(r["income_from_source"] for r in site_rows),
        # Company-level fields
        "p2_receivables":        p2_receivables,
        "bg_amount":             bg_total_val,
        "total_loan_amount":     total_loan_amount,
        "total_interest_paid":   total_interest_paid,
        "total_interest_accrued": total_interest_cost,
        "total_bg_charges":      total_bg_charges,
        "total_other_income":    total_other_income,
        "total_revenue":         total_revenue,
        "net_govt_receipt":      gr_net,
        "company_other_cost":    company_other_cost,
        "total_expense_kpi":     total_expense,   # KPI #15 (bills + non-sup pmts + company other cost)
        "net_profit":            net_profit,
        "gross_profit":          gross_profit,
        "p2_commission":         total_p2_commission,
    }

    result = {
        "report_name": "Company Analysis — KPIs + Site Summary",
        "period": {"from": df, "to": dt},
        "site_count": len(site_rows),
        "kpis": kpis,
        "site_table": site_rows,
        "grand_totals": grand,
        "material_rates": material_rates,
    }
    
    # ── B2-B SHADOW: Canonical parity check (CANON_PAYABLES_V1) ─────
    _canon_state = flag_state("CANON_PAYABLES_V1")
    if _canon_state in ("SHADOW", "CANARY", "ENABLED"):
        try:
            from canonical.payables_v1 import run_parity_check_v1
            parity = await run_parity_check_v1(cid, grand, df, dt)
            if parity["summary"]["fail"] > 0:
                _canon_logger.warning(
                    "CANON_PAYABLES_V1 PARITY FAIL company=%s diffs=%s",
                    cid, [c for c in parity["comparisons"] if c["status"] == "FAIL"]
                )
            else:
                _canon_logger.info(
                    "CANON_PAYABLES_V1 PARITY OK company=%s pass=%d drift=%d",
                    cid, parity["summary"]["pass"], parity["summary"]["known_drift"]
                )
            result["_canonical_parity"] = parity
        except Exception as _ce:
            _canon_logger.error("CANON_PAYABLES_V1 shadow error: %s", _ce)
    # ── End B2-B SHADOW ───────────────────────────────────────────────

    # Cache for 3 minutes (180 seconds)
    await report_cache.set(ck, result, ttl=180)
    return result


# ── Part B Drilldown Endpoint ─────────────────────────────────────────────────
@router.get("/company/partb-drilldown")
async def partb_drilldown(
    site_id: Optional[str] = None,   # None = company-level
    field: str = "bill_value",       # which data point to drill into
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Deep drilldown for any data point in Part B (site cards & company card)."""
    # Strict field enum validation
    ALLOWED_FIELDS = {
        "bill_value", "non_supplier_cost", "other_cost", "transfer_net",
        "total_cost", "gross_received", "cheque_received", "income_from_source",
        "total_expense", "retention_money", "p2_receivables", "bg_amount",
        "interest_accrued",
    }
    if field not in ALLOWED_FIELDS:
        return {"error": f"Invalid drilldown field: '{field}'. Allowed: {sorted(ALLOWED_FIELDS)}", "rows": [], "count": 0}

    cid = user["company_id"]

    # Date range — default to current FY
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = date_from or fy_start
    dt = date_to   or now.strftime("%Y-%m-%d")

    # Resolve site
    if site_id:
        target_sites = [site_id]
        site_doc = await db.sites.find_one({"company_id": cid, "id": site_id}, {"_id": 0, "name": 1, "is_office": 1})
        site_name = site_doc["name"] if site_doc else site_id
    else:
        site_docs = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1}).to_list(100)
        target_sites = [s["id"] for s in site_docs]
        site_name = "All Sites"

    # Party name map
    all_party_ids_q = set()
    party_map = {}

    async def get_party_names(ids):
        if not ids:
            return {}
        docs = await db.parties.find({"id": {"$in": list(ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
        return {d["id"]: d["name"] for d in docs}

    rows = []
    meta = {"field": field, "site_name": site_name, "period": {"from": df, "to": dt}}

    # FIX C001: Dynamic payable types
    _payable_types = await get_payable_party_types(cid)

    if field == "bill_value":
        # ── SUPPLIER AGGREGATE VIEW ──────────────────────────────────────
        # Group by supplier: show total bill value per supplier + bill count + sites covered
        bills = await db.bills.find(
            {"company_id": cid, "site_id": {"$in": target_sites},
             "bill_type": {"$ne": "site_transfer_bill"},
             "bill_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "bill_no": 1, "bill_date": 1, "party_id": 1,
             "grand_total": 1, "total_amount": 1, "site_id": 1, "checked_status": 1}
        ).sort("bill_date", -1).to_list(5000)

        site_map = {s["id"]: s["name"] for s in
                    await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
        party_ids = {b["party_id"] for b in bills if b.get("party_id")}
        party_map = await get_party_names(party_ids)

        # Aggregate by supplier
        from collections import defaultdict
        supplier_agg: dict = {}   # party_id → {name, total, count, sites, last_bill}
        for b in bills:
            pid = b.get("party_id", "")
            amt = b.get("grand_total") or b.get("total_amount", 0)
            sname = site_map.get(b.get("site_id", ""), "—")
            if pid not in supplier_agg:
                supplier_agg[pid] = {
                    "supplier": party_map.get(pid, "Unknown"),
                    "bill_count": 0,
                    "total_value": 0.0,
                    "sites": set(),
                    "last_bill": b.get("bill_date", ""),
                    "unchecked": 0,
                }
            supplier_agg[pid]["bill_count"] += 1
            supplier_agg[pid]["total_value"] += amt
            supplier_agg[pid]["sites"].add(sname)
            if b.get("checked_status") == "unchecked":
                supplier_agg[pid]["unchecked"] += 1
            if b.get("bill_date", "") > supplier_agg[pid]["last_bill"]:
                supplier_agg[pid]["last_bill"] = b.get("bill_date", "")

        rows = sorted([{
            "supplier": v["supplier"],
            "bill_count": v["bill_count"],
            "total_value": round(v["total_value"], 2),
            "sites": ", ".join(sorted(v["sites"])),
            "last_bill": v["last_bill"],
            "unchecked": v["unchecked"],
        } for v in supplier_agg.values()], key=lambda x: -x["total_value"])

        grand_total = round(sum(r["total_value"] for r in rows), 2)
        meta["label"] = "Bill Value — Supplier-wise Aggregate"
        meta["formula"] = (
            f"GROUP BY supplier: SUM(bills.grand_total) WHERE bill_type ≠ site_transfer_bill"
            f" AND site IN [{site_name}] AND date {df} → {dt}"
        )
        meta["total"] = grand_total
        meta["columns"] = ["supplier", "bill_count", "total_value", "sites", "last_bill", "unchecked"]

    elif field == "non_supplier_cost":
        # ── PARTY AGGREGATE VIEW — group by party, show total payment per party ──
        pays = await db.payments.find(
            {"company_id": cid, "site_id": {"$in": target_sites},
             "payment_date": {"$gte": df, "$lte": dt},
             "party_type": {"$nin": _payable_types}},
            {"_id": 0, "payment_no": 1, "payment_date": 1, "party_id": 1, "amount": 1,
             "party_type": 1, "site_id": 1, "payment_mode": 1}
        ).sort("payment_date", -1).to_list(5000)
        party_ids = {p["party_id"] for p in pays if p.get("party_id")}
        party_map2 = await get_party_names(party_ids)
        site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}

        # Aggregate by party
        party_agg: dict = {}
        for p in pays:
            pid = p.get("party_id", "")
            ptype = p.get("party_type", "other").replace("_", " ").title()
            key = pid or ptype
            if key not in party_agg:
                party_agg[key] = {
                    "party": party_map2.get(pid, ptype),
                    "type": ptype,
                    "payment_count": 0,
                    "total_paid": 0.0,
                    "sites": set(),
                    "last_payment": "",
                }
            party_agg[key]["payment_count"] += 1
            party_agg[key]["total_paid"] += p.get("amount", 0)
            party_agg[key]["sites"].add(site_map.get(p.get("site_id", ""), "—"))
            if p.get("payment_date", "") > party_agg[key]["last_payment"]:
                party_agg[key]["last_payment"] = p.get("payment_date", "")

        rows = sorted([{
            "party": v["party"],
            "type": v["type"],
            "payment_count": v["payment_count"],
            "total_paid": round(v["total_paid"], 2),
            "sites": ", ".join(sorted(v["sites"])),
            "last_payment": v["last_payment"],
        } for v in party_agg.values()], key=lambda x: -x["total_paid"])

        meta["label"] = "Non-Supplier Payments — Party-wise Aggregate (Suppliers excluded)"
        meta["formula"] = (
            "GROUP BY party: SUM(payments.amount) WHERE party_type ≠ supplier\n"
            "Suppliers excluded — they are covered by Bill Value"
        )
        meta["total"] = round(sum(r["total_paid"] for r in rows), 2)
        meta["columns"] = ["party", "type", "payment_count", "total_paid", "sites", "last_payment"]

    elif field == "other_cost":
        # ── CATEGORY-WISE AGGREGATE — matches Other Expenses sidebar ────────────
        site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}

        # DK + Salary expenses by category/type
        exps = await db.expenses.find(
            {"company_id": cid, "site_id": {"$in": target_sites},
             "expense_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "amount": 1, "category": 1, "expense_type": 1, "site_id": 1, "description": 1}
        ).to_list(5000)

        # Wallet/Roznamcha — date-filtered
        roz = await db.roznamcha_expenses.find(
            {"company_id": cid, "site_id": {"$in": target_sites}},
            {"_id": 0, "expense_date": 1, "entry_date": 1, "amount": 1, "category": 1, "site_id": 1}
        ).to_list(5000)
        roz = [r for r in roz
               if df <= (r.get("entry_date") or r.get("expense_date") or "") <= dt]

        # P2 Commission
        p2_comm = await db.p2_deals.find(
            {"company_id": cid, "site_id": {"$in": target_sites}},
            {"_id": 0, "commission_amount": 1, "site_id": 1, "party_name": 1}
        ).to_list(1000)

        # Aggregate by category/source
        cat_agg: dict = {}

        def add_cat(source, cat, amt, sid):
            key = f"{source}::{cat}"
            if key not in cat_agg:
                cat_agg[key] = {"source": source, "category": cat,
                                "entry_count": 0, "total_amount": 0.0, "sites": set()}
            cat_agg[key]["entry_count"] += 1
            cat_agg[key]["total_amount"] += amt
            cat_agg[key]["sites"].add(site_map.get(sid, "—"))

        for e in exps:
            etype = e.get("expense_type", "daily_kharch")
            source = "Daily Kharch" if etype != "salary" else "Salary"
            cat = e.get("category") or e.get("description") or source
            add_cat(source, cat, e.get("amount", 0), e.get("site_id", ""))

        for r in roz:
            add_cat("Roznamcha", r.get("category", "Wallet Expense"),
                    r.get("amount", 0), r.get("site_id", ""))

        for p in p2_comm:
            add_cat("P2 Commission", f"Deal to {p.get('party_name','?')}",
                    p.get("commission_amount", 0), p.get("site_id", ""))

        rows = sorted([{
            "source": v["source"],
            "category": v["category"],
            "entry_count": v["entry_count"],
            "total_amount": round(v["total_amount"], 2),
            "sites": ", ".join(sorted(v["sites"])),
        } for v in cat_agg.values()], key=lambda x: -x["total_amount"])

        meta["label"] = "Other Expense — Category-wise (Matches Other Expenses Sidebar)"
        meta["formula"] = (
            "DK + Salary (from expenses) + Roznamcha/Wallet + P2 Commission\n"
            "Loan Interest & BG Charges are company-level (shown in company card only)"
        )
        meta["total"] = round(sum(r["total_amount"] for r in rows), 2)
        meta["columns"] = ["source", "category", "entry_count", "total_amount", "sites"]

    elif field == "gross_received":
        site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
        recs = await db.govt_receipts.find(
            {"company_id": cid, "site_id": {"$in": target_sites},
             "receipt_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "receipt_no": 1, "receipt_date": 1, "gross_amount": 1, "net_amount": 1,
             "tds_deduction": 1, "gst_deduction": 1, "other_deduction": 1, "retention_deduction": 1,
             "site_id": 1, "ra_bill_no": 1, "payment_mode": 1}
        ).sort("receipt_date", -1).to_list(1000)
        rows = [{
            "ref": r["receipt_no"], "date": r["receipt_date"],
            "ra_bill": r.get("ra_bill_no", "—"),
            "site": site_map.get(r.get("site_id", ""), "—"),
            "gross": r.get("gross_amount", 0),
            "tds": r.get("tds_deduction", 0),
            "gst": r.get("gst_deduction", 0),
            "retention": r.get("retention_deduction", 0),
            "net": r.get("net_amount", 0),
            "mode": r.get("payment_mode", "—").title(),
        } for r in recs]
        meta["label"] = "Gross Received — Govt Receipts (Before Deductions)"
        meta["formula"] = "SUM(govt_receipts.gross_amount) WHERE site IN target AND date IN period"
        meta["total"] = round(sum(r["gross"] for r in rows), 2)
        meta["columns"] = ["ref", "date", "ra_bill", "site", "gross", "tds", "gst", "retention", "net", "mode"]

    elif field == "cheque_received":
        site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
        recs = await db.govt_receipts.find(
            {"company_id": cid, "site_id": {"$in": target_sites},
             "receipt_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "receipt_no": 1, "receipt_date": 1, "gross_amount": 1, "net_amount": 1,
             "tds_deduction": 1, "gst_deduction": 1, "site_id": 1}
        ).sort("receipt_date", -1).to_list(1000)
        rows = [{
            "ref": r["receipt_no"], "date": r["receipt_date"],
            "site": site_map.get(r.get("site_id", ""), "—"),
            "gross": r.get("gross_amount", 0),
            "tds": r.get("tds_deduction", 0),
            "net": r.get("net_amount", 0),
        } for r in recs]
        meta["label"] = "Cheque/Net Received — After TDS + GST Deductions"
        meta["formula"] = "SUM(govt_receipts.net_amount) = gross_amount − tds − gst − retention − other"
        meta["total"] = round(sum(r["net"] for r in rows), 2)
        meta["columns"] = ["ref", "date", "site", "gross", "tds", "net"]

    elif field == "income_from_source":
        site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
        oi = await db.other_income.find(
            {"company_id": cid, "site_id": {"$in": target_sites} if target_sites else None,
             "income_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "income_date": 1, "income_source": 1, "total_amount": 1, "description": 1, "site_id": 1}
        ).sort("income_date", -1).to_list(1000)
        rows = [{
            "date": r["income_date"],
            "source": r.get("income_source", "—").replace("_", " ").title(),
            "desc": r.get("description", "—"),
            "site": site_map.get(r.get("site_id", ""), "—"),
            "amount": r.get("total_amount", 0),
        } for r in oi]
        meta["label"] = "Income from Other Sources — FD Interest, Rental, Consultation, etc."
        meta["formula"] = "SUM(other_income.total_amount) WHERE site IN target AND date IN period"
        meta["total"] = round(sum(r["amount"] for r in rows), 2)
        meta["columns"] = ["date", "source", "desc", "site", "amount"]

    elif field == "transfer_net":
        site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
        transfers = await db.site_transfers_v2.find(
            {"company_id": cid,
             "$or": [{"source_site_id": {"$in": target_sites}}, {"destination_site_id": {"$in": target_sites}}],
             "transfer_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "transfer_no": 1, "transfer_date": 1, "source_site_id": 1,
             "destination_site_id": 1, "total_amount": 1, "status": 1}
        ).sort("transfer_date", -1).to_list(1000)
        rows = [{
            "ref": t.get("transfer_no", "—"),
            "date": t["transfer_date"],
            "from": site_map.get(t.get("source_site_id", ""), "—"),
            "to": site_map.get(t.get("destination_site_id", ""), "—"),
            "amount": t.get("total_amount", 0),
            "status": t.get("status", "—").title(),
        } for t in transfers]
        meta["label"] = "Site Transfer Net — Materials sent/received between sites"
        meta["formula"] = "SUM(sent) − SUM(received) per site. Positive = net income (more received), Negative = net expense (more sent)"
        meta["total"] = None
        meta["columns"] = ["ref", "date", "from", "to", "amount", "status"]

    elif field == "retention_money":
        site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
        recs = await db.govt_receipts.find(
            {"company_id": cid, "site_id": {"$in": target_sites},
             "receipt_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "receipt_no": 1, "receipt_date": 1,
             "retention_deduction": 1, "gross_amount": 1, "site_id": 1}
        ).sort("receipt_date", -1).to_list(1000)
        rows = [{
            "ref": r["receipt_no"], "date": r["receipt_date"],
            "site": site_map.get(r.get("site_id", ""), "—"),
            "gross": r.get("gross_amount", 0),
            "retention": r.get("retention_deduction", 0),
        } for r in recs if (r.get("retention_deduction") or 0) > 0]
        meta["label"] = "Retention Money — Amount withheld by client in receipts"
        meta["formula"] = "SUM(govt_receipts.retention_deduction) WHERE site IN target"
        meta["total"] = round(sum(r["retention"] for r in rows), 2)
        meta["columns"] = ["ref", "date", "site", "gross", "retention"]

    elif field == "p2_receivables":
        # P2 pending receivables
        p2_deals = await db.p2_deals.find(
            {"company_id": cid},
            {"_id": 0, "deal_no": 1, "deal_date": 1, "party_name": 1, "bill_amount": 1,
             "commission_amount": 1, "net_receivable_amount": 1, "received_total": 1,
             "pending_amount": 1, "status": 1, "site_id": 1}
        ).sort("deal_date", -1).to_list(1000)
        site_map2 = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
        rows = [{
            "ref": d.get("deal_no", "—"), "date": d.get("deal_date", "—"),
            "party": d.get("party_name", "—"),
            "site": site_map2.get(d.get("site_id", ""), "—"),
            "bill": d.get("bill_amount", 0),
            "commission": d.get("commission_amount", 0),
            "net_receivable": d.get("net_receivable_amount", 0),
            "received": d.get("received_total", 0),
            "pending": d.get("pending_amount", 0),
            "status": d.get("status", "—"),
        } for d in p2_deals]
        meta["label"] = "P2 Receivables — Pending Amount from P2 Deals"
        meta["formula"] = "SUM(p2_deals.pending_amount) = net_receivable − received_total"
        meta["total"] = round(sum(r["pending"] for r in rows), 2)
        meta["columns"] = ["ref", "date", "party", "site", "bill", "commission", "net_receivable", "received", "pending", "status"]

    elif field == "bg_amount":
        bgs = await db.bg_master.find(
            {"company_id": cid, "status": "ACTIVE"},
            {"_id": 0, "bg_no": 1, "issue_date": 1, "expiry_date": 1, "bg_amount": 1,
             "bank_name": 1, "beneficiary": 1, "purpose": 1, "status": 1}
        ).sort("issue_date", -1).to_list(1000)
        rows = [{
            "ref": b.get("bg_no", "—"), "date": b.get("issue_date", "—"),
            "bank": b.get("bank_name", "—"), "beneficiary": b.get("beneficiary", "—"),
            "purpose": b.get("purpose", "—"), "expiry": b.get("expiry_date", "—"),
            "amount": b.get("bg_amount", 0), "status": b.get("status", "—"),
        } for b in bgs]
        meta["label"] = "Bank Guarantees — Active BG Amount Outstanding"
        meta["formula"] = "SUM(bg_master.bg_amount) WHERE status = ACTIVE"
        meta["total"] = round(sum(r["amount"] for r in rows), 2)
        meta["columns"] = ["ref", "date", "bank", "beneficiary", "purpose", "expiry", "amount", "status"]

    elif field == "interest_accrued":
        # Loan schedule - interest accrued
        loan_docs = await db.loans_v2.find({"company_id": cid}, {"_id": 0, "id": 1, "lender_type": 1, "lender_bank_id": 1, "lender_party_id": 1}).to_list(100)
        lender_map = {}
        for loan in loan_docs:
            if loan.get("lender_bank_id"):
                b = await db.bank_accounts.find_one({"id": loan["lender_bank_id"]}, {"_id": 0, "bank_name": 1, "account_no": 1})
                lender_map[loan["id"]] = f"{b['bank_name']} ...{str(b.get('account_no',''))[-4:]}" if b else "Bank"
            elif loan.get("lender_party_id"):
                p = await db.parties.find_one({"id": loan["lender_party_id"]}, {"_id": 0, "name": 1})
                lender_map[loan["id"]] = p["name"] if p else "Party"
        loan_ids_v2drill = [l["id"] for l in loan_docs]
        scheds = await db.loan_schedule_v2.find(
            {"loan_id": {"$in": loan_ids_v2drill}, "period_end_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "loan_id": 1, "period_start_date": 1, "period_end_date": 1,
             "due_date": 1, "interest_due_final": 1, "interest_paid": 1, "status": 1}
        ).sort("period_end_date", -1).to_list(500)
        rows = [{
            "loan": lender_map.get(s["loan_id"], s["loan_id"][:8]),
            "period": f"{s.get('period_start_date','?')} to {s.get('period_end_date','?')}",
            "due_date": s.get("due_date", "—"),
            "interest": s.get("interest_due_final", 0),
            "paid": s.get("interest_paid", 0) or 0,
            "status": s.get("status", "—").title(),
        } for s in scheds]
        meta["label"] = "Interest Accrued — Loan Module (Accrual Basis)"
        meta["formula"] = "SUM(loan_schedule_v2.interest_due_final) WHERE period_end IN date range"
        meta["total"] = round(sum(r["interest"] for r in rows), 2)
        meta["columns"] = ["loan", "period", "due_date", "interest", "paid", "status"]

    elif field == "total_cost":
        # Show breakdown: Non-Supplier Payments + Other Expense components
        # Show breakdown: Non-Supplier Payments + Other Expense components
        site_map3 = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
        # Non-supplier payments
        pays = await db.payments.find(
            {"company_id": cid, "site_id": {"$in": target_sites},
             "payment_date": {"$gte": df, "$lte": dt},
             "party_type": {"$nin": _payable_types}},
            {"_id": 0, "payment_no": 1, "payment_date": 1, "amount": 1, "party_type": 1, "site_id": 1}
        ).sort("payment_date", -1).to_list(1000)
        party_ids2 = set(p.get("party_id","") for p in pays)
        pm2 = await get_party_names(party_ids2)
        exps2 = await db.expenses.find(
            {"company_id": cid, "site_id": {"$in": target_sites}, "expense_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "expense_date": 1, "amount": 1, "category": 1, "site_id": 1, "description": 1}
        ).sort("expense_date", -1).to_list(1000)
        rows = (
            [{"date": p["payment_date"], "desc": f"Payment to {p.get('party_type','party').replace('_',' ').title()}",
              "site": site_map3.get(p.get("site_id",""),"—"), "amount": p.get("amount",0), "category": "Non-Supplier Payment"} for p in pays]
          + [{"date": e["expense_date"], "desc": e.get("description") or e.get("category","DK"),
              "site": site_map3.get(e.get("site_id",""),"—"), "amount": e.get("amount",0), "category": "Other Expense"} for e in exps2]
        )
        rows.sort(key=lambda x: x["date"], reverse=True)
        meta["label"] = "Total Cost = Non-Supplier Payments + Other Expense"
        meta["formula"] = "Non-Supplier Payments (excl. suppliers, who are in Bill Value) + Other Expense (DK + Sal + Wallet + P2)"
        meta["total"] = round(sum(r["amount"] for r in rows), 2)
        meta["columns"] = ["date", "desc", "site", "amount", "category"]

    elif field == "total_expense":
        # Total Expense = Bill Value + Total Cost
        # Show summary with reconciliation breakdown
        site_map4 = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
        # Bills
        bills_te = await db.bills.find(
            {"company_id": cid, "site_id": {"$in": target_sites},
             "bill_type": {"$ne": "site_transfer_bill"}, "bill_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "bill_no": 1, "bill_date": 1, "grand_total": 1, "total_amount": 1, "site_id": 1, "party_id": 1}
        ).sort("bill_date", -1).to_list(1000)
        pids_te = {b.get("party_id","") for b in bills_te}
        pm_te = await get_party_names(pids_te)
        # Non-supplier payments
        pays_te = await db.payments.find(
            {"company_id": cid, "site_id": {"$in": target_sites},
             "payment_date": {"$gte": df, "$lte": dt}, "party_type": {"$nin": _payable_types}},
            {"_id": 0, "payment_no": 1, "payment_date": 1, "amount": 1, "party_type": 1, "site_id": 1}
        ).sort("payment_date", -1).to_list(1000)
        # Other expenses
        exps_te = await db.expenses.find(
            {"company_id": cid, "site_id": {"$in": target_sites}, "expense_date": {"$gte": df, "$lte": dt}},
            {"_id": 0, "expense_date": 1, "amount": 1, "category": 1, "site_id": 1, "description": 1}
        ).sort("expense_date", -1).to_list(1000)
        rows = (
            [{"date": b["bill_date"], "desc": f"Bill: {pm_te.get(b.get('party_id',''),'?')}",
              "site": site_map4.get(b.get("site_id",""),"—"),
              "amount": b.get("grand_total") or b.get("total_amount", 0), "category": "Supplier Bill"} for b in bills_te]
          + [{"date": p["payment_date"], "desc": f"Pmt ({p.get('party_type','?').replace('_',' ').title()})",
              "site": site_map4.get(p.get("site_id",""),"—"),
              "amount": p.get("amount",0), "category": "Non-Supplier Payment"} for p in pays_te]
          + [{"date": e["expense_date"], "desc": e.get("description") or e.get("category","Other"),
              "site": site_map4.get(e.get("site_id",""),"—"),
              "amount": e.get("amount",0), "category": "Other Expense"} for e in exps_te]
        )
        rows.sort(key=lambda x: x["date"], reverse=True)
        meta["label"] = "Total Expense = Bill Value + Total Cost (Non-Sup Pmts + Other Expense)"
        meta["formula"] = "Bills (excl. transfers) + Non-Supplier Payments + DK + Salary + Wallet + P2 Commission"
        meta["total"] = round(sum(r["amount"] for r in rows), 2)
        meta["columns"] = ["date", "desc", "site", "amount", "category"]

    return {"meta": meta, "rows": rows, "count": len(rows)}








# ── Party Individual Aggregate Report (KPI #35) ──────────────────────────────

@router.get("/company/party-individual-aggregate")
async def party_individual_aggregate(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """KPI #35: All party types EXCEPT supplier + salary staff."""
    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = date_from or fy_start
    dt = date_to or now.strftime("%Y-%m-%d")
    sites_filter = [s.strip() for s in site_ids.split(",") if s.strip()] if site_ids else None

    all_sites = await db.sites.find(
        {"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    active_ids = [s["id"] for s in all_sites]
    if sites_filter:
        active_ids = [s for s in active_ids if s in sites_filter]
    site_name_map = {s["id"]: s["name"] for s in all_sites}

    # FIX C001: Dynamic payable types
    _payable_types = await get_payable_party_types(cid)
    # ALL parties EXCEPT payable (supplier, etc.)
    all_parties = await db.parties.find(
        {"company_id": cid, "status": "active", "party_type": {"$nin": _payable_types}},
        {"_id": 0, "id": 1, "name": 1, "party_type": 1}
    ).to_list(5000)
    party_name_map = {p["id"]: p["name"]       for p in all_parties}
    party_type_map = {p["id"]: p["party_type"] for p in all_parties}
    non_sup_ids = [p["id"] for p in all_parties]

    bills_pipe = [
        {"$match": {
            "company_id": cid, "bill_type": {"$ne": "site_transfer_bill"},
            "party_id": {"$in": non_sup_ids},
            "bill_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": active_ids},
        }},
        {"$group": {"_id": {"party": "$party_id", "site": "$site_id"},
                    "bill_total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}
    ]
    bills_agg = await db.bills.aggregate(bills_pipe).to_list(100000)

    pay_pipe = [
        {"$match": {
            "company_id": cid, "party_id": {"$in": non_sup_ids},
            "payment_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": active_ids},
        }},
        {"$group": {"_id": {"party": "$party_id", "site": "$site_id"},
                    "pay_total": {"$sum": "$amount"}}}
    ]
    pay_agg = await db.payments.aggregate(pay_pipe).to_list(100000)

    merged: dict = defaultdict(lambda: {"bill_total": 0.0, "pay_total": 0.0})
    for b in bills_agg:
        k = (b["_id"]["party"], b["_id"]["site"])
        merged[k]["bill_total"] += b["bill_total"]
    for p in pay_agg:
        k = (p["_id"]["party"], p["_id"]["site"])
        merged[k]["pay_total"] += p["pay_total"]

    type_party_data: dict = defaultdict(lambda: defaultdict(list))
    for (pid, sid), vals in merged.items():
        pt = party_type_map.get(pid, "other")
        type_party_data[pt][pid].append({
            "site_id": sid, "site_name": site_name_map.get(sid, sid),
            "bill_total": round(vals["bill_total"], 2),
            "pay_total":  round(vals["pay_total"],  2),
        })

    # Salary staff section
    salary_staff_list = await db.salary_staff.find(
        {"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(2000)
    sal_staff_map = {s["id"]: s["name"] for s in salary_staff_list}

    slips_pipe = [
        {"$match": {"company_id": cid, "is_locked": True}},
        {"$group": {"_id": "$staff_id", "total_due": {"$sum": "$net_salary"}}}
    ]
    slips_agg = await db.salary_slips.aggregate(slips_pipe).to_list(10000)
    sal_due_map = {s["_id"]: round(s["total_due"], 2) for s in slips_agg}

    sal_pay_pipe = [
        {"$match": {"company_id": cid, "payment_date": {"$gte": df, "$lte": dt}}},
        {"$group": {"_id": "$staff_id", "total_paid": {"$sum": "$amount"}}}
    ]
    sal_pay_agg = await db.salary_payments.aggregate(sal_pay_pipe).to_list(10000)
    sal_paid_map = {s["_id"]: round(s["total_paid"], 2) for s in sal_pay_agg}

    for sid_s in set(sal_due_map.keys()) | set(sal_paid_map.keys()):
        if sid_s not in sal_staff_map:
            continue
        due  = sal_due_map.get(sid_s, 0.0)
        paid = sal_paid_map.get(sid_s, 0.0)
        type_party_data["staff (salary)"][sid_s].append({
            "site_id": "company", "site_name": "Company (Salary)",
            "bill_total": due, "pay_total": paid,
        })
        party_name_map[sid_s] = sal_staff_map[sid_s]
        party_type_map[sid_s] = "staff (salary)"

    # Ensure ALL non-supplier party types appear, even with no activity
    for p in all_parties:
        pt = p["party_type"]
        pid = p["id"]
        if pid not in type_party_data.get(pt, {}):
            type_party_data[pt][pid]  # triggers defaultdict creation

    def remarks(st):
        return "ADVANCE" if st > 0 else "DUE" if st < 0 else "SETTLED"

    result = []
    grand_bill = grand_pay = 0.0
    serial = 1

    for pt in sorted(type_party_data.keys()):
        pt_bill = pt_pay = 0.0
        individuals = []
        for pid in sorted(type_party_data[pt].keys(), key=lambda x: party_name_map.get(x, "")):
            rows = sorted(type_party_data[pt][pid], key=lambda r: r["site_name"])
            sub_bill = round(sum(r["bill_total"] for r in rows), 2)
            sub_pay  = round(sum(r["pay_total"]  for r in rows), 2)
            sub_st   = round(sub_pay - sub_bill, 2)
            enriched = []
            for r in rows:
                st = round(r["pay_total"] - r["bill_total"], 2)
                enriched.append({"serial": serial, "site_id": r["site_id"],
                    "site_name": r["site_name"], "bill_total": r["bill_total"],
                    "pay_total": r["pay_total"], "status": st, "remarks": remarks(st)})
                serial += 1
            individuals.append({
                "party_id": pid, "party_name": party_name_map.get(pid, pid),
                "rows": enriched,
                "subtotal": {"bill_total": sub_bill, "pay_total": sub_pay,
                             "status": sub_st, "remarks": remarks(sub_st)},
            })
            pt_bill += sub_bill
            pt_pay  += sub_pay
        pt_st = round(pt_pay - pt_bill, 2)
        result.append({
            "party_type": pt, "individuals": individuals,
            "type_subtotal": {"bill_total": round(pt_bill,2), "pay_total": round(pt_pay,2),
                              "status": pt_st, "remarks": remarks(pt_st)},
        })
        grand_bill += pt_bill
        grand_pay  += pt_pay

    grand_st = round(grand_pay - grand_bill, 2)
    return {
        "period": {"from": df, "to": dt},
        "party_types": result,
        "grand_total": {"bill_total": round(grand_bill,2), "pay_total": round(grand_pay,2),
                        "status": grand_st, "remarks": remarks(grand_st)},
    }


# ── Concurrent Supplier (KPI #36) ────────────────────────────────────────────

@router.get("/company/concurrent-suppliers")
async def concurrent_suppliers(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """KPI #36: Supplier-wise totals for selected sites, grand total at top."""
    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = date_from or fy_start
    dt = date_to or now.strftime("%Y-%m-%d")

    all_sites = await db.sites.find(
        {"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    active_ids = [s["id"] for s in all_sites]
    site_name_map = {s["id"]: s["name"] for s in all_sites}

    if site_ids and site_ids.strip().lower() not in ("all", ""):
        sel_ids = [s.strip() for s in site_ids.split(",") if s.strip() and s.strip() in active_ids]
    else:
        sel_ids = list(active_ids)

    # FIX C001: Dynamic payable types
    _payable_types = await get_payable_party_types(cid)

    sup_parties = await db.parties.find(
        {"company_id": cid, "party_type": {"$in": _payable_types}, "status": "active"},
        {"_id": 0, "id": 1, "name": 1}).to_list(2000)
    sup_name_map = {s["id"]: s["name"] for s in sup_parties}

    bills_pipe = [
        {"$match": {
            "company_id": cid, "party_type": {"$in": _payable_types},
            "bill_type": {"$ne": "site_transfer_bill"},
            "bill_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": sel_ids},
        }},
        {"$group": {"_id": {"sup": "$party_id", "site": "$site_id"},
                    "bill_total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}
    ]
    bills_agg = await db.bills.aggregate(bills_pipe).to_list(50000)

    pay_pipe = [
        {"$match": {
            "company_id": cid, "party_type": {"$in": _payable_types},
            "payment_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": sel_ids},
        }},
        {"$group": {"_id": {"sup": "$party_id", "site": "$site_id"},
                    "pay_total": {"$sum": "$amount"}}}
    ]
    pay_agg = await db.payments.aggregate(pay_pipe).to_list(50000)

    merged: dict = defaultdict(lambda: defaultdict(lambda: {"bill": 0.0, "pay": 0.0}))
    for b in bills_agg:
        merged[b["_id"]["sup"]][b["_id"]["site"]]["bill"] += b["bill_total"]
    for p in pay_agg:
        merged[p["_id"]["sup"]][p["_id"]["site"]]["pay"]  += p["pay_total"]

    def remarks(st):
        return "ADVANCE" if st > 0 else "DUE" if st < 0 else "SETTLED"

    suppliers_out = []
    grand_bill = grand_pay = 0.0
    serial = 1

    for sup_id in sorted(merged.keys(), key=lambda x: sup_name_map.get(x, "")):
        site_data = merged[sup_id]
        sub_bill = round(sum(v["bill"] for v in site_data.values()), 2)
        sub_pay  = round(sum(v["pay"]  for v in site_data.values()), 2)
        sub_st   = round(sub_pay - sub_bill, 2)
        site_bd  = []
        for sid in sorted(site_data.keys(), key=lambda x: site_name_map.get(x, x)):
            b = round(site_data[sid]["bill"], 2)
            p = round(site_data[sid]["pay"],  2)
            site_bd.append({"site_id": sid, "site_name": site_name_map.get(sid, sid),
                             "bill_total": b, "pay_total": p, "status": round(p-b,2), "remarks": remarks(round(p-b,2))})
        suppliers_out.append({
            "serial": serial, "supplier_id": sup_id,
            "supplier_name": sup_name_map.get(sup_id, sup_id),
            "bill_total": sub_bill, "pay_total": sub_pay, "status": sub_st,
            "remarks": remarks(sub_st), "site_breakdown": site_bd,
        })
        grand_bill += sub_bill
        grand_pay  += sub_pay
        serial += 1

    suppliers_out.sort(key=lambda x: x["status"])
    grand_st = round(grand_pay - grand_bill, 2)
    return {
        "period": {"from": df, "to": dt},
        "selected_sites": [{"id": s, "name": site_name_map.get(s, s)} for s in sel_ids],
        "all_sites": [{"id": s["id"], "name": s["name"]} for s in all_sites],
        "grand_total": {"bill_total": round(grand_bill,2), "pay_total": round(grand_pay,2),
                        "status": grand_st, "remarks": remarks(grand_st)},
        "suppliers": suppliers_out,
    }


# ── Concurrent Party (KPI #37) ───────────────────────────────────────────────

@router.get("/company/concurrent-parties")
async def concurrent_parties(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """KPI #37: All parties (all types) active on selected sites."""
    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = date_from or fy_start
    dt = date_to or now.strftime("%Y-%m-%d")

    all_sites = await db.sites.find(
        {"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    active_ids = [s["id"] for s in all_sites]
    site_name_map = {s["id"]: s["name"] for s in all_sites}

    if site_ids and site_ids.strip().lower() not in ("all", ""):
        sel_ids = [s.strip() for s in site_ids.split(",") if s.strip() and s.strip() in active_ids]
    else:
        sel_ids = list(active_ids)

    all_parties = await db.parties.find(
        {"company_id": cid, "status": "active"},
        {"_id": 0, "id": 1, "name": 1, "party_type": 1}).to_list(5000)
    party_map = {p["id"]: p for p in all_parties}

    bills_pipe = [
        {"$match": {
            "company_id": cid, "bill_type": {"$ne": "site_transfer_bill"},
            "bill_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": sel_ids},
        }},
        {"$group": {"_id": {"party": "$party_id", "site": "$site_id"},
                    "bill_total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}
    ]
    bills_agg = await db.bills.aggregate(bills_pipe).to_list(100000)

    pay_pipe = [
        {"$match": {
            "company_id": cid, "payment_date": {"$gte": df, "$lte": dt},
            "site_id": {"$in": sel_ids},
        }},
        {"$group": {"_id": {"party": "$party_id", "site": "$site_id"},
                    "pay_total": {"$sum": "$amount"}}}
    ]
    pay_agg = await db.payments.aggregate(pay_pipe).to_list(100000)

    merged: dict = defaultdict(lambda: defaultdict(lambda: {"bill": 0.0, "pay": 0.0}))
    for b in bills_agg:
        merged[b["_id"]["party"]][b["_id"]["site"]]["bill"] += b["bill_total"]
    for p in pay_agg:
        merged[p["_id"]["party"]][p["_id"]["site"]]["pay"]  += p["pay_total"]

    def remarks(st):
        return "ADVANCE" if st > 0 else "DUE" if st < 0 else "SETTLED"

    parties_out = []
    grand_bill = grand_pay = 0.0
    serial = 1

    for pid in sorted(merged.keys(), key=lambda x: party_map.get(x, {}).get("name", "")):
        site_data = merged[pid]
        sub_bill = round(sum(v["bill"] for v in site_data.values()), 2)
        sub_pay  = round(sum(v["pay"]  for v in site_data.values()), 2)
        sub_st   = round(sub_pay - sub_bill, 2)
        site_bd  = []
        for sid in sorted(site_data.keys(), key=lambda x: site_name_map.get(x, x)):
            b = round(site_data[sid]["bill"], 2)
            p = round(site_data[sid]["pay"],  2)
            site_bd.append({"site_id": sid, "site_name": site_name_map.get(sid, sid),
                             "bill_total": b, "pay_total": p, "status": round(p-b,2), "remarks": remarks(round(p-b,2))})
        p_info = party_map.get(pid, {})
        parties_out.append({
            "serial": serial, "party_id": pid,
            "party_name": p_info.get("name", pid),
            "party_type": p_info.get("party_type", "other"),
            "bill_total": sub_bill, "pay_total": sub_pay, "status": sub_st,
            "remarks": remarks(sub_st), "site_breakdown": site_bd,
        })
        grand_bill += sub_bill
        grand_pay  += sub_pay
        serial += 1

    parties_out.sort(key=lambda x: x["status"])
    grand_st = round(grand_pay - grand_bill, 2)
    return {
        "period": {"from": df, "to": dt},
        "selected_sites": [{"id": s, "name": site_name_map.get(s, s)} for s in sel_ids],
        "all_sites": [{"id": s["id"], "name": s["name"]} for s in all_sites],
        "grand_total": {"bill_total": round(grand_bill,2), "pay_total": round(grand_pay,2),
                        "status": grand_st, "remarks": remarks(grand_st)},
        "parties": parties_out,
    }


@router.get("/company/supplier-aggregate")
async def supplier_aggregate_report(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    """KPI #34: Supplier Aggregate — site-wise bills vs payments per supplier."""
    cid = user["company_id"]
    now = datetime.now(timezone.utc)
    fy_start = f"{now.year if now.month >= 4 else now.year - 1}-04-01"
    df = date_from or fy_start
    dt = date_to or now.strftime("%Y-%m-%d")
    sites_filter = [s.strip() for s in site_ids.split(",") if s.strip()] if site_ids else None

    # Active sites
    all_sites = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    active_ids = [s["id"] for s in all_sites]
    if sites_filter:
        active_ids = [s for s in active_ids if s in sites_filter]
    site_name_map = {s["id"]: s["name"] for s in all_sites}

    # FIX C001: Dynamic payable types
    _payable_types = await get_payable_party_types(cid)

    # All suppliers for this company
    suppliers = await db.parties.find(
        {"company_id": cid, "party_type": {"$in": _payable_types}, "status": "active"},
        {"_id": 0, "id": 1, "name": 1}
    ).to_list(2000)
    sup_name_map = {s["id"]: s["name"] for s in suppliers}

    # ── Bills aggregation by supplier + site (exclude transfer bills) ──
    bills_pipe = [
        {"$match": {
            "company_id": cid,
            "party_type": {"$in": _payable_types},
            "bill_type": {"$ne": "site_transfer_bill"},
            "bill_date": {"$gte": df, "$lte": dt},
            "site_id": {"$in": active_ids},
        }},
        {"$group": {
            "_id": {"sup": "$party_id", "site": "$site_id"},
            "bill_total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}
        }}
    ]
    bills_agg = await db.bills.aggregate(bills_pipe).to_list(50000)

    # ── Payments aggregation by supplier + site ──
    pay_pipe = [
        {"$match": {
            "company_id": cid,
            "party_type": {"$in": _payable_types},
            "payment_date": {"$gte": df, "$lte": dt},
            "site_id": {"$in": active_ids},
        }},
        {"$group": {
            "_id": {"sup": "$party_id", "site": "$site_id"},
            "pay_total": {"$sum": "$amount"}
        }}
    ]
    pay_agg = await db.payments.aggregate(pay_pipe).to_list(50000)

    # ── Merge into (sup_id, site_id) dict ──
    merged: dict = defaultdict(lambda: {"bill_total": 0.0, "pay_total": 0.0})
    for b in bills_agg:
        k = (b["_id"]["sup"], b["_id"]["site"])
        merged[k]["bill_total"] += b["bill_total"]
    for p in pay_agg:
        k = (p["_id"]["sup"], p["_id"]["site"])
        merged[k]["pay_total"] += p["pay_total"]

    # ── Group by supplier ──
    sup_map: dict = defaultdict(list)
    for (sup_id, site_id), vals in merged.items():
        name = sup_name_map.get(sup_id, "Unknown Supplier")
        sup_map[sup_id].append({
            "site_id": site_id,
            "site_name": site_name_map.get(site_id, site_id),
            "bill_total": round(vals["bill_total"], 2),
            "pay_total":  round(vals["pay_total"],  2),
        })

    def remarks(status):
        if status > 0: return "ADVANCE"
        if status < 0: return "DUE"
        return "SETTLED"

    result = []
    grand_bill = grand_pay = 0.0
    serial = 1

    for sup_id in sorted(sup_map.keys(), key=lambda x: sup_name_map.get(x, "")):
        rows = sorted(sup_map[sup_id], key=lambda r: r["site_name"])
        sub_bill = round(sum(r["bill_total"] for r in rows), 2)
        sub_pay  = round(sum(r["pay_total"]  for r in rows), 2)
        sub_st   = round(sub_pay - sub_bill, 2)

        enriched = []
        for r in rows:
            st = round(r["pay_total"] - r["bill_total"], 2)
            enriched.append({
                "serial":      serial,
                "site_id":     r["site_id"],
                "site_name":   r["site_name"],
                "bill_total":  r["bill_total"],
                "pay_total":   r["pay_total"],
                "status":      st,
                "remarks":     remarks(st),
            })
            serial += 1

        result.append({
            "supplier_id":   sup_id,
            "supplier_name": sup_name_map.get(sup_id, sup_id),
            "rows":          enriched,
            "subtotal": {
                "bill_total": sub_bill,
                "pay_total":  sub_pay,
                "status":     sub_st,
                "remarks":    remarks(sub_st),
            },
        })
        grand_bill += sub_bill
        grand_pay  += sub_pay

    grand_st = round(grand_pay - grand_bill, 2)
    return {
        "period":     {"from": df, "to": dt},
        "suppliers":  result,
        "grand_total": {
            "bill_total": round(grand_bill, 2),
            "pay_total":  round(grand_pay,  2),
            "status":     grand_st,
            "remarks":    remarks(grand_st),
        },
    }


# ── Report Catalog ──

@router.get("/catalog")
async def simple_report_catalog(user: dict = Depends(get_current_user)):
    return {
        "sections": [
            {"id": "suppliers", "name": "Suppliers", "icon": "truck", "reports": [
                {"id": "due-summary", "name": "Supplier Due Summary", "endpoint": "/suppliers/due-summary"},
                {"id": "transactions", "name": "Supplier Transactions", "endpoint": "/suppliers/transactions"},
                {"id": "item-spend", "name": "Supplier Item Spend", "endpoint": "/suppliers/item-spend"},
                {"id": "rate-compare", "name": "Supplier Rate Compare", "endpoint": "/suppliers/rate-compare"},
                {"id": "unchecked", "name": "Supplier Unchecked List", "endpoint": "/suppliers/unchecked"},
            ]},
            {"id": "sites", "name": "Sites / Projects", "icon": "building", "reports": [
                {"id": "money-snapshot", "name": "Site Money Snapshot", "endpoint": "/sites/money-snapshot"},
                {"id": "cost-split", "name": "Site Cost Split", "endpoint": "/sites/cost-split"},
                {"id": "material-summary", "name": "Site Material Summary", "endpoint": "/sites/material-summary"},
                {"id": "due-snapshot", "name": "Site Due Snapshot", "endpoint": "/sites/due-snapshot"},
                {"id": "unchecked-control", "name": "Site Unchecked Control", "endpoint": "/sites/unchecked-control"},
            ]},
            {"id": "people", "name": "People / Individuals", "icon": "users", "reports": [
                {"id": "party-summary", "name": "Party Summary", "endpoint": "/people/party-summary"},
                {"id": "transactions", "name": "Party Transactions", "endpoint": "/people/transactions"},
                {"id": "staff-advance", "name": "Staff Salary & Advance", "endpoint": "/people/staff-advance"},
                {"id": "labour-subcontract", "name": "Labour / Subcontract Summary", "endpoint": "/people/labour-subcontract"},
                {"id": "lender-interest", "name": "Lender & Interest", "endpoint": "/people/lender-interest"},
            ]},
            {"id": "company", "name": "Company Profit & Summary", "icon": "building-2", "reports": [
                {"id": "money-summary", "name": "Company Money Summary", "endpoint": "/company/money-summary"},
                {"id": "gross-profit", "name": "Simple Gross Profit", "endpoint": "/company/gross-profit"},
                {"id": "net-profit", "name": "Simple Net Profit", "endpoint": "/company/net-profit"},
                {"id": "where-money-went", "name": "Where Money Went", "endpoint": "/company/where-money-went"},
                {"id": "cashflow", "name": "Cashflow Simple", "endpoint": "/company/cashflow"},
                {"id": "detailed-analysis", "name": "Company Detailed \u2013 40 Point Analysis + Site Summary", "endpoint": "/company/detailed-analysis"},
            ]},
            {"id": "payments", "name": "Payments", "icon": "credit-card", "reports": [
                {"id": "summary", "name": "Payment Summary", "endpoint": "/payments/summary"},
                {"id": "by-bank", "name": "Payments by Bank", "endpoint": "/payments/by-bank"},
                {"id": "by-party-type", "name": "Payments by Party Type", "endpoint": "/payments/by-party-type"},
                {"id": "due-vs-paid", "name": "Due vs Paid", "endpoint": "/payments/due-vs-paid"},
                {"id": "recent", "name": "Recent Payments", "endpoint": "/payments/recent"},
            ]},
        ]
    }



# ═══════════════════════════════════════════════════════════════════════════════
# TOTAL PARTY DUES — Detailed drilldown for KPI #24
# ═══════════════════════════════════════════════════════════════════════════════
@router.get("/company/total-party-dues")
async def total_party_dues(
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    party_types: Optional[str] = None,
    sites: Optional[str] = None,
    user: dict = Depends(get_current_user),
):
    cid = user["company_id"]
    now = datetime.now()
    fy_start = f"{now.year}-04-01" if now.month >= 4 else f"{now.year - 1}-04-01"
    df = date_from or fy_start
    dt = date_to or now.strftime("%Y-%m-%d")

    # Active sites
    site_q = {"company_id": cid, "status": "active"}
    active_sites = await db.sites.find(site_q, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    site_map = {s["id"]: s["name"] for s in active_sites}
    active_ids = list(site_map.keys())

    if sites:
        sel_sites = [s.strip() for s in sites.split(",") if s.strip()]
        if sel_sites:
            active_ids = [sid for sid in active_ids if sid in sel_sites]

    # Get all party types from party_types master collection
    from routers.party_types import ensure_defaults
    await ensure_defaults(cid)
    pt_docs = await db.party_types.find({"company_id": cid, "is_active": True}, {"_id": 0, "code": 1}).sort("sort_order", 1).to_list(100)
    all_pt = [p["code"] for p in pt_docs]
    if party_types:
        filter_pts = [pt.strip() for pt in party_types.split(",") if pt.strip()]
        all_pt = [pt for pt in all_pt if pt in filter_pts]

    result_types = []
    grand_bill = grand_pay = 0.0

    for pt in sorted(all_pt):
        pt_parties = await db.parties.find(
            {"company_id": cid, "party_type": pt, "status": "active"},
            {"_id": 0, "id": 1, "name": 1}
        ).to_list(5000)
        pt_ids = [p["id"] for p in pt_parties]
        name_map = {p["id"]: p["name"] for p in pt_parties}

        if not pt_ids:
            result_types.append({"party_type": pt, "individuals": [], "subtotal": {"bill_total": 0, "pay_total": 0, "status": 0, "remarks": "SETTLED"}})
            continue

        # Bills per party per site
        bills_pipe = [
            {"$match": {"company_id": cid, "party_id": {"$in": pt_ids}, "bill_type": {"$ne": "site_transfer_bill"},
                         "site_id": {"$in": active_ids}}},
            {"$group": {"_id": {"party": "$party_id", "site": "$site_id"},
                        "bill_total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}
        ]
        bills_agg = await db.bills.aggregate(bills_pipe).to_list(100000)

        # Payments per party per site
        pay_pipe = [
            {"$match": {"company_id": cid, "party_id": {"$in": pt_ids},
                         "site_id": {"$in": active_ids}}},
            {"$group": {"_id": {"party": "$party_id", "site": "$site_id"},
                        "pay_total": {"$sum": "$amount"}}}
        ]
        pay_agg = await db.payments.aggregate(pay_pipe).to_list(100000)

        # Merge bills + payments
        merged = {}
        for b in bills_agg:
            pid, sid = b["_id"]["party"], b["_id"]["site"]
            merged.setdefault(pid, {}).setdefault(sid, {"bill_total": 0, "pay_total": 0})
            merged[pid][sid]["bill_total"] = round(b["bill_total"], 2)
        for p in pay_agg:
            pid, sid = p["_id"]["party"], p["_id"]["site"]
            merged.setdefault(pid, {}).setdefault(sid, {"bill_total": 0, "pay_total": 0})
            merged[pid][sid]["pay_total"] = round(p["pay_total"], 2)

        # Build individuals
        individuals = []
        type_bill = type_pay = 0.0
        serial = 1

        for pid in sorted(pt_ids, key=lambda x: name_map.get(x, x)):
            sites_data = merged.get(pid, {})
            rows = []
            for sid, vals in sorted(sites_data.items(), key=lambda x: site_map.get(x[0], x[0])):
                bt, pt_val = vals["bill_total"], vals["pay_total"]
                st = round(pt_val - bt, 2)
                rows.append({
                    "sn": serial, "site_id": sid, "site_name": site_map.get(sid, sid),
                    "bill_total": bt, "pay_total": pt_val, "status": st,
                    "remarks": "ADVANCE" if st > 0 else "DUE" if st < 0 else "SETTLED"
                })
                serial += 1

            sub_bill = round(sum(r["bill_total"] for r in rows), 2)
            sub_pay = round(sum(r["pay_total"] for r in rows), 2)
            sub_st = round(sub_pay - sub_bill, 2)
            type_bill += sub_bill
            type_pay += sub_pay

            individuals.append({
                "party_id": pid,
                "party_name": name_map.get(pid, pid),
                "rows": rows,
                "subtotal": {"bill_total": sub_bill, "pay_total": sub_pay, "status": sub_st,
                             "remarks": "ADVANCE" if sub_st > 0 else "DUE" if sub_st < 0 else "SETTLED"}
            })

        type_st = round(type_pay - type_bill, 2)
        result_types.append({
            "party_type": pt,
            "individuals": individuals,
            "subtotal": {"bill_total": round(type_bill, 2), "pay_total": round(type_pay, 2),
                         "status": type_st, "remarks": "ADVANCE" if type_st > 0 else "DUE" if type_st < 0 else "SETTLED"}
        })
        grand_bill += type_bill
        grand_pay += type_pay

    # Add salary staff dues (from salary module)
    sal_pipe = [
        {"$match": {"company_id": cid, "status": "active"}},
        {"$lookup": {"from": "salary_slips", "let": {"sid": "$id"},
                     "pipeline": [{"$match": {"$expr": {"$eq": ["$staff_id", "$$sid"]}}}],
                     "as": "slips"}},
        {"$lookup": {"from": "salary_payments", "let": {"sid": "$id"},
                     "pipeline": [{"$match": {"$expr": {"$eq": ["$staff_id", "$$sid"]}}}],
                     "as": "pays"}}
    ]
    sal_staff = await db.salary_staff.aggregate(sal_pipe).to_list(500)
    if sal_staff:
        sal_individuals = []
        sal_bill = sal_pay = 0.0
        serial = 1
        for s in sal_staff:
            sb = round(sum(sl.get("net_salary", 0) for sl in s.get("slips", [])), 2)
            sp = round(sum(p.get("amount", 0) for p in s.get("pays", [])), 2)
            st = round(sp - sb, 2)
            sal_bill += sb
            sal_pay += sp
            sal_individuals.append({
                "party_id": s["id"], "party_name": s.get("name", "Unknown"),
                "rows": [{"sn": serial, "site_id": "all", "site_name": "All Sites",
                          "bill_total": sb, "pay_total": sp, "status": st,
                          "remarks": "ADVANCE" if st > 0 else "DUE" if st < 0 else "SETTLED"}],
                "subtotal": {"bill_total": sb, "pay_total": sp, "status": st,
                             "remarks": "ADVANCE" if st > 0 else "DUE" if st < 0 else "SETTLED"}
            })
            serial += 1
        sal_st = round(sal_pay - sal_bill, 2)
        result_types.append({
            "party_type": "staff (salary)",
            "individuals": sal_individuals,
            "subtotal": {"bill_total": round(sal_bill, 2), "pay_total": round(sal_pay, 2),
                         "status": sal_st, "remarks": "ADVANCE" if sal_st > 0 else "DUE" if sal_st < 0 else "SETTLED"}
        })
        grand_bill += sal_bill
        grand_pay += sal_pay

    grand_st = round(grand_pay - grand_bill, 2)
    return {
        "party_types": result_types,
        "grand_total": {"bill_total": round(grand_bill, 2), "pay_total": round(grand_pay, 2),
                        "status": grand_st, "remarks": "ADVANCE" if grand_st > 0 else "DUE" if grand_st < 0 else "SETTLED"},
        "period": {"from": df, "to": dt},
        "sites": [{"id": s["id"], "name": s["name"]} for s in active_sites],
    }
