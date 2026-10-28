"""
WP Reports — EXACT 10 reports as specified
5 Stock + 2 Timely Execution + 3 Material Consumption
"""
from fastapi import APIRouter, Depends, Query, HTTPException
from typing import Optional
from deps import db, get_current_user
from transaction_queries import assert_site_access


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
            {"id": "S5", "name": "Excess/Dead Stock vs Plan", "endpoint": "/S5-excess-stock"},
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


# ═══ STOCK REPORTS (S1-S5) ═══

@router.get("/S1-stock-vs-planned")
async def s1_stock_vs_planned(site_id: str, user: dict = Depends(get_current_user)):
    """S1: Stock vs Planned Requirement — material-wise, site-wise."""
    cid = user["company_id"]
    d = await _get_wp_data(cid, site_id)
    stock_map = {}
    for s in d["stocks"]:
        k = s.get("item_name", "")
        stock_map[k] = stock_map.get(k, 0) + s.get("quantity", 0)
    # Aggregate target by item
    item_need = {}
    for m in d["materials"]:
        k = m.get("item_name", "")
        if k not in item_need:
            item_need[k] = {"uom": m.get("uom", "nos"), "planned_total": 0, "target_total": 0}
        item_need[k]["planned_total"] += m.get("planned_qty", 0)
        item_need[k]["target_total"] += m.get("target_qty", 0)
    # Executed
    exec_map = {}
    for e in d["executed"]:
        k = e.get("item_name", "")
        exec_map[k] = exec_map.get(k, 0) + e.get("executed_qty", 0)
    rows = []
    for item, need in item_need.items():
        stock = stock_map.get(item, 0)
        executed = exec_map.get(item, 0)
        remaining = max(0, need["target_total"] - executed)
        short_excess = round(stock - remaining, 3)
        days_cover = None
        rows.append({
            "item_name": item, "uom": need["uom"],
            "current_stock": round(stock, 3), "planned_requirement": round(need["planned_total"], 3),
            "target_requirement": round(need["target_total"], 3), "executed_so_far": round(executed, 3),
            "remaining_need": round(max(0, remaining), 3), "short_excess": short_excess,
            "days_cover": days_cover,
            "coverage_basis": "Daily consumption rate not recorded; target coverage is shown separately",
            "status": "Excess" if short_excess > 0 else "Short" if short_excess < 0 else "OK",
        })
    rows.sort(key=lambda x: x["short_excess"])
    return {"report_name": "S1: Stock vs Planned Requirement", "data": rows}


@router.get("/S2-upcoming-need")
async def s2_upcoming_need(site_id: str, window_months: int = 3, user: dict = Depends(get_current_user)):
    """S2: Next 30/60/90 day material need vs stock."""
    cid = user["company_id"]
    d = await _get_wp_data(cid, site_id)
    stock_map = _stock_totals(d["stocks"])
    # Calculate need for next N months based on planned% and target qty
    config = await db.wp_site_config.find_one({"company_id": cid, "site_id": site_id}, {"_id": 0})
    plan_by_stage = {}
    for p in d["plans"]:
        plan_by_stage.setdefault(p["stage_id"], {})[p["month_no"]] = p.get("planned_pct", 0)
    current_month = 1
    if d["achieved"]:
        current_month = max(a["month_no"] for a in d["achieved"]) + 1
    upcoming_months = list(range(current_month, current_month + window_months))
    item_need = {}
    for m in d["materials"]:
        k = m.get("item_name", "")
        sid = m["stage_id"]
        stage_plan = plan_by_stage.get(sid, {})
        pct_upcoming = sum(stage_plan.get(mo, 0) for mo in upcoming_months)
        need = m.get("target_qty", 0) * pct_upcoming / 100
        if k not in item_need:
            item_need[k] = {"uom": m.get("uom", "nos"), "need": 0}
        item_need[k]["need"] += need
    rows = []
    for item, data in item_need.items():
        stock = stock_map.get(item, 0)
        net = round(stock - data["need"], 3)
        rows.append({"item_name": item, "uom": data["uom"], "need_next_window": round(data["need"], 3),
                      "current_stock": round(stock, 3), "net_short": max(0, -net), "surplus": max(0, net),
                      "action": "Procure" if net < 0 else "OK"})
    rows.sort(key=lambda x: x["net_short"], reverse=True)
    return {"report_name": f"S2: Next {window_months*30} Day Need vs Stock", "window_months": window_months, "data": rows}


@router.get("/S3-availability-risk")
async def s3_availability_risk(site_id: str, user: dict = Depends(get_current_user)):
    """S3: Stage-wise material availability risk."""
    cid = user["company_id"]
    d = await _get_wp_data(cid, site_id)
    stock_map = _stock_totals(d["stocks"])
    exec_map = {}
    for e in d["executed"]:
        exec_map.setdefault(e["stage_id"], {}).setdefault(e.get("item_name", ""), 0)
        exec_map[e["stage_id"]][e.get("item_name", "")] += e.get("executed_qty", 0)
    stage_map = {s["id"]: s["stage_name"] for s in d["stages"]}
    rows = []
    for s in d["stages"]:
        s_mats = [m for m in d["materials"] if m["stage_id"] == s["id"]]
        short_items = []
        for m in s_mats:
            k = m.get("item_name", "")
            remaining = m.get("target_qty", 0) - exec_map.get(s["id"], {}).get(k, 0)
            stock = stock_map.get(k, 0)
            if remaining > 0 and stock < remaining:
                short_items.append({"item": k, "need": round(remaining, 1), "stock": round(stock, 1), "gap": round(stock - remaining, 1)})
        short_items.sort(key=lambda x: x["gap"])
        rows.append({"stage_name": s["stage_name"], "stage_id": s["id"], "total_materials": len(s_mats),
                      "critical_count": len(short_items), "top_short": short_items[:10],
                      "risk": "HIGH" if len(short_items) > 3 else "MEDIUM" if short_items else "LOW"})
    return {"report_name": "S3: Stage-wise Material Availability Risk", "data": rows}


@router.get("/S4-movement-variance")
async def s4_movement_variance(site_id: str, user: dict = Depends(get_current_user), date_from: Optional[str] = None, date_to: Optional[str] = None):
    """S4: Stock movement vs plan variance (monthly)."""
    cid = user["company_id"]
    d = await _get_wp_data(cid, site_id)
    config = await db.wp_site_config.find_one({"company_id": cid, "site_id": site_id}, {"_id": 0})
    total_months = config["total_months"] if config else (18 if d["materials"] or d["plans"] else 0)
    plan_by_stage = {}
    for p in d["plans"]:
        plan_by_stage.setdefault(p["stage_id"], {})[p["month_no"]] = p.get("planned_pct", 0)
    # Planned consumption per month = target_amt × planned_pct/100
    monthly = {}
    for m_no in range(1, total_months + 1):
        planned_cost = 0
        for mat in d["materials"]:
            sid = mat["stage_id"]
            pct = plan_by_stage.get(sid, {}).get(m_no, 0)
            planned_cost += mat.get("target_amt", 0) * pct / 100
        monthly[m_no] = {"month": m_no, "planned_consumption": round(planned_cost, 2), "actual_consumption": 0}
    # Actual from stock_transactions by month
    from wp_report_movements import monthly_consumption, selected_month
    for month, actual in (await monthly_consumption(cid, site_id, config, date_from, date_to)).items():
        if month in monthly:
            monthly[month]["actual_consumption"] = actual["amount"]
            monthly[month]["source_ids"] = actual["source_ids"]
    rows = []
    for m_no in range(1, total_months + 1):
        if not selected_month(m_no, config, date_from, date_to):
            continue
        r = monthly.get(m_no, {"month": m_no, "planned_consumption": 0, "actual_consumption": 0})
        r["actual_consumption"] = round(r["actual_consumption"], 2)
        r["variance"] = round(r["actual_consumption"] - r["planned_consumption"], 2)
        rows.append(r)
    return {"report_name": "S4: Stock Movement vs Plan Variance (Monthly)", "data": rows,
            "basis": "Whole-month targets; actual consumption within selected source dates",
            "period": {"from": date_from, "to": date_to}}


@router.get("/S5-excess-stock")
async def s5_excess_stock(site_id: str, user: dict = Depends(get_current_user)):
    """S5: Excess/dead stock vs plan."""
    cid = user["company_id"]
    d = await _get_wp_data(cid, site_id)
    stock_map = _stock_totals(d["stocks"])
    # Total future need per item
    exec_map = {}
    for e in d["executed"]:
        k = e.get("item_name", "")
        exec_map[k] = exec_map.get(k, 0) + e.get("executed_qty", 0)
    item_need = {}
    for m in d["materials"]:
        k = m.get("item_name", "")
        item_need[k] = item_need.get(k, 0) + m.get("target_qty", 0)
    for item in item_need:
        item_need[item] -= exec_map.get(item, 0)
    rows = []
    for item, stock_qty in stock_map.items():
        future_need = max(0, item_need.get(item, 0))
        excess = round(stock_qty - future_need, 3)
        if excess > 0:
            rate = 0
            for s in d["stocks"]:
                if s.get("item_name") == item:
                    rate = s.get("avg_rate", 0); break
            rows.append({"item_name": item, "current_stock": round(stock_qty, 3), "future_need": round(future_need, 3),
                          "excess_qty": excess, "blocked_value": round(excess * rate, 2),
                          "recommendation": "Transfer to another site" if excess > future_need else "Monitor"})
    rows.sort(key=lambda x: -x["blocked_value"])
    return {"report_name": "S5: Excess/Dead Stock vs Plan", "data": rows}


# ═══ TIMELY EXECUTION REPORTS (T1-T2) ═══

@router.get("/T1-planned-vs-achieved")
async def t1_planned_vs_achieved(site_id: str, as_of_month: int = Query(None), user: dict = Depends(get_current_user)):
    """T1: Planned% vs Achieved% (stage-month)."""
    cid = user["company_id"]
    d = await _get_wp_data(cid, site_id)
    config = await db.wp_site_config.find_one({"company_id": cid, "site_id": site_id}, {"_id": 0})
    max_month = as_of_month or (config["total_months"] if config else 18)
    rows = []
    for s in d["stages"]:
        planned_till = sum(p.get("planned_pct", 0) for p in d["plans"] if p["stage_id"] == s["id"] and p["month_no"] <= max_month)
        achieved_till = sum(a.get("achieved_pct", 0) for a in d["achieved"] if a["stage_id"] == s["id"] and a["month_no"] <= max_month)
        gap = round(achieved_till - planned_till, 1)
        rows.append({"stage_name": s["stage_name"], "seq_no": s["seq_no"],
                      "planned_till_pct": round(planned_till, 1), "achieved_till_pct": round(achieved_till, 1),
                      "gap_pct": gap, "status": "On Track" if gap >= 0 else "Delayed"})
    return {"report_name": "T1: Planned% vs Achieved%", "as_of_month": max_month, "data": rows}


@router.get("/T2-slippage")
async def t2_slippage(site_id: str, user: dict = Depends(get_current_user)):
    """T2: Slippage & Critical Stages."""
    cid = user["company_id"]
    d = await _get_wp_data(cid, site_id)
    config = await db.wp_site_config.find_one({"company_id": cid, "site_id": site_id}, {"_id": 0})
    max_month = config["total_months"] if config else 18
    current_month = max(a["month_no"] for a in d["achieved"]) if d["achieved"] else 1
    rows = []
    for s in d["stages"]:
        planned_till = sum(p.get("planned_pct", 0) for p in d["plans"] if p["stage_id"] == s["id"] and p["month_no"] <= current_month)
        achieved_till = sum(a.get("achieved_pct", 0) for a in d["achieved"] if a["stage_id"] == s["id"] and a["month_no"] <= current_month)
        slip = round(achieved_till - planned_till, 1)
        next_target = sum(p.get("planned_pct", 0) for p in d["plans"] if p["stage_id"] == s["id"] and p["month_no"] == current_month + 1)
        if slip < 0:
            rows.append({"stage_name": s["stage_name"], "slip_pct": slip,
                          "next_month_target": next_target,
                          "risk": "CRITICAL" if slip < -20 else "HIGH" if slip < -10 else "MEDIUM"})
    rows.sort(key=lambda x: x["slip_pct"])
    return {"report_name": "T2: Slippage & Critical Stages", "current_month": current_month, "data": rows}


# ═══ MATERIAL CONSUMPTION REPORTS (M1-M3) ═══

@router.get("/M1-target-vs-executed")
async def m1_target_vs_executed(site_id: str, stage_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """M1: Stage-wise material target vs executed (qty + amount)."""
    cid = user["company_id"]
    mq = {"company_id": cid, "site_id": site_id}
    if stage_id: mq["stage_id"] = stage_id
    materials = await db.wp_stage_material_plan.find(mq, {"_id": 0}).to_list(None)
    executed = await db.wp_stage_material_exec.find(mq, {"_id": 0}).to_list(None)
    exec_map = {}
    for e in executed:
        k = f"{e['stage_id']}_{e.get('item_id') or e.get('item_name')}"
        exec_map[k] = {"qty": e.get("executed_qty", 0), "amt": e.get("executed_amt", 0)}
    stage_map = {s["id"]: s["stage_name"] for s in await db.wp_stage.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(500)}
    rows = []
    for m in materials:
        k = f"{m['stage_id']}_{m.get('item_id') or m.get('item_name')}"
        ex = exec_map.get(k, {"qty": 0, "amt": 0})
        vq = round(ex["qty"] - m.get("target_qty", 0), 3)
        va = round(ex["amt"] - m.get("target_amt", 0), 2)
        rows.append({"stage_name": stage_map.get(m["stage_id"], "?"), "item_name": m["item_name"], "uom": m.get("uom", ""),
                      "target_qty": m.get("target_qty", 0), "target_amt": m.get("target_amt", 0),
                      "executed_qty": round(ex["qty"], 3), "executed_amt": round(ex["amt"], 2),
                      "variance_qty": vq, "variance_amt": va,
                      "qty_status": "Excess" if vq > 0 else "Short" if vq < 0 else "OK",
                      "amt_status": "Overbudget" if va > 0 else "Underbudget" if va < 0 else "OK"})
    return {"report_name": "M1: Stage-wise Target vs Executed", "data": rows}


@router.get("/M2-material-by-stage")
async def m2_material_by_stage(site_id: str, item_name: Optional[str] = None, user: dict = Depends(get_current_user)):
    """M2: Material-wise consumption by stage (pivot)."""
    cid = user["company_id"]
    executed = await db.wp_stage_material_exec.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
    stage_map = {s["id"]: s["stage_name"] for s in await db.wp_stage.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(500)}
    # Pivot: item → {stage: qty}
    pivot = {}
    for e in executed:
        iname = e.get("item_name", "")
        if item_name and iname != item_name:
            continue
        sname = stage_map.get(e["stage_id"], "?")
        if iname not in pivot:
            pivot[iname] = {"item_name": iname, "stages": {}, "total_qty": 0, "total_amt": 0}
        pivot[iname]["stages"][sname] = pivot[iname]["stages"].get(sname, 0) + e.get("executed_qty", 0)
        pivot[iname]["total_qty"] += e.get("executed_qty", 0)
        pivot[iname]["total_amt"] += e.get("executed_amt", 0)
    rows = sorted(pivot.values(), key=lambda x: -x["total_qty"])
    return {"report_name": "M2: Material-wise Consumption by Stage", "data": rows}


@router.get("/M3-monthly-trend")
async def m3_monthly_trend(site_id: str, user: dict = Depends(get_current_user), date_from: Optional[str] = None, date_to: Optional[str] = None):
    """M3: Monthly consumption trend vs target."""
    cid = user["company_id"]
    d = await _get_wp_data(cid, site_id)
    config = await db.wp_site_config.find_one({"company_id": cid, "site_id": site_id}, {"_id": 0})
    total_months = config["total_months"] if config else (18 if d["materials"] or d["plans"] else 0)
    plan_by_stage = {}
    for p in d["plans"]:
        plan_by_stage.setdefault(p["stage_id"], {})[p["month_no"]] = p.get("planned_pct", 0)
    # Monthly target consumption
    monthly = {}
    for m_no in range(1, total_months + 1):
        target_amt = 0
        for mat in d["materials"]:
            sid = mat["stage_id"]
            pct = plan_by_stage.get(sid, {}).get(m_no, 0)
            target_amt += mat.get("target_amt", 0) * pct / 100
        monthly[m_no] = {"month": m_no, "target_consumption": round(target_amt, 2), "executed_consumption": 0}
    # Executed by month from exec records
    from wp_report_movements import monthly_consumption, selected_month
    for month, actual in (await monthly_consumption(cid, site_id, config, date_from, date_to)).items():
        if month in monthly:
            monthly[month]["executed_consumption"] = actual["amount"]
            monthly[month]["source_ids"] = actual["source_ids"]
    rows = []
    for m_no in range(1, total_months + 1):
        if not selected_month(m_no, config, date_from, date_to):
            continue
        r = monthly[m_no]
        r["executed_consumption"] = round(r["executed_consumption"], 2)
        r["variance"] = round(r["executed_consumption"] - r["target_consumption"], 2)
        rows.append(r)
    return {"report_name": "M3: Monthly Consumption Trend vs Target", "data": rows,
            "basis": "Whole-month targets; actual consumption within selected source dates",
            "period": {"from": date_from, "to": date_to}}


# ═══ STAGE-WISE INVENTORY REPORTS (3 new) ═══

@router.get("/R1-stage-stock-summary")
async def r1_stage_stock_summary(site_id: str, user: dict = Depends(get_current_user)):
    """R1: Stage-wise Stock Summary (site+stage+item breakdown)."""
    cid = user["company_id"]
    # Get all stock transactions with stage tagging
    txns = await db.stock_transactions.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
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
    bills = await db.bills.find(q, {"_id": 0, "bill_no": 1, "bill_date": 1, "party_name": 1, "line_items": 1}).to_list(None)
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
    txns = await db.stock_transactions.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(None)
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
    bills = await db.bills.find({"company_id": cid, "site_id": site_id}, {"_id": 0, "line_items": 1, "bill_date": 1}).sort("bill_date", -1).to_list(None)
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

