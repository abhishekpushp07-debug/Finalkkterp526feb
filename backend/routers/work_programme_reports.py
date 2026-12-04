"""
WP Reports — EXACT 10 reports as specified
5 Stock + 2 Timely Execution + 3 Material Consumption
"""
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
from deps import db, get_current_user
from transaction_queries import assert_site_access
from rejected_rule import counting


async def _enforce_wp_scope(site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    if site_id is not None:
        assert_site_access(user, site_id)


router = APIRouter(prefix="/api/wp-reports", tags=["WP Reports"], dependencies=[Depends(_enforce_wp_scope)])


def _safe_div(a, b): return round(a / b, 4) if b and b != 0 else 0


def _stock_totals(rows):
    totals = {}
    for row in rows:
        name = row.get("item_name", "")
        totals[name] = totals.get(name, 0) + row.get("quantity", 0)
    return totals


async def _get_wp_data(cid, site_id):
    if not await db.sites.find_one({"company_id": cid, "id": site_id}, {"_id": 0, "id": 1}):
        raise HTTPException(404, "Site not found in this company")
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id, "is_active": True}, {"_id": 0}).sort("seq_no", 1).to_list(500)
    plans = await db.wp_stage_plan_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    achieved = await db.wp_stage_achieved_monthly.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    materials = await db.wp_stage_material_plan.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    executed = await db.wp_stage_material_exec.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    stocks = await db.inventory_stock.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    return {"stages": stages, "plans": plans, "achieved": achieved, "materials": materials, "executed": executed, "stocks": stocks}


@router.get("/catalog")
async def catalog(user: dict = Depends(get_current_user)):
    return {"sections": [
        {"id": "stock", "name": "Stock vs Work Programme", "reports": [
            {"id": "S1", "name": "Stock vs Planned Requirement", "endpoint": "/S1-stock-vs-planned"},
            {"id": "S2", "name": "Next 30/60/90 Day Need vs Stock", "endpoint": "/S2-upcoming-need"},
            {"id": "S3", "name": "Stage-wise Material Availability Risk", "endpoint": "/S3-availability-risk"},
            {"id": "S4", "name": "Stock Movement vs Plan Variance (Monthly)", "endpoint": "/S4-movement-variance"},
            {"id": "S5", "name": "Excess / Dead Stock vs Plan", "endpoint": "/S5-excess-stock"},
        ]},
        {"id": "timely", "name": "Timely Execution", "reports": [
            {"id": "T1", "name": "Planned% vs Achieved% (Stage-Month)", "endpoint": "/T1-planned-vs-achieved"},
            {"id": "T2", "name": "Slippage & Critical Stages", "endpoint": "/T2-slippage"},
        ]},
        {"id": "consumption", "name": "Material Consumption", "reports": [
            {"id": "M1", "name": "Stage-wise Target vs Executed", "endpoint": "/M1-target-vs-executed"},
            {"id": "M2", "name": "Material-wise Consumption by Stage (Pivot)", "endpoint": "/M2-material-by-stage"},
            {"id": "M3", "name": "Monthly Consumption Trend vs Target", "endpoint": "/M3-monthly-trend"},
        ]},
        {"id": "stage_inventory", "name": "Stage-wise Inventory", "reports": [
            {"id": "R1", "name": "Stage-wise Stock Summary", "endpoint": "/R1-stage-stock-summary"},
            {"id": "R2", "name": "Stage-wise Material Inflow", "endpoint": "/R2-stage-material-inflow"},
            {"id": "R3", "name": "Stage-wise Consumption vs WP Target", "endpoint": "/R3-stage-consumption-vs-target"},
        ]},
    ]}


# ═══ Batch14: S1–S5, T1–T2, M1–M3 share one owner-approved contract (WP executed beside stock used; see wp_*_reports.py) ═══
# `data` keeps the main table for older callers; `sections` is the full report.

def _compat(payload, table):
    return {**payload, "data": payload["sections"][table]}


@router.get("/S1-stock-vs-planned")
async def s1_stock_vs_planned(site_id: Optional[str] = None, as_of: Optional[str] = None, user: dict = Depends(get_current_user)):
    from wp_material_reports import stock_vs_planned
    return _compat(await stock_vs_planned(user, site_id, as_of), "items")


@router.get("/S2-upcoming-need")
async def s2_upcoming_need(site_id: Optional[str] = None, start: Optional[str] = None, user: dict = Depends(get_current_user)):
    from wp_material_reports import upcoming_need
    return _compat(await upcoming_need(user, site_id, start), "items")


@router.get("/S3-availability-risk")
async def s3_availability_risk(site_id: Optional[str] = None, as_of: Optional[str] = None, user: dict = Depends(get_current_user)):
    from wp_material_reports import availability_risk
    return _compat(await availability_risk(user, site_id, as_of), "stages")


@router.get("/S4-movement-variance")
async def s4_movement_variance(site_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    from wp_material_reports import movement_vs_plan
    return _compat(await movement_vs_plan(user, site_id, date_from, date_to), "items")


@router.get("/S5-excess-stock")
async def s5_excess_stock(site_id: Optional[str] = None, as_of: Optional[str] = None, user: dict = Depends(get_current_user)):
    from wp_material_reports import excess_stock
    return _compat(await excess_stock(user, site_id, as_of), "items")


@router.get("/T1-planned-vs-achieved")
async def t1_planned_vs_achieved(site_id: Optional[str] = None, as_of: Optional[str] = None, user: dict = Depends(get_current_user)):
    from wp_progress_reports import planned_vs_achieved
    return _compat(await planned_vs_achieved(user, site_id, as_of), "stages")


@router.get("/T2-slippage")
async def t2_slippage(site_id: Optional[str] = None, as_of: Optional[str] = None, user: dict = Depends(get_current_user)):
    from wp_progress_reports import slippage
    return _compat(await slippage(user, site_id, as_of), "slipping")


@router.get("/M1-target-vs-executed")
async def m1_target_vs_executed(site_id: Optional[str] = None, as_of: Optional[str] = None, user: dict = Depends(get_current_user)):
    from wp_material_reports import target_vs_executed
    return _compat(await target_vs_executed(user, site_id, as_of), "stage_items")


@router.get("/M2-material-by-stage")
async def m2_material_by_stage(site_id: Optional[str] = None, as_of: Optional[str] = None, user: dict = Depends(get_current_user)):
    from wp_material_reports import material_by_stage
    return _compat(await material_by_stage(user, site_id, as_of), "pivot")


@router.get("/M3-monthly-trend")
async def m3_monthly_trend(site_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    from wp_material_reports import monthly_trend
    return _compat(await monthly_trend(user, site_id, date_from, date_to), "months")


# ═══ STAGE-WISE INVENTORY REPORTS (3 new) ═══

@router.get("/R1-stage-stock-summary")
async def r1_stage_stock_summary(site_id: str, user: dict = Depends(get_current_user)):
    """R1: Stage-wise Stock Summary (site+stage+item breakdown)."""
    cid = user["company_id"]
    # Get all stock transactions with stage tagging
    txns = await db.stock_transactions.find(counting({"company_id": cid, "site_id": site_id}), {"_id": 0}).to_list(None)
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id, "is_active": True}, {"_id": 0}).to_list(500)
    stage_map = {s["id"]: s["stage_name"] for s in stages}
    stage_map["unassigned"] = "Unassigned"
    # Aggregate by stage+item
    agg = {}
    for txn in txns:
        for ti in txn.get("items", []):
            sid = ti.get("wp_stage_id") or txn.get("wp_stage_id") or "unassigned"
            iname = ti.get("item_name", "?")
            k = f"{sid}_{iname}"
            if k not in agg:
                agg[k] = {"stage_id": sid, "stage_name": stage_map.get(sid, sid), "item_name": iname,
                          "unit": ti.get("unit", "nos"), "received_qty": 0, "issued_qty": 0, "rate": ti.get("rate", 0)}
            qty = ti.get("quantity", 0)
            if qty > 0: agg[k]["received_qty"] += qty
            else: agg[k]["issued_qty"] += abs(qty)
            agg[k]["rate"] = ti.get("rate", 0) or agg[k]["rate"]
    rows = []
    for v in agg.values():
        avail = v["received_qty"] - v["issued_qty"]
        rows.append({**v, "available_qty": round(avail, 3), "value": round(avail * v["rate"], 2)})
    rows.sort(key=lambda x: (x["stage_name"], x["item_name"]))
    return {"report_name": "R1: Stage-wise Stock Summary", "data": rows}


@router.get("/R2-stage-material-inflow")
async def r2_stage_material_inflow(site_id: str, stage_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    """R2: Stage-wise Material Inflow (bills/challans/transfers grouped by stage)."""
    cid = user["company_id"]
    q = {"company_id": cid, "site_id": site_id}
    if date_from: q["bill_date"] = {"$gte": date_from}
    if date_to: q.setdefault("bill_date", {})["$lte"] = date_to
    bills = await db.bills.find(counting(q), {"_id": 0, "bill_no": 1, "bill_date": 1, "party_name": 1, "line_items": 1}).to_list(None)
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(500)
    stage_map = {s["id"]: s["stage_name"] for s in stages}
    rows = []
    for b in bills:
        for li in b.get("line_items", []):
            sid = li.get("wp_stage_id", "unassigned")
            if stage_id and sid != stage_id: continue
            rows.append({
                "stage_name": stage_map.get(sid, "Unassigned"), "stage_id": sid,
                "bill_no": b.get("bill_no", ""), "bill_date": b.get("bill_date", ""),
                "party_name": b.get("party_name", ""), "item_name": li.get("item_name", ""),
                "quantity": li.get("quantity", 0), "rate": li.get("rate", 0), "amount": li.get("amount", 0),
            })
    rows.sort(key=lambda x: (x["stage_name"], x["bill_date"]))
    return {"report_name": "R2: Stage-wise Material Inflow", "data": rows}


@router.get("/R3-stage-consumption-vs-target")
async def r3_stage_consumption_vs_target(site_id: str, user: dict = Depends(get_current_user)):
    """R3: Stage-wise Consumption vs WP Target (joins WP target with stage-tagged achieved)."""
    cid = user["company_id"]
    materials = await db.wp_stage_material_plan.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    stages = await db.wp_stage.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(500)
    stage_map = {s["id"]: s["stage_name"] for s in stages}
    # Get stage-tagged stock transactions
    txns = await db.stock_transactions.find(counting({"company_id": cid, "site_id": site_id}), {"_id": 0}).to_list(None)
    # Aggregate achieved by stage+item
    achieved = {}
    for txn in txns:
        for ti in txn.get("items", []):
            sid = ti.get("wp_stage_id") or txn.get("wp_stage_id") or "unassigned"
            iid = ti.get("item_id") or ti.get("item_name", "")
            k = f"{sid}_{iid}"
            if k not in achieved: achieved[k] = {"qty": 0, "amt": 0}
            achieved[k]["qty"] += abs(ti.get("quantity", 0))
            achieved[k]["amt"] += abs(ti.get("quantity", 0)) * ti.get("rate", 0)
    # Get site latest rates for amount variance
    rate_cache = {}
    bills = await db.bills.find(counting({"company_id": cid, "site_id": site_id}), {"_id": 0, "line_items": 1, "bill_date": 1}).sort("bill_date", -1).to_list(None)
    for b in bills:
        for li in b.get("line_items", []):
            iid = li.get("item_id") or li.get("item_name", "")
            if iid not in rate_cache: rate_cache[iid] = li.get("rate", 0)
    rows = []
    for m in materials:
        sid = m["stage_id"]
        iid = m.get("item_id") or m.get("item_name", "")
        k = f"{sid}_{iid}"
        ach = achieved.get(k, {"qty": 0, "amt": 0})
        site_rate = rate_cache.get(iid, 0)
        target_amt = m.get("target_qty", 0) * site_rate if site_rate else m.get("target_amt", 0)
        achieved_amt = ach["qty"] * site_rate if site_rate else ach["amt"]
        vq = round(ach["qty"] - m.get("target_qty", 0), 3)
        va = round(achieved_amt - target_amt, 2)
        rows.append({
            "stage_name": stage_map.get(sid, "?"), "item_name": m.get("item_name", ""),
            "uom": m.get("uom", "nos"), "site_rate": site_rate,
            "target_qty": m.get("target_qty", 0), "target_amt": round(target_amt, 2),
            "achieved_qty": round(ach["qty"], 3), "achieved_amt": round(achieved_amt, 2),
            "variance_qty": vq, "variance_amt": va,
            "qty_status": "Excess" if vq > 0 else "Short" if vq < 0 else "OK",
            "amt_status": "Overbudget" if va > 0 else "Underbudget" if va < 0 else "OK",
        })
    return {"report_name": "R3: Stage-wise Consumption vs WP Target", "data": rows}

