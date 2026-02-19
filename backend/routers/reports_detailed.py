"""
Detailed Reports Router - Full transaction card views for every entry type.
Shows all components of each transaction in card format.
"""
from fastapi import APIRouter, Depends
from typing import Optional
from datetime import datetime, timezone

from deps import db, get_current_user

router = APIRouter(prefix="/api/detailed-reports", tags=["Detailed Reports"])


def parse_multi(val):
    if not val or val.strip() == "":
        return []
    return [v.strip() for v in val.split(",") if v.strip()]


def apply_filters(q, sites, parties, checked, date_field, df, dt):
    s = parse_multi(sites)
    p = parse_multi(parties)
    if s:
        q["site_id"] = {"$in": s}
    if p:
        q["party_id"] = {"$in": p}
    if checked and checked not in ("all", ""):
        q["checked_status"] = checked
    if df:
        q[date_field] = {"$gte": df}
    if dt:
        q.setdefault(date_field, {})["$lte"] = dt


async def _enrich(doc, cid):
    """Enrich a document with site/party/user names."""
    if doc.get("site_id"):
        site = await db.sites.find_one({"id": doc["site_id"]}, {"_id": 0, "name": 1})
        doc["site_name"] = site["name"] if site else None
    if doc.get("party_id"):
        party = await db.parties.find_one({"id": doc["party_id"]}, {"_id": 0, "name": 1, "party_type": 1, "phone": 1})
        if party:
            doc["party_name"] = party["name"]
            doc["party_type_display"] = (party.get("party_type") or "").replace("_", " ").title()
            doc["party_phone"] = party.get("phone", "")
    if doc.get("created_by"):
        creator = await db.users.find_one({"id": doc["created_by"]}, {"_id": 0, "name": 1})
        doc["created_by_name"] = creator["name"] if creator else None
    if doc.get("updated_by"):
        updater = await db.users.find_one({"id": doc["updated_by"]}, {"_id": 0, "name": 1})
        doc["updated_by_name"] = updater["name"] if updater else None
    if doc.get("checked_by"):
        checker = await db.users.find_one({"id": doc["checked_by"]}, {"_id": 0, "name": 1})
        doc["checked_by_name"] = checker["name"] if checker else None
    if doc.get("bank_account_id"):
        bank = await db.bank_accounts.find_one({"id": doc["bank_account_id"]}, {"_id": 0, "bank_name": 1, "account_no": 1})
        doc["bank_display"] = f"{bank['bank_name']} - {bank['account_no'][-4:]}" if bank else None
    if doc.get("project_id"):
        proj = await db.projects.find_one({"id": doc["project_id"]}, {"_id": 0, "name": 1})
        doc["project_name"] = proj["name"] if proj else None
    return doc


@router.get("/challans")
async def detailed_challans(
    sites: Optional[str] = None, parties: Optional[str] = None,
    checked: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_filters(q, sites, parties, checked, "challan_date", date_from, date_to)
    total = await db.challans.count_documents(q)
    docs = await db.challans.find(q, {"_id": 0}).sort("challan_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, cid)
    amt_agg = await db.challans.aggregate([{"$match": q}, {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}]).to_list(1)
    return {"cards": docs, "total": total, "page": page, "pages": max(1, (total+limit-1)//limit),
            "summary": {"total_amount": round(amt_agg[0]["total"] if amt_agg else 0, 2), "count": total}}


@router.get("/bills")
async def detailed_bills(
    sites: Optional[str] = None, parties: Optional[str] = None,
    checked: Optional[str] = None, bill_type: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    apply_filters(q, sites, parties, checked, "bill_date", date_from, date_to)
    if bill_type:
        q["bill_type"] = bill_type
    total = await db.bills.count_documents(q)
    docs = await db.bills.find(q, {"_id": 0}).sort("bill_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, cid)
    amt_agg = await db.bills.aggregate([{"$match": q}, {"$group": {"_id": None, "total": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}]).to_list(1)
    return {"cards": docs, "total": total, "page": page, "pages": max(1, (total+limit-1)//limit),
            "summary": {"total_amount": round(amt_agg[0]["total"] if amt_agg else 0, 2), "count": total}}


@router.get("/payments")
async def detailed_payments(
    sites: Optional[str] = None, parties: Optional[str] = None,
    checked: Optional[str] = None, payment_type: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    q = {"company_id": user["company_id"]}
    apply_filters(q, sites, parties, checked, "payment_date", date_from, date_to)
    if payment_type:
        q["payment_type"] = payment_type
    total = await db.payments.count_documents(q)
    docs = await db.payments.find(q, {"_id": 0}).sort("payment_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, user["company_id"])
    return {"cards": docs, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.get("/expenses")
async def detailed_expenses(
    sites: Optional[str] = None, parties: Optional[str] = None,
    checked: Optional[str] = None, category: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    q = {"company_id": user["company_id"]}
    apply_filters(q, sites, parties, checked, "expense_date", date_from, date_to)
    if category:
        q["category"] = category
    total = await db.expenses.count_documents(q)
    docs = await db.expenses.find(q, {"_id": 0}).sort("expense_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, user["company_id"])
    return {"cards": docs, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.get("/receipts")
async def detailed_receipts(
    sites: Optional[str] = None, checked: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    q = {"company_id": user["company_id"]}
    s = parse_multi(sites)
    if s:
        q["site_id"] = {"$in": s}
    if checked and checked not in ("all", ""):
        q["checked_status"] = checked
    if date_from:
        q["receipt_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("receipt_date", {})["$lte"] = date_to
    total = await db.govt_receipts.count_documents(q)
    docs = await db.govt_receipts.find(q, {"_id": 0}).sort("receipt_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, user["company_id"])
    return {"cards": docs, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.get("/inventory-transactions")
async def detailed_inventory_txns(
    sites: Optional[str] = None, txn_type: Optional[str] = None,
    checked: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    q = {"company_id": user["company_id"]}
    s = parse_multi(sites)
    if s:
        q["site_id"] = {"$in": s}
    if txn_type:
        q["txn_type"] = txn_type
    if checked and checked not in ("all", ""):
        q["checked_status"] = checked
    if date_from:
        q["txn_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("txn_date", {})["$lte"] = date_to
    total = await db.stock_transactions.count_documents(q)
    docs = await db.stock_transactions.find(q, {"_id": 0}).sort("txn_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, user["company_id"])
    return {"cards": docs, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.get("/roznamcha")
async def detailed_roznamcha(
    sites: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    s = parse_multi(sites)
    if s: q["site_id"] = {"$in": s}
    # Date filter handles both entry_date and expense_date fields
    all_docs = await db.roznamcha_expenses.find(q, {"_id": 0}).sort("expense_date", -1).to_list(50000)
    if date_from or date_to:
        def in_range(d):
            ed = d.get("entry_date") or d.get("expense_date") or ""
            return (not date_from or ed >= date_from) and (not date_to or ed <= date_to)
        all_docs = [d for d in all_docs if in_range(d)]
    total = len(all_docs)
    docs = all_docs[(page-1)*limit : page*limit]
    # Enrich with site names
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
    for d in docs:
        d["site_name"] = site_map.get(d.get("site_id", ""), "—")
    return {"cards": docs, "total": total, "page": page, "pages": max(1, (total + limit - 1) // limit),
            "summary": {"total_amount": round(sum(d.get("amount", 0) for d in all_docs), 2), "count": total}}


@router.get("/salary-payments")
async def detailed_salary_payments(
    sites: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    if date_from: q["payment_date"] = {"$gte": date_from}
    if date_to: q.setdefault("payment_date", {})["$lte"] = date_to
    total = await db.salary_payments.count_documents(q)
    docs = await db.salary_payments.find(q, {"_id": 0}).sort("payment_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    # Enrich staff names
    staff_ids = {d.get("staff_id") for d in docs if d.get("staff_id")}
    staff_map = {}
    if staff_ids:
        staff_docs = await db.salary_staff.find({"id": {"$in": list(staff_ids)}}, {"_id": 0, "id": 1, "name": 1, "designation": 1}).to_list(500)
        staff_map = {s["id"]: s for s in staff_docs}
    for d in docs:
        sf = staff_map.get(d.get("staff_id", ""))
        if sf:
            d["staff_name"] = sf.get("name", "")
            d["designation"] = sf.get("designation", "")
    all_amt = await db.salary_payments.aggregate([
        {"$match": q}, {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ]).to_list(1)
    total_amt = all_amt[0]["total"] if all_amt else 0
    return {"cards": docs, "total": total, "page": page, "pages": max(1, (total + limit - 1) // limit),
            "summary": {"total_amount": round(total_amt, 2), "count": total}}


@router.get("/other-income")
async def detailed_other_income(
    sites: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    s = parse_multi(sites)
    if s: q["site_id"] = {"$in": s}
    if date_from: q["income_date"] = {"$gte": date_from}
    if date_to: q.setdefault("income_date", {})["$lte"] = date_to
    total = await db.other_income.count_documents(q)
    docs = await db.other_income.find(q, {"_id": 0}).sort("income_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
    for d in docs:
        d["site_name"] = site_map.get(d.get("site_id", ""), "—")
    all_amt = await db.other_income.aggregate([
        {"$match": q}, {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}
    ]).to_list(1)
    total_amt = all_amt[0]["total"] if all_amt else 0
    return {"cards": docs, "total": total, "page": page, "pages": max(1, (total + limit - 1) // limit),
            "summary": {"total_amount": round(total_amt, 2), "count": total}}


@router.get("/site-transfers")
async def detailed_site_transfers(
    sites: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    s = parse_multi(sites)
    if s: q["$or"] = [{"source_site_id": {"$in": s}}, {"destination_site_id": {"$in": s}}]
    if date_from: q["transfer_date"] = {"$gte": date_from}
    if date_to: q.setdefault("transfer_date", {})["$lte"] = date_to
    total = await db.site_transfers_v2.count_documents(q)
    docs = await db.site_transfers_v2.find(q, {"_id": 0}).sort("transfer_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
    for d in docs:
        d["source_site_name"] = site_map.get(d.get("source_site_id", ""), "—")
        d["destination_site_name"] = site_map.get(d.get("destination_site_id", ""), "—")
    all_amt = await db.site_transfers_v2.aggregate([
        {"$match": q}, {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}
    ]).to_list(1)
    total_amt = all_amt[0]["total"] if all_amt else 0
    return {"cards": docs, "total": total, "page": page, "pages": max(1, (total + limit - 1) // limit),
            "summary": {"total_amount": round(total_amt, 2), "count": total}}


@router.get("/p2-deals")
async def detailed_p2_deals(
    sites: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    cid = user["company_id"]
    q = {"company_id": cid}
    s = parse_multi(sites)
    if s: q["site_id"] = {"$in": s}
    if date_from: q["deal_date"] = {"$gte": date_from}
    if date_to: q.setdefault("deal_date", {})["$lte"] = date_to
    total = await db.p2_deals.count_documents(q)
    docs = await db.p2_deals.find(q, {"_id": 0}).sort("deal_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    site_map = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)}
    for d in docs:
        d["site_name"] = site_map.get(d.get("site_id", ""), "—")
    all_amt = await db.p2_deals.aggregate([
        {"$match": q}, {"$group": {"_id": None, "total_bill": {"$sum": "$bill_amount"}, "total_commission": {"$sum": "$commission_amount"}, "total_pending": {"$sum": "$pending_amount"}}}
    ]).to_list(1)
    sm = all_amt[0] if all_amt else {}
    return {"cards": docs, "total": total, "page": page, "pages": max(1, (total + limit - 1) // limit),
            "summary": {"total_amount": round(sm.get("total_bill", 0), 2), "total_commission": round(sm.get("total_commission", 0), 2), "total_pending": round(sm.get("total_pending", 0), 2), "count": total}}


@router.get("/catalog")
async def detailed_catalog(user: dict = Depends(get_current_user)):
    return {
        "total_reports": 12,
        "section_name": "Detailed Transaction Reports",
        "reports": [
            # Core Financial
            {"id": "bills",        "name": "Bills",             "group": "Core Financial", "endpoint": "/bills",     "description": "Every supplier/subcontractor/labour bill — line items, GST, discount, party details"},
            {"id": "payments",     "name": "Payments",          "group": "Core Financial", "endpoint": "/payments",  "description": "Every payment voucher — party type, bank, mode, reference"},
            {"id": "receipts",     "name": "Govt Receipts",     "group": "Core Financial", "endpoint": "/receipts",  "description": "Every government receipt — gross, TDS, GST, retention, cheque details"},
            {"id": "challans",     "name": "Challans",          "group": "Core Financial", "endpoint": "/challans",  "description": "Every delivery challan with line items, vehicle, party, conversion status"},
            # Expense Modules
            {"id": "expenses",        "name": "Daily Kharch",      "group": "Expenses",      "endpoint": "/expenses",     "description": "Daily expense entries — category, site, description, amount"},
            {"id": "roznamcha",       "name": "Roznamcha / Wallet","group": "Expenses",      "endpoint": "/roznamcha",    "description": "Wallet expense entries — wallet name, site, category, paid to"},
            {"id": "salary_payments", "name": "Salary Payments",   "group": "Expenses",      "endpoint": "/salary-payments", "description": "Staff salary payments — staff name, month, mode, amount"},
            {"id": "other_income",    "name": "Other Income",      "group": "Income",         "endpoint": "/other-income", "description": "Other income entries — FD interest, rental, consultation, service"},
            # Operations
            {"id": "site_transfers",  "name": "Site Transfers",    "group": "Operations",    "endpoint": "/site-transfers", "description": "Material transfers between sites — items, quantities, rates, value"},
            {"id": "p2_deals",        "name": "P2 Deals",          "group": "Operations",    "endpoint": "/p2-deals",    "description": "P2 deal register — bill, commission, received, pending, status"},
            # Inventory
            {"id": "inventory-transactions", "name": "Inventory Transactions", "group": "Inventory", "endpoint": "/inventory-transactions", "description": "Stock movements — GRN inward, consumption outward, transfers"},
        ]
    }
