"""
Work Programme Reports — 15 reports across 5 categories
All under /api/wp-reports/*
EVM metrics: SPI, CPI, EV, PV, AC with exact formulas from plan
"""
from fastapi import APIRouter, Depends, Query
from typing import Optional
from datetime import datetime, timezone

from deps import db, get_current_user

router = APIRouter(prefix="/api/wp-reports", tags=["WP Reports"])


async def _get_site_wp_data(cid, site_id):
    """Bulk fetch all WP data for a site — single pass, no N+1."""
    stages = await db.wp_stages.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("sequence", 1).to_list(500)
    stage_ids = [s["id"] for s in stages]
    plans = await db.wp_month_plans.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    boq = await db.wp_boq_items.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(5000)
    expected = await db.wp_expected_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    targets = await db.wp_target_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    achieved = await db.wp_achieved_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    return {"stages": stages, "plans": plans, "boq": boq, "expected": expected, "targets": targets, "achieved": achieved}


def _safe_div(a, b):
    return round(a / b, 4) if b and b != 0 else 0


# ═══ CATALOG ═══

@router.get("/catalog")
async def wp_report_catalog(user: dict = Depends(get_current_user)):
    return {"sections": [
        {"id": "progress", "name": "Progress Reports", "reports": [
            {"id": "site-progress", "name": "Site Progress Dashboard", "endpoint": "/site-progress"},
            {"id": "stage-progress", "name": "Stage Progress Detail", "endpoint": "/stage-progress"},
            {"id": "delay-analysis", "name": "Delay Analysis", "endpoint": "/delay-analysis"},
        ]},
        {"id": "materials", "name": "Material Reports", "reports": [
            {"id": "boq-vs-actual", "name": "BOQ vs Actual Variance", "endpoint": "/boq-vs-actual"},
            {"id": "monthly-material-usage", "name": "Monthly Material Usage", "endpoint": "/monthly-material-usage"},
            {"id": "material-efficiency", "name": "Material Efficiency (Yield)", "endpoint": "/material-efficiency"},
        ]},
        {"id": "financial", "name": "Financial Reports", "reports": [
            {"id": "earned-value", "name": "Earned Value Management (EVM)", "endpoint": "/earned-value"},
            {"id": "site-margin-impact", "name": "Site Margin Impact", "endpoint": "/site-margin-impact"},
            {"id": "cashflow-forecast", "name": "Cashflow Forecast", "endpoint": "/cashflow-forecast"},
        ]},
        {"id": "inventory", "name": "Inventory Reports", "reports": [
            {"id": "inventory-reconciliation", "name": "Inventory Reconciliation", "endpoint": "/inventory-reconciliation"},
            {"id": "stock-vs-plan", "name": "Stock vs Plan Requirements", "endpoint": "/stock-vs-plan"},
            {"id": "supplier-performance", "name": "Supplier Performance", "endpoint": "/supplier-performance"},
        ]},
        {"id": "executive", "name": "Executive Reports", "reports": [
            {"id": "kpi-dashboard", "name": "KPI Dashboard", "endpoint": "/kpi-dashboard"},
            {"id": "multi-site-portfolio", "name": "Multi-Site Portfolio", "endpoint": "/multi-site-portfolio"},
            {"id": "stage-burn-rate", "name": "Stage Burn Rate", "endpoint": "/stage-burn-rate"},
        ]},
    ]}


# ═══ 1. SITE PROGRESS ═══

@router.get("/site-progress")
async def site_progress(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    data = await _get_site_wp_data(cid, site_id)
    stages = data["stages"]
    plans = data["plans"]
    total_stages = len(stages)
    completed = sum(1 for s in stages if s["status"] == "completed")
    in_progress = sum(1 for s in stages if s["status"] == "in_progress")
    blocked = sum(1 for s in stages if s["status"] == "blocked")
    overall = sum(s.get("overall_percent_complete", 0) for s in stages) / total_stages if total_stages else 0
    # Per-stage progress
    stage_rows = []
    for s in stages:
        s_plans = [p for p in plans if p["stage_id"] == s["id"]]
        planned = sum(p.get("planned_percent", 0) for p in s_plans)
        actual = sum(p.get("actual_percent", 0) for p in s_plans)
        stage_rows.append({"name": s["name"], "sequence": s["sequence"], "status": s["status"],
                           "planned_percent": planned, "actual_percent": actual,
                           "boq_value": s.get("total_boq_value", 0), "color": s.get("color", "#3b82f6")})
    return {"report_name": "Site Progress Dashboard", "total_stages": total_stages,
            "completed": completed, "in_progress": in_progress, "blocked": blocked,
            "overall_percent": round(overall, 1), "stages": stage_rows}


# ═══ 2. STAGE PROGRESS ═══

@router.get("/stage-progress")
async def stage_progress(site_id: str, stage_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid, "site_id": site_id}
    if stage_id: q["stage_id"] = stage_id
    plans = await db.wp_month_plans.find(q, {"_id": 0}).sort("month_index", 1).to_list(5000)
    stages = await db.wp_stages.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(500)
    stage_map = {s["id"]: s["name"] for s in stages}
    rows = []
    for p in plans:
        deviation = p.get("actual_percent", 0) - p.get("planned_percent", 0)
        rows.append({"stage_name": stage_map.get(p["stage_id"], "?"), "stage_id": p["stage_id"],
                      "month_index": p["month_index"], "month_label": p.get("month_label", ""),
                      "planned": p.get("planned_percent", 0), "actual": p.get("actual_percent", 0),
                      "deviation": round(deviation, 1), "status": p.get("status", "upcoming")})
    return {"report_name": "Stage Progress Detail", "data": rows}


# ═══ 3. DELAY ANALYSIS ═══

@router.get("/delay-analysis")
async def delay_analysis(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stages = await db.wp_stages.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).sort("sequence", 1).to_list(500)
    plans = await db.wp_month_plans.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    delayed = []
    for s in stages:
        s_plans = [p for p in plans if p["stage_id"] == s["id"]]
        total_planned = sum(p.get("planned_percent", 0) for p in s_plans)
        total_actual = sum(p.get("actual_percent", 0) for p in s_plans)
        if total_planned > 0 and total_actual < total_planned * 0.9:
            gap = total_planned - total_actual
            delayed.append({"name": s["name"], "stage_id": s["id"], "sequence": s["sequence"],
                           "planned": total_planned, "actual": total_actual, "gap": round(gap, 1),
                           "status": s["status"]})
    return {"report_name": "Delay Analysis", "delayed_stages": delayed, "total_delayed": len(delayed)}


# ═══ 4. BOQ VS ACTUAL ═══

@router.get("/boq-vs-actual")
async def boq_vs_actual(site_id: str, stage_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    bq = {"company_id": cid, "site_id": site_id}
    if stage_id: bq["stage_id"] = stage_id
    boq_items = await db.wp_boq_items.find(bq, {"_id": 0}).to_list(5000)
    achieved = await db.wp_achieved_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    # Aggregate achieved by boq_item_id
    ach_map = {}
    for a in achieved:
        bid = a.get("boq_item_id", "")
        if bid not in ach_map: ach_map[bid] = {"qty": 0, "cost": 0}
        ach_map[bid]["qty"] += a.get("achieved_qty", 0)
        ach_map[bid]["cost"] += a.get("achieved_cost", 0)
    rows = []
    total_boq = 0; total_actual = 0
    for b in boq_items:
        ach = ach_map.get(b["id"], {"qty": 0, "cost": 0})
        var_qty = b["quantity"] - ach["qty"]
        var_cost = b["total_cost"] - ach["cost"]
        var_pct = _safe_div(var_cost, b["total_cost"]) * 100
        total_boq += b["total_cost"]; total_actual += ach["cost"]
        rows.append({"item_name": b["item_name"], "unit": b["unit"], "category": b.get("category", ""),
                      "boq_qty": b["quantity"], "boq_cost": b["total_cost"],
                      "actual_qty": round(ach["qty"], 3), "actual_cost": round(ach["cost"], 2),
                      "variance_qty": round(var_qty, 3), "variance_cost": round(var_cost, 2),
                      "variance_pct": round(var_pct, 1)})
    return {"report_name": "BOQ vs Actual Variance", "data": rows,
            "totals": {"boq": total_boq, "actual": total_actual, "variance": total_boq - total_actual}}


# ═══ 5. MONTHLY MATERIAL USAGE ═══

@router.get("/monthly-material-usage")
async def monthly_material_usage(site_id: str, item_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    eq = {"company_id": cid, "site_id": site_id}
    if item_id: eq["item_id"] = item_id
    expected = await db.wp_expected_materials.find(eq, {"_id": 0}).to_list(50000)
    targets = await db.wp_target_materials.find(eq, {"_id": 0}).to_list(50000)
    achieved = await db.wp_achieved_materials.find(eq, {"_id": 0}).to_list(50000)
    # Group by month
    months = {}
    for e in expected:
        mi = e["month_index"]
        if mi not in months: months[mi] = {"month_index": mi, "month_label": e.get("month_label", ""), "expected_qty": 0, "expected_cost": 0, "target_qty": 0, "target_cost": 0, "achieved_qty": 0, "achieved_cost": 0}
        months[mi]["expected_qty"] += e.get("expected_qty", 0)
        months[mi]["expected_cost"] += e.get("expected_cost", 0)
    for t in targets:
        mi = t["month_index"]
        if mi not in months: months[mi] = {"month_index": mi, "month_label": t.get("month_label", ""), "expected_qty": 0, "expected_cost": 0, "target_qty": 0, "target_cost": 0, "achieved_qty": 0, "achieved_cost": 0}
        months[mi]["target_qty"] += t.get("target_qty", 0)
        months[mi]["target_cost"] += t.get("target_cost", 0)
    for a in achieved:
        mi = a["month_index"]
        if mi not in months: months[mi] = {"month_index": mi, "month_label": a.get("month_label", ""), "expected_qty": 0, "expected_cost": 0, "target_qty": 0, "target_cost": 0, "achieved_qty": 0, "achieved_cost": 0}
        months[mi]["achieved_qty"] += a.get("achieved_qty", 0)
        months[mi]["achieved_cost"] += a.get("achieved_cost", 0)
    rows = sorted(months.values(), key=lambda x: x["month_index"])
    return {"report_name": "Monthly Material Usage", "data": rows}


# ═══ 6. MATERIAL EFFICIENCY ═══

@router.get("/material-efficiency")
async def material_efficiency(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    expected = await db.wp_expected_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    achieved = await db.wp_achieved_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    # Group by item
    exp_by_item = {}
    for e in expected:
        k = e.get("item_name", "")
        if k not in exp_by_item: exp_by_item[k] = {"unit": e.get("unit", ""), "qty": 0, "cost": 0}
        exp_by_item[k]["qty"] += e.get("expected_qty", 0)
        exp_by_item[k]["cost"] += e.get("expected_cost", 0)
    ach_by_item = {}
    for a in achieved:
        k = a.get("item_name", "")
        if k not in ach_by_item: ach_by_item[k] = {"qty": 0, "cost": 0}
        ach_by_item[k]["qty"] += a.get("achieved_qty", 0)
        ach_by_item[k]["cost"] += a.get("achieved_cost", 0)
    rows = []
    for item_name, exp in exp_by_item.items():
        ach = ach_by_item.get(item_name, {"qty": 0, "cost": 0})
        yield_var = _safe_div(exp["qty"] - ach["qty"], exp["qty"]) * 100
        yield_pct = _safe_div(ach["qty"], exp["qty"]) * 100
        rows.append({"item_name": item_name, "unit": exp["unit"],
                      "expected_qty": round(exp["qty"], 3), "achieved_qty": round(ach["qty"], 3),
                      "variance_qty": round(exp["qty"] - ach["qty"], 3),
                      "yield_variance_pct": round(yield_var, 1), "yield_pct": round(yield_pct, 1)})
    rows.sort(key=lambda x: abs(x["yield_variance_pct"]), reverse=True)
    return {"report_name": "Material Efficiency (Yield Variance)", "data": rows}


# ═══ 7. EARNED VALUE MANAGEMENT ═══

@router.get("/earned-value")
async def earned_value(site_id: str, user: dict = Depends(get_current_user)):
    """EV, PV, AC, SPI, CPI, SV, CV per month — exact formulas from plan."""
    cid = user["company_id"]
    data = await _get_site_wp_data(cid, site_id)
    stages = data["stages"]; plans = data["plans"]; boq = data["boq"]; achieved = data["achieved"]
    # BAC = total BOQ budget
    bac = sum(b.get("total_cost", 0) for b in boq)
    # BOQ per stage
    boq_by_stage = {}
    for b in boq:
        sid = b["stage_id"]
        boq_by_stage[sid] = boq_by_stage.get(sid, 0) + b.get("total_cost", 0)
    # Achieved cost per month
    ach_by_month = {}
    for a in achieved:
        mi = a["month_index"]
        ach_by_month[mi] = ach_by_month.get(mi, 0) + a.get("achieved_cost", 0)
    # Calculate per month
    months = sorted(set(p["month_index"] for p in plans))
    rows = []
    cum_pv = 0; cum_ev = 0; cum_ac = 0
    for mi in months:
        m_plans = [p for p in plans if p["month_index"] == mi]
        ml = m_plans[0].get("month_label", f"M{mi}") if m_plans else f"M{mi}"
        # PV = SUM(boq_cost × planned_percent / 100) for this month
        pv_month = sum(boq_by_stage.get(p["stage_id"], 0) * p.get("planned_percent", 0) / 100 for p in m_plans)
        # EV = SUM(boq_cost × actual_percent / 100) for this month
        ev_month = sum(boq_by_stage.get(p["stage_id"], 0) * p.get("actual_percent", 0) / 100 for p in m_plans)
        # AC = actual cost from achieved
        ac_month = ach_by_month.get(mi, 0)
        cum_pv += pv_month; cum_ev += ev_month; cum_ac += ac_month
        spi = _safe_div(cum_ev, cum_pv)
        cpi = _safe_div(cum_ev, cum_ac)
        sv = cum_ev - cum_pv
        cv = cum_ev - cum_ac
        eac = _safe_div(bac, cpi) if cpi > 0 else bac
        rows.append({"month_index": mi, "month_label": ml,
                      "pv": round(pv_month, 2), "ev": round(ev_month, 2), "ac": round(ac_month, 2),
                      "cum_pv": round(cum_pv, 2), "cum_ev": round(cum_ev, 2), "cum_ac": round(cum_ac, 2),
                      "spi": round(spi, 4), "cpi": round(cpi, 4),
                      "sv": round(sv, 2), "cv": round(cv, 2), "eac": round(eac, 2)})
    return {"report_name": "Earned Value Management", "bac": bac, "data": rows,
            "current": rows[-1] if rows else {}}


# ═══ 8. SITE MARGIN IMPACT ═══

@router.get("/site-margin-impact")
async def site_margin_impact(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    data = await _get_site_wp_data(cid, site_id)
    boq_total = sum(b.get("total_cost", 0) for b in data["boq"])
    achieved_total = sum(a.get("achieved_cost", 0) for a in data["achieved"])
    expected_total = sum(e.get("expected_cost", 0) for e in data["expected"])
    receipts = await db.govt_receipts.find({"company_id": cid, "site_id": site_id}, {"_id": 0, "gross_amount": 1, "net_amount": 1}).to_list(5000)
    revenue = sum(r.get("net_amount", 0) for r in receipts)
    planned_margin = revenue - boq_total
    actual_margin = revenue - achieved_total
    return {"report_name": "Site Margin Impact", "revenue": revenue, "boq_cost": boq_total,
            "expected_cost": expected_total, "actual_cost": achieved_total,
            "planned_margin": planned_margin, "actual_margin": actual_margin,
            "margin_impact": actual_margin - planned_margin,
            "planned_margin_pct": round(_safe_div(planned_margin, revenue) * 100, 1),
            "actual_margin_pct": round(_safe_div(actual_margin, revenue) * 100, 1)}


# ═══ 9. CASHFLOW FORECAST ═══

@router.get("/cashflow-forecast")
async def cashflow_forecast(site_id: str, months_ahead: int = 6, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    expected = await db.wp_expected_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    achieved = await db.wp_achieved_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    forecast_by_month = {}
    for e in expected:
        mi = e["month_index"]
        if mi not in forecast_by_month: forecast_by_month[mi] = {"month_label": e.get("month_label", ""), "forecast": 0, "actual": 0}
        forecast_by_month[mi]["forecast"] += e.get("expected_cost", 0)
    for a in achieved:
        mi = a["month_index"]
        if mi not in forecast_by_month: forecast_by_month[mi] = {"month_label": a.get("month_label", ""), "forecast": 0, "actual": 0}
        forecast_by_month[mi]["actual"] += a.get("achieved_cost", 0)
    rows = [{"month_index": k, **v} for k, v in sorted(forecast_by_month.items())]
    return {"report_name": "Cashflow Forecast", "data": rows}


# ═══ 10. INVENTORY RECONCILIATION ═══

@router.get("/inventory-reconciliation")
async def inventory_reconciliation(site_id: str, month_label: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid, "site_id": site_id}
    if month_label: q["month_label"] = month_label
    achieved = await db.wp_achieved_materials.find(q, {"_id": 0}).to_list(50000)
    total = len(achieved)
    reconciled = sum(1 for a in achieved if a.get("reconciled"))
    high_var = [a for a in achieved if abs(a.get("variance_pct", 0)) > 5]
    return {"report_name": "Inventory Reconciliation", "total": total, "reconciled": reconciled,
            "unreconciled": total - reconciled, "high_variance_count": len(high_var),
            "pct_reconciled": round(_safe_div(reconciled, total) * 100, 1),
            "high_variance_items": high_var[:20]}


# ═══ 11. STOCK VS PLAN ═══

@router.get("/stock-vs-plan")
async def stock_vs_plan(site_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    expected = await db.wp_expected_materials.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(50000)
    stocks = await db.inventory_stock.find({"company_id": cid, "site_id": site_id}, {"_id": 0}).to_list(5000)
    stock_map = {s.get("item_name", ""): s.get("quantity", 0) for s in stocks}
    # Aggregate upcoming expected by item
    upcoming = {}
    for e in expected:
        k = e.get("item_name", "")
        if k not in upcoming: upcoming[k] = {"unit": e.get("unit", ""), "needed": 0}
        upcoming[k]["needed"] += e.get("expected_qty", 0)
    rows = []
    for item, data in upcoming.items():
        on_hand = stock_map.get(item, 0)
        shortfall = data["needed"] - on_hand
        rows.append({"item_name": item, "unit": data["unit"], "on_hand": round(on_hand, 3),
                      "needed": round(data["needed"], 3), "shortfall": round(max(0, shortfall), 3),
                      "status": "OK" if shortfall <= 0 else "SHORTFALL"})
    rows.sort(key=lambda x: -x["shortfall"])
    return {"report_name": "Stock vs Plan Requirements", "data": rows,
            "shortfall_count": sum(1 for r in rows if r["status"] == "SHORTFALL")}


# ═══ 12. SUPPLIER PERFORMANCE ═══

@router.get("/supplier-performance")
async def supplier_performance(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    bills = await db.bills.find({"company_id": cid, "party_type": "supplier"}, {"_id": 0, "party_id": 1, "party_name": 1, "grand_total": 1, "bill_date": 1, "created_at": 1}).to_list(10000)
    challans = await db.challans.find({"company_id": cid, "party_type": "supplier"}, {"_id": 0, "party_id": 1, "challan_date": 1}).to_list(10000)
    from collections import defaultdict
    by_supplier = defaultdict(lambda: {"name": "", "bills": 0, "total": 0, "challans": 0, "avg_bill": 0})
    for b in bills:
        pid = b.get("party_id", "")
        by_supplier[pid]["name"] = b.get("party_name", pid)
        by_supplier[pid]["bills"] += 1
        by_supplier[pid]["total"] += b.get("grand_total", 0)
    for c in challans:
        pid = c.get("party_id", "")
        by_supplier[pid]["challans"] += 1
    rows = []
    for pid, data in by_supplier.items():
        data["avg_bill"] = round(_safe_div(data["total"], data["bills"]), 2)
        data["party_id"] = pid
        rows.append(data)
    rows.sort(key=lambda x: -x["total"])
    return {"report_name": "Supplier Performance", "data": rows[:50]}


# ═══ 13. KPI DASHBOARD ═══

@router.get("/kpi-dashboard")
async def kpi_dashboard(site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if site_id:
        sites = [await db.sites.find_one({"id": site_id, "company_id": cid}, {"_id": 0})]
    else:
        sites = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)
    kpis = {}
    total_boq = 0; total_achieved = 0; total_expected = 0
    total_stages = 0; completed_stages = 0; delayed_stages = 0
    for site in sites:
        if not site: continue
        sid = site["id"]
        stages = await db.wp_stages.find({"company_id": cid, "site_id": sid}, {"_id": 0}).to_list(500)
        boq = await db.wp_boq_items.find({"company_id": cid, "site_id": sid}, {"_id": 0, "total_cost": 1}).to_list(5000)
        achieved = await db.wp_achieved_materials.find({"company_id": cid, "site_id": sid}, {"_id": 0, "achieved_cost": 1}).to_list(50000)
        expected = await db.wp_expected_materials.find({"company_id": cid, "site_id": sid}, {"_id": 0, "expected_cost": 1}).to_list(50000)
        total_boq += sum(b.get("total_cost", 0) for b in boq)
        total_achieved += sum(a.get("achieved_cost", 0) for a in achieved)
        total_expected += sum(e.get("expected_cost", 0) for e in expected)
        total_stages += len(stages)
        completed_stages += sum(1 for s in stages if s["status"] == "completed")
        delayed_stages += sum(1 for s in stages if s["status"] == "blocked")
    spi = _safe_div(total_achieved, total_expected) if total_expected else 1
    cpi = _safe_div(total_boq * (total_achieved / total_expected if total_expected else 0), total_achieved) if total_achieved else 1
    return {"report_name": "KPI Dashboard", "kpis": {
        "total_stages": total_stages, "completed_stages": completed_stages, "delayed_stages": delayed_stages,
        "total_boq": round(total_boq, 2), "total_achieved": round(total_achieved, 2),
        "total_expected": round(total_expected, 2),
        "spi": round(spi, 4), "cpi": round(cpi, 4),
        "yield_variance_pct": round(_safe_div(total_expected - total_achieved, total_expected) * 100, 1),
        "completion_pct": round(_safe_div(completed_stages, total_stages) * 100, 1),
    }}


# ═══ 14. MULTI-SITE PORTFOLIO ═══

@router.get("/multi-site-portfolio")
async def multi_site_portfolio(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    sites = await db.sites.find({"company_id": cid, "status": "active"}, {"_id": 0}).to_list(500)
    rows = []
    for site in sites:
        sid = site["id"]
        stages = await db.wp_stages.find({"company_id": cid, "site_id": sid}, {"_id": 0}).to_list(500)
        if not stages: continue
        boq = await db.wp_boq_items.find({"company_id": cid, "site_id": sid}, {"_id": 0, "total_cost": 1}).to_list(5000)
        total_boq = sum(b.get("total_cost", 0) for b in boq)
        overall_pct = sum(s.get("overall_percent_complete", 0) for s in stages) / len(stages)
        completed = sum(1 for s in stages if s["status"] == "completed")
        delayed = sum(1 for s in stages if s["status"] == "blocked")
        rows.append({"site_name": site["name"], "site_id": sid, "stages": len(stages),
                      "completed": completed, "delayed": delayed, "boq_value": total_boq,
                      "overall_pct": round(overall_pct, 1)})
    rows.sort(key=lambda x: -x["overall_pct"])
    return {"report_name": "Multi-Site Portfolio", "data": rows}


# ═══ 15. STAGE BURN RATE ═══

@router.get("/stage-burn-rate")
async def stage_burn_rate(site_id: str, stage_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    stage = await db.wp_stages.find_one({"id": stage_id, "company_id": cid}, {"_id": 0})
    if not stage: return {"error": "Stage not found"}
    plans = await db.wp_month_plans.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).sort("month_index", 1).to_list(100)
    achieved = await db.wp_achieved_materials.find({"company_id": cid, "stage_id": stage_id}, {"_id": 0}).to_list(50000)
    boq_total = stage.get("total_boq_value", 0)
    ach_by_month = {}
    for a in achieved:
        mi = a["month_index"]
        ach_by_month[mi] = ach_by_month.get(mi, 0) + a.get("achieved_cost", 0)
    rows = []
    cum_cost = 0; cum_pct = 0
    for p in plans:
        mi = p["month_index"]
        cost = ach_by_month.get(mi, 0)
        cum_cost += cost
        cum_pct += p.get("actual_percent", 0)
        burn_rate = _safe_div(cum_cost, cum_pct) if cum_pct > 0 else 0
        rows.append({"month_index": mi, "month_label": p.get("month_label", ""),
                      "planned_pct": p.get("planned_percent", 0), "actual_pct": p.get("actual_percent", 0),
                      "month_cost": round(cost, 2), "cumulative_cost": round(cum_cost, 2),
                      "burn_rate_per_pct": round(burn_rate, 2)})
    return {"report_name": "Stage Burn Rate", "stage_name": stage["name"], "boq_total": boq_total, "data": rows}
