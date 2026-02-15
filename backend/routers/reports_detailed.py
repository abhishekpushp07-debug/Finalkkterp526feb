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
    q = {"company_id": user["company_id"]}
    apply_filters(q, sites, parties, checked, "challan_date", date_from, date_to)
    total = await db.challans.count_documents(q)
    docs = await db.challans.find(q, {"_id": 0}).sort("challan_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, user["company_id"])
    return {"cards": docs, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.get("/bills")
async def detailed_bills(
    sites: Optional[str] = None, parties: Optional[str] = None,
    checked: Optional[str] = None, bill_type: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 20,
    user: dict = Depends(get_current_user)
):
    q = {"company_id": user["company_id"]}
    apply_filters(q, sites, parties, checked, "bill_date", date_from, date_to)
    if bill_type:
        q["bill_type"] = bill_type
    total = await db.bills.count_documents(q)
    docs = await db.bills.find(q, {"_id": 0}).sort("bill_date", -1).skip((page-1)*limit).limit(limit).to_list(limit)
    for d in docs:
        await _enrich(d, user["company_id"])
    return {"cards": docs, "total": total, "page": page, "pages": (total + limit - 1) // limit}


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


@router.get("/catalog")
async def detailed_catalog(user: dict = Depends(get_current_user)):
    return {
        "total_reports": 6,
        "section_name": "Detailed Transaction Reports",
        "reports": [
            {"id": "challans", "name": "Challan Details", "endpoint": "/challans", "description": "Every challan with full line items, pricing, vehicle, party details"},
            {"id": "bills", "name": "Bill Details", "endpoint": "/bills", "description": "Every bill with line items, tax, discount, GST breakdown"},
            {"id": "payments", "name": "Payment Details", "endpoint": "/payments", "description": "Every payment with party, bank, reference, mode details"},
            {"id": "expenses", "name": "Expense Details", "endpoint": "/expenses", "description": "Every expense with category, description, party, mode"},
            {"id": "receipts", "name": "Receipt Details", "endpoint": "/receipts", "description": "Every govt receipt with deductions, RA bill, bank details"},
            {"id": "inventory-transactions", "name": "Inventory Transaction Details", "endpoint": "/inventory-transactions", "description": "Every stock transaction with items, quantities, rates"},
        ]
    }
