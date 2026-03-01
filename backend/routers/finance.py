"""Finance router: Loans, Interest, Staff Advances, Audit Logs"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
import uuid, json

from deps import db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log

router = APIRouter(prefix="/api", tags=["Finance"])

# ── Request Models ──

class LoanRequest(BaseModel):
    lender_party_id: str
    principal_amount: float
    interest_rate: float
    start_date: str
    end_date: Optional[str] = None
    repayment_terms: Optional[str] = None
    bank_account_id: Optional[str] = None
    remarks: Optional[str] = None

class InterestEntryRequest(BaseModel):
    period_label: str
    interest_due: float
    interest_paid: float
    remarks: Optional[str] = None

class StaffAdvanceRequest(BaseModel):
    advance_date: str
    staff_party_id: str
    amount: float
    bank_account_id: Optional[str] = None
    is_cash: bool = True
    purpose: Optional[str] = None
    remarks: Optional[str] = None

class SettlementRequest(BaseModel):
    settlement_date: str
    amount: float
    remarks: Optional[str] = None

# ═══ LOANS ═══

@router.get("/loans")
async def get_loans(status: Optional[str] = None, user: dict = Depends(require_permission("loan_view"))):
    query = {"company_id": user["company_id"]}
    if status: query["status"] = status
    loans = await db.loans.find(query, {"_id": 0}).to_list(100)
    # Bulk prefetch lender parties (eliminates N+1)
    lender_ids = {l.get("lender_party_id") for l in loans if l.get("lender_party_id")}
    party_map = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(lender_ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if lender_ids else {}
    for loan in loans:
        loan["lender_name"] = party_map.get(loan.get("lender_party_id"))
    return {"loans": loans}

@router.post("/loans")
async def create_loan(request: LoanRequest, user: dict = Depends(require_permission("loan_manage"))):
    if not request.lender_party_id: raise HTTPException(status_code=400, detail="Lender party is required")
    loan_no = await get_next_number(user["company_id"], "loan", "LOAN")
    loan = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "loan_no": loan_no, "lender_party_id": request.lender_party_id, "principal_amount": request.principal_amount, "interest_rate": request.interest_rate, "start_date": request.start_date, "end_date": request.end_date, "repayment_terms": request.repayment_terms, "bank_account_id": request.bank_account_id, "status": "active", "remarks": request.remarks, "checked_status": "unchecked", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.loans.insert_one(loan)
    return {"message": "Loan created", "loan": serialize_doc(loan)}

@router.get("/loans/{loan_id}/interest-entries")
async def get_interest_entries(loan_id: str, user: dict = Depends(get_current_user)):
    loan = await db.loans.find_one({"id": loan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not loan: raise HTTPException(status_code=404, detail="Loan not found")
    entries = await db.interest_entries.find({"loan_id": loan_id, "company_id": user["company_id"]}, {"_id": 0}).sort("created_at", -1).to_list(500)
    total_due = sum(e.get("interest_due", 0) for e in entries)
    total_paid = sum(e.get("interest_paid", 0) for e in entries)
    balance = total_due - total_paid
    return {"entries": entries, "summary": {"total_due": total_due, "total_paid": total_paid, "balance": balance, "status": "advance" if balance < 0 else ("paid" if balance == 0 else "due")}}

@router.post("/loans/{loan_id}/interest-entries")
async def create_interest_entry(loan_id: str, request: InterestEntryRequest, user: dict = Depends(require_permission("loan_manage"))):
    loan = await db.loans.find_one({"id": loan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not loan: raise HTTPException(status_code=404, detail="Loan not found")
    entry_no = await get_next_number(user["company_id"], "interest", "INT")
    balance = request.interest_due - request.interest_paid
    entry = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "loan_id": loan_id, "entry_no": entry_no, "period_label": request.period_label, "interest_due": request.interest_due, "interest_paid": request.interest_paid, "balance": balance, "status": "advance" if balance < 0 else ("paid" if balance == 0 else "due"), "remarks": request.remarks, "checked_status": "unchecked", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.interest_entries.insert_one(entry)
    await create_audit_log(user["company_id"], "interest_entry", entry["id"], "create", user["id"], user["name"], after_data=entry)
    return {"message": "Interest entry created", "entry": serialize_doc(entry)}

# ═══ STAFF ADVANCES ═══

@router.get("/staff-advances")
async def get_staff_advances(staff_party_id: Optional[str] = None, status: Optional[str] = None, user: dict = Depends(require_permission("advance_view"))):
    query = {"company_id": user["company_id"]}
    if staff_party_id: query["staff_party_id"] = staff_party_id
    if status: query["status"] = status
    advances = await db.staff_advances.find(query, {"_id": 0}).to_list(500)
    # Bulk prefetch staff parties (eliminates N+1)
    staff_ids = {a.get("staff_party_id") for a in advances if a.get("staff_party_id")}
    party_map = {p["id"]: p["name"] for p in await db.parties.find({"id": {"$in": list(staff_ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if staff_ids else {}
    for advance in advances:
        advance["staff_name"] = party_map.get(advance.get("staff_party_id"))
    return {"advances": advances}

@router.post("/staff-advances")
async def create_staff_advance(request: StaffAdvanceRequest, user: dict = Depends(require_permission("advance_create"))):
    advance_no = await get_next_number(user["company_id"], "advance", "ADV")
    advance = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "advance_no": advance_no, "advance_date": request.advance_date, "staff_party_id": request.staff_party_id, "amount": request.amount, "bank_account_id": request.bank_account_id, "is_cash": request.is_cash, "purpose": request.purpose, "status": "outstanding", "settled_amount": 0, "remarks": request.remarks, "checked_status": "unchecked", "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat(), "updated_at": datetime.now(timezone.utc).isoformat()}
    await db.staff_advances.insert_one(advance)
    return {"message": "Advance created", "advance": serialize_doc(advance)}

@router.post("/staff-advances/{advance_id}/settle")
async def settle_advance(advance_id: str, request: SettlementRequest, user: dict = Depends(require_permission("advance_create"))):
    advance = await db.staff_advances.find_one({"id": advance_id, "company_id": user["company_id"]}, {"_id": 0})
    if not advance: raise HTTPException(status_code=404, detail="Advance not found")
    if advance["status"] == "settled": raise HTTPException(status_code=400, detail="Advance already fully settled")
    if request.amount <= 0: raise HTTPException(status_code=400, detail="Settlement amount must be positive")
    new_settled = advance.get("settled_amount", 0) + request.amount
    remaining = advance["amount"] - new_settled
    new_status = "settled" if remaining <= 0 else "partially_settled"
    settlement = {"date": request.settlement_date, "amount": request.amount, "remarks": request.remarks, "settled_by": user["id"], "settled_at": datetime.now(timezone.utc).isoformat()}
    existing_settlements = advance.get("settlements", [])
    existing_settlements.append(settlement)
    await db.staff_advances.update_one({"id": advance_id}, {"$set": {"settled_amount": new_settled, "status": new_status, "settlements": existing_settlements, "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(user["company_id"], "staff_advance", advance_id, "settle", user["id"], user["name"], before_data={"settled_amount": advance.get("settled_amount", 0), "status": advance["status"]}, after_data={"settled_amount": new_settled, "status": new_status})
    return {"message": f"Advance {new_status}", "settled_amount": new_settled, "remaining": max(0, remaining), "status": new_status}

# ═══ AUDIT LOGS ═══

@router.get("/audit-logs")
async def get_audit_logs(entity_type: Optional[str] = None, entity_id: Optional[str] = None, user_id: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = 1, limit: int = 50, user: dict = Depends(require_permission("audit_view"))):
    query = {"company_id": user["company_id"]}
    if entity_type: query["entity_type"] = entity_type
    if entity_id: query["entity_id"] = entity_id
    if user_id: query["user_id"] = user_id
    if from_date: query["created_at"] = {"$gte": from_date}
    if to_date: query.setdefault("created_at", {})["$lte"] = to_date
    skip = (page - 1) * limit
    total = await db.audit_logs.count_documents(query)
    logs = await db.audit_logs.find(query, {"_id": 0}).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    # Bulk prefetch user data
    _log_uids = {log.get("user_id") for log in logs if log.get("user_id")}
    _log_um = {u["id"]: u for u in await db.users.find({"id": {"$in": list(_log_uids)}}, {"_id": 0, "id": 1, "name": 1, "phone": 1}).to_list(500)} if _log_uids else {}
    for log in logs:
        for field in ["before_data", "after_data", "changes"]:
            if log.get(field):
                try: log[field] = json.loads(json.dumps(log[field], default=str))
                except Exception: log[field] = None
        if log.get("user_id"):
            _u = _log_um.get(log["user_id"])
            log["user_phone"] = _u["phone"] if _u else None
    # FIX D043: Include distinct entity_types for dynamic frontend dropdowns
    entity_types = await db.audit_logs.distinct("entity_type", {"company_id": user["company_id"]})
    entity_types = sorted([t for t in entity_types if t])
    return {"logs": logs, "total": total, "page": page, "limit": limit, "pages": (total + limit - 1) // limit, "entity_types": entity_types}
