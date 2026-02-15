"""
Roznamcha Reports — 5 reports for cash/imprest register.
"""
from fastapi import APIRouter, Depends
from typing import Optional
from collections import defaultdict

from deps import db, get_current_user

router = APIRouter(prefix="/api/roznamcha-reports", tags=["Roznamcha Reports"])


def _parse(val):
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


# ── 1. Wallet Balances ──
@router.get("/wallet-balances")
async def wallet_balances(wallet_type: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid, "active": True}
    if wallet_type:
        q["wallet_type"] = wallet_type
    wallets = await db.roznamcha_wallets.find(q, {"_id": 0}).sort("name", 1).to_list(500)

    data = []
    total_balance = 0
    for w in wallets:
        data.append({
            "wallet_name": w["name"],
            "wallet_type": w["wallet_type"],
            "owner_name": w.get("owner_name", w["name"]),
            "opening_balance": w.get("opening_balance", 0),
            "current_balance": w.get("current_balance", 0),
        })
        total_balance += w.get("current_balance", 0)

    by_type = defaultdict(lambda: {"count": 0, "total_balance": 0})
    for d in data:
        by_type[d["wallet_type"]]["count"] += 1
        by_type[d["wallet_type"]]["total_balance"] += d["current_balance"]

    return {
        "report_name": "Wallet Balances",
        "tiles": {"total_wallets": len(data), "total_balance": total_balance},
        "by_type": [{"type": k, **v} for k, v in by_type.items()],
        "data": data,
    }


# ── 2. Transfers Summary ──
@router.get("/transfers-summary")
async def transfers_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    staff_ids: Optional[str] = None, site_ids: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid, "sub_type": "WALLET_TRANSFER", "entry_type": "DEBIT"}
    if date_from:
        q["entry_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("entry_date", {})["$lte"] = date_to

    entries = await db.roznamcha_entries.find(q, {"_id": 0}).to_list(10000)

    # Filter by staff/site wallet if needed
    s_filter = _parse(staff_ids)
    st_filter = _parse(site_ids)

    # Build wallet maps
    wallets = await db.roznamcha_wallets.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "wallet_type": 1, "owner_id": 1}).to_list(500)
    wmap = {w["id"]: w for w in wallets}

    by_route = defaultdict(lambda: {"count": 0, "total": 0})
    total_transferred = 0

    for e in entries:
        src_w = wmap.get(e.get("wallet_id"), {})
        dst_w = wmap.get(e.get("counterparty_wallet_id"), {})

        if s_filter:
            if src_w.get("wallet_type") == "STAFF" and src_w.get("owner_id") not in s_filter:
                continue
            if dst_w.get("wallet_type") == "STAFF" and dst_w.get("owner_id") not in s_filter:
                continue
        if st_filter:
            if src_w.get("wallet_type") == "SITE" and src_w.get("owner_id") not in st_filter:
                continue
            if dst_w.get("wallet_type") == "SITE" and dst_w.get("owner_id") not in st_filter:
                continue

        route = f"{e.get('wallet_name', '?')} → {e.get('counterparty_wallet_name', '?')}"
        by_route[route]["count"] += 1
        by_route[route]["total"] += e.get("amount", 0)
        total_transferred += e.get("amount", 0)

    data = sorted([{"route": k, **v} for k, v in by_route.items()], key=lambda x: x["total"], reverse=True)
    return {
        "report_name": "Transfers Summary",
        "tiles": {"total_transfers": sum(d["count"] for d in data), "total_transferred": total_transferred},
        "data": data,
    }


# ── 3. Site Cash Spent ──
@router.get("/site-expenses")
async def site_expenses(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    site_ids: Optional[str] = None, categories: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    sites = _parse(site_ids)
    cats = _parse(categories)
    if sites:
        q["site_id"] = {"$in": sites}
    if cats:
        q["category"] = {"$in": cats}
    if date_from:
        q["expense_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("expense_date", {})["$lte"] = date_to

    expenses = await db.roznamcha_expenses.find(q, {"_id": 0}).to_list(10000)

    by_site = defaultdict(lambda: {"count": 0, "total": 0})
    by_category = defaultdict(lambda: {"count": 0, "total": 0})
    total_spent = 0

    for e in expenses:
        sn = e.get("site_name", "Unknown")
        by_site[sn]["count"] += 1
        by_site[sn]["total"] += e.get("amount", 0)
        cat = e.get("category", "Other")
        by_category[cat]["count"] += 1
        by_category[cat]["total"] += e.get("amount", 0)
        total_spent += e.get("amount", 0)

    site_data = sorted([{"site": k, **v} for k, v in by_site.items()], key=lambda x: x["total"], reverse=True)
    cat_data = sorted([{"category": k, **v} for k, v in by_category.items()], key=lambda x: x["total"], reverse=True)

    return {
        "report_name": "Site Cash Spent (Roznamcha Expenses)",
        "tiles": {"total_expenses": len(expenses), "total_spent": total_spent},
        "by_site": site_data,
        "by_category": cat_data,
    }


# ── 4. Staff Cash Spent ──
@router.get("/staff-expenses")
async def staff_expenses(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    staff_ids: Optional[str] = None, categories: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    # Get staff wallet IDs
    wq = {"company_id": cid, "wallet_type": "STAFF"}
    s_filter = _parse(staff_ids)
    if s_filter:
        wq["owner_id"] = {"$in": s_filter}
    staff_wallets = await db.roznamcha_wallets.find(wq, {"_id": 0, "id": 1, "name": 1}).to_list(500)
    sw_ids = [w["id"] for w in staff_wallets]
    sw_map = {w["id"]: w["name"] for w in staff_wallets}

    if not sw_ids:
        return {"report_name": "Staff Cash Spent", "tiles": {"total": 0}, "data": []}

    q = {"company_id": cid, "wallet_id": {"$in": sw_ids}}
    cats = _parse(categories)
    if cats:
        q["category"] = {"$in": cats}
    if date_from:
        q["expense_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("expense_date", {})["$lte"] = date_to

    expenses = await db.roznamcha_expenses.find(q, {"_id": 0}).to_list(10000)

    by_staff = defaultdict(lambda: {"count": 0, "total": 0})
    total = 0
    for e in expenses:
        sn = sw_map.get(e.get("wallet_id"), "Unknown Staff")
        by_staff[sn]["count"] += 1
        by_staff[sn]["total"] += e.get("amount", 0)
        total += e.get("amount", 0)

    data = sorted([{"staff": k, **v} for k, v in by_staff.items()], key=lambda x: x["total"], reverse=True)
    return {
        "report_name": "Staff Cash Spent (Roznamcha Expenses)",
        "tiles": {"total_expenses": len(expenses), "total_spent": total},
        "data": data,
    }


# ── 5. Pending Unchecked Expenses ──
@router.get("/pending-expenses")
async def pending_expenses(
    site_ids: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid, "checked_status": "unchecked"}
    sites = _parse(site_ids)
    if sites:
        q["site_id"] = {"$in": sites}
    if date_from:
        q["expense_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("expense_date", {})["$lte"] = date_to

    expenses = await db.roznamcha_expenses.find(q, {"_id": 0}).sort("expense_date", -1).to_list(10000)
    total = sum(e.get("amount", 0) for e in expenses)

    data = [{
        "date": e.get("expense_date", ""),
        "wallet": e.get("wallet_name", ""),
        "site": e.get("site_name", ""),
        "paid_to": e.get("paid_to", ""),
        "category": e.get("category", ""),
        "amount": e.get("amount", 0),
        "id": e.get("id"),
    } for e in expenses]

    return {
        "report_name": "Pending Unchecked Expenses",
        "tiles": {"pending_count": len(data), "pending_amount": total},
        "data": data,
    }


# ── Catalog ──
@router.get("/catalog")
async def catalog(user: dict = Depends(get_current_user)):
    return {
        "total_reports": 5,
        "section_name": "Roznamcha",
        "reports": [
            {"id": 1, "name": "Wallet Balances", "endpoint": "/wallet-balances", "description": "Current balance of all staff/site/office wallets"},
            {"id": 2, "name": "Transfers Summary", "endpoint": "/transfers-summary", "description": "Cash movement routes and volumes"},
            {"id": 3, "name": "Site Cash Spent", "endpoint": "/site-expenses", "description": "Expenses by site from roznamcha"},
            {"id": 4, "name": "Staff Cash Spent", "endpoint": "/staff-expenses", "description": "Expenses by staff wallet"},
            {"id": 5, "name": "Pending Unchecked", "endpoint": "/pending-expenses", "description": "Expense entries awaiting verification"},
        ]
    }
