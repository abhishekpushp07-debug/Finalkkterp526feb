"""
FD & BG Reports (6) + P2 Reports (5) = 11 new reports.
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timedelta, timezone
from collections import defaultdict

from deps import db, get_current_user

router = APIRouter(prefix="/api/fd-bg-reports", tags=["FD & BG Reports"])


def _parse(val):
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


# ═══════════════════════════════════════
# FD REPORTS
# ═══════════════════════════════════════

@router.get("/fd-summary")
async def fd_summary(site_ids: Optional[str] = None, bank_ids: Optional[str] = None,
                     status: Optional[str] = None, date_from: Optional[str] = None,
                     date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid}
    sites = _parse(site_ids)
    banks = _parse(bank_ids)
    if sites: q["site_id"] = {"$in": sites}
    if banks: q["bank_account_id"] = {"$in": banks}
    if status and status != "all": q["status"] = status
    if date_from: q["start_date"] = {"$gte": date_from}
    if date_to: q.setdefault("start_date", {})["$lte"] = date_to

    fds = await db.fd_master.find(q, {"_id": 0}).to_list(None)
    active = [f for f in fds if f["status"] == "ACTIVE"]
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    d30 = (datetime.now(timezone.utc) + timedelta(days=30)).strftime("%Y-%m-%d")
    maturing_30 = [f for f in active if f.get("maturity_date", "9999") <= d30]
    closed_period = [f for f in fds if f["status"] in ("CLOSED", "MATURED", "BROKEN")]

    by_site = defaultdict(lambda: {"active_count": 0, "active_principal": 0, "next_maturity": "", "bank": ""})
    for f in active:
        k = f.get("site_name", "Unknown")
        by_site[k]["active_count"] += 1
        by_site[k]["active_principal"] += f.get("principal_amount", 0)
        by_site[k]["bank"] = f.get("bank_name", "")
        md = f.get("maturity_date", "")
        if md and (not by_site[k]["next_maturity"] or md < by_site[k]["next_maturity"]):
            by_site[k]["next_maturity"] = md

    return {
        "report_name": "FD Summary",
        "tiles": {"total_principal": sum(f.get("principal_amount", 0) for f in active), "active_count": len(active), "maturing_30_days": len(maturing_30), "closed_this_period": len(closed_period)},
        "data": sorted([{"site": k, "bank": v["bank"], "active_count": v["active_count"], "active_principal": v["active_principal"], "next_maturity": v["next_maturity"]} for k, v in by_site.items()], key=lambda x: x["active_principal"], reverse=True),
    }


@router.get("/fd-maturity")
async def fd_maturity(site_ids: Optional[str] = None, date_from: Optional[str] = None,
                      date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid, "status": "ACTIVE"}
    sites = _parse(site_ids)
    if sites: q["site_id"] = {"$in": sites}
    fds = await db.fd_master.find(q, {"_id": 0}).to_list(None)

    today = datetime.now(timezone.utc)
    d7 = (today + timedelta(days=7)).strftime("%Y-%m-%d")
    d30 = (today + timedelta(days=30)).strftime("%Y-%m-%d")
    d90 = (today + timedelta(days=90)).strftime("%Y-%m-%d")
    today_s = today.strftime("%Y-%m-%d")

    data = []
    for f in fds:
        md = f.get("maturity_date", "9999-12-31")
        try:
            days_left = (datetime.strptime(md[:10], "%Y-%m-%d") - today).days
        except Exception:
            days_left = 9999
        data.append({"fd_no": f["fd_number"], "site": f.get("site_name", ""), "bank": f.get("bank_name", ""), "principal": f.get("principal_amount", 0), "maturity_date": md, "days_left": max(0, days_left)})

    data.sort(key=lambda x: x["days_left"])
    return {
        "report_name": "FD Maturity Calendar",
        "tiles": {"maturing_7d": len([d for d in data if d["days_left"] <= 7]), "maturing_30d": len([d for d in data if d["days_left"] <= 30]), "maturing_90d": len([d for d in data if d["days_left"] <= 90])},
        "data": data,
    }


@router.get("/fd-ledger")
async def fd_ledger(site_ids: Optional[str] = None, date_from: Optional[str] = None,
                    date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid}
    sites = _parse(site_ids)
    if sites: q["site_id"] = {"$in": sites}
    if date_from: q["start_date"] = {"$gte": date_from}
    if date_to: q.setdefault("start_date", {})["$lte"] = date_to
    fds = await db.fd_master.find(q, {"_id": 0}).to_list(None)

    created_total = sum(f.get("principal_amount", 0) for f in fds)
    closed_total = sum(f.get("amount_received", 0) for f in fds if f["status"] in ("CLOSED", "MATURED", "BROKEN"))

    data = []
    for f in fds:
        if f["status"] == "ACTIVE":
            data.append({"date": f["start_date"], "site": f.get("site_name", ""), "bank": f.get("bank_name", ""), "fd_no": f["fd_number"], "in_close": 0, "out_create": f["principal_amount"]})
        else:
            data.append({"date": f.get("close_date", f["start_date"]), "site": f.get("site_name", ""), "bank": f.get("bank_name", ""), "fd_no": f["fd_number"], "in_close": f.get("amount_received", 0), "out_create": 0})

    data.sort(key=lambda x: x["date"], reverse=True)
    return {
        "report_name": "FD Ledger (In/Out)",
        "tiles": {"created_amount": created_total, "closed_amount": closed_total, "net_blocked": created_total - closed_total},
        "data": data,
    }


# ═══════════════════════════════════════
# BG REPORTS
# ═══════════════════════════════════════

@router.get("/bg-summary")
async def bg_summary(site_ids: Optional[str] = None, bank_ids: Optional[str] = None,
                     status: Optional[str] = None, date_from: Optional[str] = None,
                     date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid}
    sites = _parse(site_ids)
    banks = _parse(bank_ids)
    if sites: q["site_id"] = {"$in": sites}
    if banks: q["bank_account_id"] = {"$in": banks}
    if status and status != "all": q["status"] = status
    if date_from: q["issue_date"] = {"$gte": date_from}
    if date_to: q.setdefault("issue_date", {})["$lte"] = date_to
    bgs = await db.bg_master.find(q, {"_id": 0}).to_list(None)

    active = [b for b in bgs if b["status"] == "ACTIVE"]
    total_charges = sum(b.get("total_charges", 0) for b in bgs)

    data = [{"bg_no": b["bg_number"], "site": b.get("site_name", ""), "bank": b.get("bank_name", ""), "bg_amount": b["bg_amount"], "charges": b.get("total_charges", 0), "status": b["status"]} for b in bgs]
    data.sort(key=lambda x: x["bg_amount"], reverse=True)

    return {
        "report_name": "BG Summary",
        "tiles": {"active_count": len(active), "total_bg_amount": sum(b["bg_amount"] for b in active), "total_charges": total_charges},
        "data": data,
    }


@router.get("/bg-charges")
async def bg_charges_register(site_ids: Optional[str] = None, date_from: Optional[str] = None,
                               date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid}
    sites = _parse(site_ids)
    if sites: q["site_id"] = {"$in": sites}
    if date_from: q["charge_date"] = {"$gte": date_from}
    if date_to: q.setdefault("charge_date", {})["$lte"] = date_to
    charges = await db.bg_charges.find(q, {"_id": 0}).sort("charge_date", -1).to_list(None)

    commission = sum(c.get("amount", 0) for c in charges if c.get("charge_type") == "COMMISSION")
    gst = sum(c.get("gst_amount", 0) for c in charges)
    other = sum(c.get("amount", 0) for c in charges if c.get("charge_type") not in ("COMMISSION", "GST"))
    total = sum(c.get("total_amount", 0) for c in charges)

    data = [{"date": c["charge_date"], "site": c.get("site_name", ""), "bg_no": c.get("bg_number", ""), "charge_type": c["charge_type"], "amount": c.get("total_amount", 0)} for c in charges]
    return {
        "report_name": "BG Charges Register",
        "tiles": {"commission_total": commission, "gst_total": gst, "other_total": other - commission if other > commission else other, "total_charges": total},
        "data": data,
    }


@router.get("/fd-bg-linked")
async def fd_bg_linked(site_ids: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid, "linked_fd_id": {"$ne": None, "$exists": True}}
    sites = _parse(site_ids)
    if sites: q["site_id"] = {"$in": sites}
    bgs = await db.bg_master.find(q, {"_id": 0}).to_list(None)

    fd_ids = list(set(b.get("linked_fd_id") for b in bgs if b.get("linked_fd_id")))
    fds = {}
    if fd_ids:
        fd_list = await db.fd_master.find({"id": {"$in": fd_ids}}, {"_id": 0}).to_list(500)
        fds = {f["id"]: f for f in fd_list}

    data = []
    for b in bgs:
        fd = fds.get(b.get("linked_fd_id"), {})
        data.append({"site": b.get("site_name", ""), "fd_no": fd.get("fd_number", "-"), "fd_principal": fd.get("principal_amount", 0), "bg_no": b["bg_number"], "bg_amount": b["bg_amount"], "bg_status": b["status"]})

    return {
        "report_name": "FD Linked to BG",
        "tiles": {"linked_fd_count": len(fd_ids), "linked_fd_principal": sum(f.get("principal_amount", 0) for f in fds.values()), "linked_bg_count": len(bgs), "linked_bg_amount": sum(b["bg_amount"] for b in bgs)},
        "data": data,
    }


@router.get("/catalog")
async def fd_bg_catalog(user: dict = Depends(get_current_user)):
    return {
        "total_reports": 6, "section_name": "FD & BG",
        "reports": [
            {"id": 1, "name": "FD Summary", "endpoint": "/fd-summary", "description": "Active FDs, principal, maturity overview"},
            {"id": 2, "name": "FD Maturity Calendar", "endpoint": "/fd-maturity", "description": "Upcoming FD maturities by days"},
            {"id": 3, "name": "FD Ledger (In/Out)", "endpoint": "/fd-ledger", "description": "Money blocked and released (not expense)"},
            {"id": 4, "name": "BG Summary", "endpoint": "/bg-summary", "description": "Active BGs, amounts, charges"},
            {"id": 5, "name": "BG Charges Register", "endpoint": "/bg-charges", "description": "Commission, GST, other charges by BG"},
            {"id": 6, "name": "FD Linked to BG", "endpoint": "/fd-bg-linked", "description": "FD-BG linkage overview"},
        ]
    }
