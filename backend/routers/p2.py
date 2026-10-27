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
from payment_sources import payment_bank
from ledger_periods import validate_period
from transaction_queries import assert_site_access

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


async def _recalc_deal(deal_id: str, company_id: str):
    """Recalculate deal received/pending totals."""
    receipts = await db.p2_receipts.aggregate([
        {"$match": {"p2_deal_id": deal_id, "company_id": company_id}},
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
    q = {"company_id": user["company_id"]}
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
    receipts = await db.p2_receipts.find(
        {"p2_deal_id": deal_id, "company_id": user["company_id"]}, {"_id": 0}
    ).sort("receipt_date", 1).to_list(500)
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
    validate_period(deal["deal_date"], req.receipt_date)
    await payment_bank(user, req.mode == "cash", req.bank_account_id)

    # Check over-receipt
    actual = await db.p2_receipts.aggregate([
        {"$match": {"company_id": cid, "p2_deal_id": deal["id"]}},
        {"$group": {"_id": None, "amount": {"$sum": "$amount_received"}}},
        {"$project": {"_id": 0, "amount": 1}}], maxTimeMS=10000).to_list(1)
    current_received = money(actual[0]["amount"] if actual else 0)
    net = money(deal.get("net_receivable_amount", 0))
    if money(current_received + req.amount_received) > net and not user.get("is_admin"):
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

    # Recalculate deal totals
    result = await _recalc_deal(req.p2_deal_id, cid)

    await create_audit_log(cid, "p2_receipt", receipt["id"], "create", user["id"], user["name"],
                           after_data={"deal": deal.get("deal_no"), "amount": req.amount_received})

    return {"message": "Receipt recorded", "receipt": receipt, "deal_status": result}


@router.get("/receipts")
async def list_receipts(
    deal_id: Optional[str] = None,
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    page: int = 1, limit: int = 50,
    user: dict = Depends(get_current_user)
):
    q = {"company_id": user["company_id"]}
    if deal_id:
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
    cid = user["company_id"]
    q = {"company_id": cid, "status": {"$ne": "CANCELLED"}}
    if party_id:
        q["counterparty_party_id"] = party_id
    if date_from:
        q["deal_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("deal_date", {})["$lte"] = date_to

    deals = await db.p2_deals.find(q, {"_id": 0}).sort("deal_date", -1).to_list(None)

    total_bill = sum(d.get("bill_amount", 0) for d in deals)
    total_commission = sum(d.get("commission_amount", 0) for d in deals)
    total_net = sum(d.get("net_receivable_amount", 0) for d in deals)
    total_received = sum(d.get("received_total", 0) for d in deals)
    total_pending = sum(d.get("pending_amount", 0) for d in deals)

    by_party = defaultdict(lambda: {"deals": 0, "bill_amount": 0, "commission": 0, "received": 0, "pending": 0})
    for d in deals:
        pn = d.get("counterparty_name", "Unknown")
        by_party[pn]["deals"] += 1
        by_party[pn]["bill_amount"] += d.get("bill_amount", 0)
        by_party[pn]["commission"] += d.get("commission_amount", 0)
        by_party[pn]["received"] += d.get("received_total", 0)
        by_party[pn]["pending"] += d.get("pending_amount", 0)

    return {
        "tiles": {
            "total_deals": len(deals),
            "total_bill_amount": total_bill,
            "total_commission": total_commission,
            "net_receivable": total_net,
            "received": total_received,
            "pending": total_pending,
        },
        "by_party": sorted([{"party": k, **v} for k, v in by_party.items()], key=lambda x: x["pending"], reverse=True),
        "deals": [{
            "id": d["id"], "deal_no": d.get("deal_no"), "deal_date": d.get("deal_date"),
            "party": d.get("counterparty_name"), "bill_amount": d.get("bill_amount"),
            "commission": d.get("commission_amount"), "net_receivable": d.get("net_receivable_amount"),
            "received": d.get("received_total", 0), "pending": d.get("pending_amount", 0),
            "status": d.get("status"),
        } for d in deals],
    }


@router.get("/supplier-summary")
async def p2_supplier_summary(
    date_from: Optional[str] = None, date_to: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """P2 Supplier-level aggregation: combined totals across all deals per supplier."""
    cid = user["company_id"]
    q = {"company_id": cid, "status": {"$ne": "CANCELLED"}}
    if date_from: q["deal_date"] = {"$gte": date_from}
    if date_to: q.setdefault("deal_date", {})["$lte"] = date_to

    pipeline = [
        {"$match": q},
        {"$group": {
            "_id": "$counterparty_party_id",
            "supplier_name": {"$first": "$counterparty_name"},
            "total_bill_amount": {"$sum": "$bill_amount"},
            "total_commission": {"$sum": "$commission_amount"},
            "total_net_receivable": {"$sum": "$net_receivable_amount"},
            "total_received": {"$sum": {"$ifNull": ["$received_total", 0]}},
            "total_pending": {"$sum": {"$ifNull": ["$pending_amount", 0]}},
            "open_deal_count": {"$sum": {"$cond": [{"$eq": ["$status", "OPEN"]}, 1, 0]}},
            "closed_deal_count": {"$sum": {"$cond": [{"$eq": ["$status", "CLOSED"]}, 1, 0]}},
            "total_deals": {"$sum": 1},
            "last_deal_date": {"$max": "$deal_date"},
        }},
        {"$sort": {"total_pending": -1}}
    ]
    results = await db.p2_deals.aggregate(pipeline).to_list(None)

    grand = {"total_bill": 0, "total_commission": 0, "total_received": 0, "total_pending": 0, "suppliers": len(results)}
    for r in results:
        grand["total_bill"] += r.get("total_bill_amount", 0)
        grand["total_commission"] += r.get("total_commission", 0)
        grand["total_received"] += r.get("total_received", 0)
        grand["total_pending"] += r.get("total_pending", 0)

    return {
        "summary": grand,
        "suppliers": [{
            "supplier_id": r["_id"],
            "supplier_name": r.get("supplier_name", "Unknown"),
            "total_bill_amount": r["total_bill_amount"],
            "total_commission": r["total_commission"],
            "total_net_receivable": r["total_net_receivable"],
            "total_received": r["total_received"],
            "total_pending": r["total_pending"],
            "open_deals": r["open_deal_count"],
            "closed_deals": r["closed_deal_count"],
            "total_deals": r["total_deals"],
            "last_deal_date": r.get("last_deal_date"),
        } for r in results],
    }

