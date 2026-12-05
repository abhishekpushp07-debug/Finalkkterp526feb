"""
P2 commercial-deal bookkeeping. Supporting evidence review is non-blocking;
declared deals and actual collections do not generate tax invoices or tax credits.

Rules:
- Commission = Office Site expense → company P&L overhead, NOT execution site profit
- Net receivable = bill_amount - commission_amount
- Receipts reduce pending; auto-close when pending = 0
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Literal
from decimal import Decimal
from datetime import datetime, timezone
from collections import defaultdict
import uuid

from deps import db, get_current_user, serialize_doc, get_next_number, create_audit_log
from financial_access import p2_access
from p2_source_evidence import source_evidence
from source_corrections import SourceCorrection
from supplier_settlement import money
from p2_collection_sources import receiving_source, post_cash_collection, cash_choices
from p2_reporting import scoped_deals, complete, receipt_rows
from transaction_queries import site_scope
from ledger_periods import validate_period
from transaction_queries import assert_site_access
from rejected_rule import counting
from p2_edit import P2DealEdit, P2ReceiptEdit

router = APIRouter(prefix="/api/p2", tags=["P2"], dependencies=[Depends(p2_access)])


# ═══════════════════════════════════════
# MODELS
# ═══════════════════════════════════════

class P2DealCreate(BaseModel):
    deal_date: str
    counterparty_party_id: str
    bill_amount: float = Field(gt=0, allow_inf_nan=False)
    commission_type: Literal["PERCENT", "FLAT"] = "PERCENT"
    commission_rate_or_amount: float = Field(default=3.0, ge=0, allow_inf_nan=False)
    notes: Optional[str] = None
    attachment: Optional[str] = None

    @field_validator("deal_date")
    @classmethod
    def valid_date(cls, value):
        validate_period(value, value)
        return value

    @field_validator("bill_amount")
    @classmethod
    def paise(cls, value):
        if money(value) != value:
            raise ValueError("Amount must use at most two decimal places")
        return value


class P2ReceiptCreate(BaseModel):
    p2_deal_id: str
    receipt_date: str
    amount_received: float = Field(gt=0, allow_inf_nan=False)
    mode: Literal["bank", "upi", "cash"] = "bank"
    bank_account_id: Optional[str] = None
    cash_wallet_id: Optional[str] = None
    reference_no: Optional[str] = None
    remarks: Optional[str] = None

    @field_validator("receipt_date")
    @classmethod
    def valid_date(cls, value):
        validate_period(value, value)
        return value

    @field_validator("amount_received")
    @classmethod
    def paise(cls, value):
        if money(value) != value:
            raise ValueError("Amount must use at most two decimal places")
        return value


class P2DealResponse(BaseModel):
    message: str
    deal: dict


class P2ReceiptResponse(BaseModel):
    message: str
    receipt: dict
    deal_status: dict


# ═══════════════════════════════════════
# HELPERS
# ═══════════════════════════════════════

async def _get_office_site(company_id: str):
    """Get the office site for this company."""
    site = await db.sites.find_one(
        {"company_id": company_id, "is_office": True}, {"_id": 0}
    )
    if not site:
        # Fallback: find any site with 'office' in name
        site = await db.sites.find_one(
            {"company_id": company_id, "name": {"$regex": "office", "$options": "i"}}, {"_id": 0}
        )
    return site


async def _recalc_deal(deal_id: str, company_id: str, reopen: bool = False):
    """Recalculate deal received/pending totals. reopen: a cancelled collection makes a closed deal open again."""
    receipts = await db.p2_receipts.aggregate([
        {"$match": counting({"p2_deal_id": deal_id, "company_id": company_id})},
        {"$group": {"_id": None, "total": {"$sum": "$amount_received"}}},
        {"$project": {"_id": 0, "total": 1}}], maxTimeMS=10000).to_list(1)
    received = money(receipts[0]["total"] if receipts else 0)

    deal = await db.p2_deals.find_one({"id": deal_id, "company_id": company_id}, {"_id": 0})
    if not deal:
        return
    net = deal.get("net_receivable_amount", 0)
    pending = money(net - received)
    new_status = deal.get("status", "OPEN")
    if pending <= 0 and new_status == "OPEN":
        new_status = "CLOSED"
    elif reopen and pending > 0 and new_status == "CLOSED":
        new_status = "OPEN"

    await db.p2_deals.update_one({"id": deal_id, "company_id": company_id}, {"$set": {
        "received_total": received,
        "pending_amount": max(0, pending),
        "over_received_amount": money(max(0, received - net)),
        "status": new_status,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }})
    return {"received": received, "pending": max(0, pending), "over_received_amount": money(max(0, received - net)), "status": new_status}


# ═══════════════════════════════════════
# DEAL CRUD
# ═══════════════════════════════════════

@router.post("/deals", response_model=P2DealResponse)
async def create_deal(req: P2DealCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if req.bill_amount <= 0:
        raise HTTPException(status_code=400, detail="Bill amount must be positive")

    # Get counterparty — MUST be supplier
    party = await db.parties.find_one({"id": req.counterparty_party_id, "company_id": cid}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Counterparty not found")
    if party.get("party_type") != "supplier":
        raise HTTPException(status_code=400, detail="P2 deals can only be created with suppliers")

    # Get office site
    office = await _get_office_site(cid)
    if not office:
        raise HTTPException(status_code=400, detail="No Office Site found. Create one first.")
    assert_site_access(user, office["id"])

    # Compute commission
    if req.commission_type == "PERCENT":
        commission = money(Decimal(str(req.bill_amount)) * Decimal(str(req.commission_rate_or_amount)) / Decimal(100))
    else:
        commission = money(req.commission_rate_or_amount)
        if commission != req.commission_rate_or_amount:
            raise HTTPException(400, "Commission amount must use at most two decimal places")
    if commission > req.bill_amount or (req.commission_type == "PERCENT" and req.commission_rate_or_amount > 100):
        raise HTTPException(400, "Withheld commission cannot exceed the gross receivable")
    net_receivable = money(req.bill_amount - commission)

    deal_no = await get_next_number(cid, "p2_deal", "P2")
    now = datetime.now(timezone.utc).isoformat()

    deal = {
        "id": str(uuid.uuid4()),
        "company_id": cid,
        "deal_no": deal_no,
        "deal_date": req.deal_date,
        "counterparty_party_id": req.counterparty_party_id,
        "counterparty_name": party.get("name", ""),
        "bill_amount": req.bill_amount,
        "commission_type": req.commission_type,
        "commission_rate_or_amount": req.commission_rate_or_amount,
        "commission_amount": commission,
        "net_receivable_amount": net_receivable,
        "received_total": 0,
        "pending_amount": net_receivable,
        "over_received_amount": 0,
        "office_site_id": office["id"],
        "office_site_name": office["name"],
        "status": "OPEN" if net_receivable else "CLOSED",
        "notes": req.notes,
        "attachment": req.attachment,
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_by_name": user["name"],
        "created_at": now,
        "updated_at": now,
    }
    await db.p2_deals.insert_one(dict(deal))

    # Create commission expense (Office Site expense for profit engine)
    expense_id = str(uuid.uuid4())
    expense = {
        "id": expense_id,
        "company_id": cid,
        "source": "p2_commission",
        "p2_deal_id": deal["id"],
        "expense_date": req.deal_date,
        "site_id": office["id"],
        "site_name": office["name"],
        "amount": commission,
        "paid_to": party.get("name", ""),
        "party_id": req.counterparty_party_id,
        "party_type": "p2_counterparty",
        "category": "P2 Commission",
        "purpose": f"P2 Commission on bill {deal_no} - {party.get('name', '')}",
        "payment_mode": "adjustment",
        "remarks": req.notes,
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_by_name": user["name"],
        "created_at": now,
        "updated_at": now,
    }
    await db.p2_expenses.insert_one(dict(expense))

    await create_audit_log(cid, "p2_deal", deal["id"], "create", user["id"], user["name"],
                           after_data={"deal_no": deal_no, "party": party.get("name"), "bill": req.bill_amount, "commission": commission})

    return {"message": "P2 deal created", "deal": {**deal, "source_validation": source_evidence(deal)}}


@router.get("/deals")
async def list_deals(
    status: Optional[str] = None,
    party_id: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    checked_status: Optional[str] = None,
    page: int = 1, limit: int = 50,
    user: dict = Depends(get_current_user)
):
    q = scoped_deals(user)
    if status and status != "all":
        q["status"] = status
    if party_id:
        q["counterparty_party_id"] = party_id
    if date_from:
        q["deal_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("deal_date", {})["$lte"] = date_to
    if checked_status and checked_status not in ("all", ""):
        q["checked_status"] = checked_status

    total = await db.p2_deals.count_documents(q)
    deals = await db.p2_deals.find(q, {"_id": 0}).sort("deal_date", -1).skip((page - 1) * limit).limit(limit).to_list(limit)
    for deal in deals:
        deal["source_validation"] = source_evidence(deal)
    return {"deals": deals, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.get("/deals/{deal_id}")
async def get_deal(deal_id: str, user: dict = Depends(get_current_user)):
    deal = await db.p2_deals.find_one({"id": deal_id, "company_id": user["company_id"]}, {"_id": 0})
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")
    # Get receipts
    owner_site = deal.get("office_site_id") or deal.get("site_id")
    if site_scope(user) and not owner_site:
        raise HTTPException(403, "This deal has no accessible recorded site")
    assert_site_access(user, owner_site)
    receipts = await complete("p2_receipts", {"p2_deal_id": deal_id, "company_id": user["company_id"]})
    enriched = await receipt_rows(user, [deal], receipts, None, "9999-12-31")
    receiving = {row["id"]: row for row in enriched}
    for receipt in receipts:
        source = receiving[receipt["id"]]
        receipt["receiving_account_name"] = receipt.get("receiving_account_name") or (source["cash_custody"] if receipt.get("mode") == "cash" else source["bank"])
        receipt["receiving_account_last4"] = source["account_last4"]
    receipts.sort(key=lambda row: (row["receipt_date"], row["id"]))
    deal["source_validation"] = source_evidence(deal)
    return {"deal": deal, "receipts": receipts}


@router.post("/deals/{deal_id}/cancel")
async def cancel_deal(deal_id: str, user: dict = Depends(get_current_user), request: Optional[SourceCorrection] = None):
    if request is None:
        raise HTTPException(400, "Cancellation needs its effective date and reason; use Cancel on the deal")
    cid = user["company_id"]
    deal = await db.p2_deals.find_one({"id": deal_id, "company_id": cid}, {"_id": 0})
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")
    if request.action != "cancel_recorded_posting":
        raise HTTPException(400, "Use a dated recorded-posting cancellation with reason")
    from p2_source_evidence import cancel_recorded_posting
    return await cancel_recorded_posting(deal, request, user)


@router.put("/deals/{deal_id}")
async def edit_deal(deal_id: str, request: P2DealEdit, user: dict = Depends(get_current_user)):
    from p2_edit import edit_deal as run
    return await run(deal_id, request, user)


# ═══════════════════════════════════════
# RECEIPTS
# ═══════════════════════════════════════

@router.post("/receipts", response_model=P2ReceiptResponse)
async def create_receipt(req: P2ReceiptCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if req.amount_received <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")

    deal = await db.p2_deals.find_one({"id": req.p2_deal_id, "company_id": cid}, {"_id": 0})
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")
    assert_site_access(user, deal.get("office_site_id"))
    if deal["status"] == "CANCELLED":
        raise HTTPException(status_code=409, detail="A cancelled deal cannot accept collections")
    if deal.get("checked_status") == "rejected":
        raise HTTPException(409, "Reject hui deal par nayi collection nahi lagti. Pehle deal Edit karke dobara Checking me bhejiye.")
    validate_period(deal["deal_date"], req.receipt_date)
    custody = await receiving_source(user, req)

    # Check over-receipt
    actual = await db.p2_receipts.aggregate([
        {"$match": counting({"company_id": cid, "p2_deal_id": deal["id"]})},
        {"$group": {"_id": None, "amount": {"$sum": "$amount_received"}}},
        {"$project": {"_id": 0, "amount": 1}}], maxTimeMS=10000).to_list(1)
    current_received = money(actual[0]["amount"] if actual else 0)
    net = money(deal.get("net_receivable_amount", 0))
    if money(current_received + req.amount_received) > net:
        raise HTTPException(status_code=400, detail=f"Over-receipt blocked. Net receivable: {net}, already received: {current_received}, trying: {req.amount_received}")

    receipt_no = await get_next_number(cid, "p2_receipt", "P2R")
    now = datetime.now(timezone.utc).isoformat()

    receipt = {
        "id": str(uuid.uuid4()),
        "company_id": cid,
        "receipt_no": receipt_no,
        "p2_deal_id": req.p2_deal_id,
        "receipt_date": req.receipt_date,
        "amount_received": req.amount_received,
        "mode": req.mode,
        "bank_account_id": req.bank_account_id,
        **custody,
        "reference_no": req.reference_no,
        "site_id": deal.get("office_site_id"),
        "remarks": req.remarks,
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_by_name": user["name"],
        "created_at": now,
        "updated_at": now,
    }
    await db.p2_receipts.insert_one(dict(receipt))
    await post_cash_collection(user, receipt)

    # Recalculate deal totals
    result = await _recalc_deal(req.p2_deal_id, cid)

    await create_audit_log(cid, "p2_receipt", receipt["id"], "create", user["id"], user["name"],
                           after_data={"deal": deal.get("deal_no"), "amount": req.amount_received})

    return {"message": "Receipt recorded", "receipt": receipt, "deal_status": result}


@router.post("/receipts/{receipt_id}/cancel", response_model=P2ReceiptResponse)
async def cancel_receipt(receipt_id: str, request: SourceCorrection, user: dict = Depends(get_current_user)):
    """A wrong collection is never edited or erased: it is cancelled by a dated minus entry, which goes to Checking."""
    cid = user["company_id"]
    receipt = await db.p2_receipts.find_one({"id": receipt_id, "company_id": cid}, {"_id": 0})
    if not receipt:
        raise HTTPException(status_code=404, detail="Collection not found")
    deal = await db.p2_deals.find_one({"id": receipt["p2_deal_id"], "company_id": cid}, {"_id": 0})
    if not deal:
        raise HTTPException(status_code=404, detail="Deal not found")
    assert_site_access(user, deal.get("office_site_id"))
    if request.action != "cancel_collection":
        raise HTTPException(400, "Collection cancel ke liye tareekh aur wajah dijiye")
    from p2_collection_sources import cancel_collection
    contra = await cancel_collection(receipt, request, user)
    result = await _recalc_deal(deal["id"], cid, reopen=True)
    await create_audit_log(cid, "p2_receipt", receipt["id"], "cancel_collection", user["id"], user["name"], before_data=receipt,
                           after_data={"deal": deal.get("deal_no"), "cancel_entry": contra["receipt_no"], "amount": contra["amount_received"],
                                       "date": contra["receipt_date"], "reason": request.reason})
    return {"message": "Collection cancel ho gayi; purani entry jyon-ki-tyon, minus entry Checking me gayi", "receipt": contra, "deal_status": result}


@router.put("/receipts/{receipt_id}")
async def edit_receipt(receipt_id: str, request: P2ReceiptEdit, user: dict = Depends(get_current_user)):
    from p2_edit import edit_receipt as run
    return await run(receipt_id, request, user)


class P2CashOptions(BaseModel):
    wallets: List[dict]


@router.get("/collection-options", response_model=P2CashOptions)
async def collection_options(user: dict = Depends(get_current_user)):
    return await cash_choices(user)


@router.get("/receipts")
async def list_receipts(
    deal_id: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 50,
    user: dict = Depends(get_current_user)
):
    parents = await complete("p2_deals", scoped_deals(user))
    allowed_ids = [row["id"] for row in parents]
    q = {"company_id": user["company_id"], "p2_deal_id": {"$in": allowed_ids}}
    if deal_id:
        if deal_id not in allowed_ids:
            raise HTTPException(403, "Deal is not accessible")
        q["p2_deal_id"] = deal_id
    if date_from:
        q["receipt_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("receipt_date", {})["$lte"] = date_to
    total = await db.p2_receipts.count_documents(q)
    receipts = await db.p2_receipts.find(q, {"_id": 0}).sort("receipt_date", -1).skip((page - 1) * limit).limit(limit).to_list(limit)
    return {"receipts": receipts, "total": total, "page": page, "pages": (total + limit - 1) // limit}


# ═══════════════════════════════════════
# DASHBOARD / SUMMARY
# ═══════════════════════════════════════

@router.get("/dashboard")
async def p2_dashboard(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    party_id: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    from p2_dashboard_view import dashboard_view
    return await dashboard_view(user, date_from, date_to, party_id)


@router.get("/supplier-summary")
async def p2_supplier_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """P2 Supplier-level aggregation: combined totals across all deals per supplier."""
    from p2_dashboard_view import supplier_view
    return await supplier_view(user, date_from, date_to)

