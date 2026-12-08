"""Finance router: Loans, Interest, Staff Advances, Audit Logs"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
import uuid, json

from deps import db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log
from staff_advance_models import AdvanceCreate as StaffAdvanceRequest, AdvanceSettlement as SettlementRequest
from staff_advance_service import create_advance as connected_create_advance, settle_advance as connected_settle_advance
from staff_advance_reads import list_advances, advance_detail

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
async def get_staff_advances(staff_party_id: Optional[str] = None, status: Optional[str] = None,
    site_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
    search: Optional[str] = None, page: int = Query(1, ge=1, le=200), limit: int = Query(50, ge=1, le=100),
    cursor_date: Optional[str] = None, cursor_id: Optional[str] = None,
    user: dict = Depends(require_permission("advance_view"))):
    return await list_advances(user, staff_party_id=staff_party_id, status=status, site_id=site_id,
        date_from=date_from, date_to=date_to, search=search, page=page, limit=limit, cursor_date=cursor_date, cursor_id=cursor_id)


@router.get("/staff-advances/{advance_id}")
async def get_staff_advance(advance_id: str, user: dict = Depends(require_permission("advance_view"))):
    return await advance_detail(user, advance_id)

@router.post("/staff-advances")
async def create_staff_advance(request: StaffAdvanceRequest, user: dict = Depends(require_permission("advance_create"))):
    return await connected_create_advance(request, user)

@router.post("/staff-advances/{advance_id}/settle")
async def settle_advance(advance_id: str, request: SettlementRequest, user: dict = Depends(require_permission("advance_create"))):
    return await connected_settle_advance(request, advance_id, user)

# ═══ AUDIT LOGS ═══

@router.get("/audit-logs")
async def get_audit_logs(entity_type: Optional[str] = None, entity_id: Optional[str] = None, user_id: Optional[str] = None, from_date: Optional[str] = None, to_date: Optional[str] = None, page: int = Query(1, ge=1), limit: int = Query(50, ge=0, le=500), oldest_first: bool = False, user: dict = Depends(require_permission("audit_view"))):
    query = {"company_id": user["company_id"]}
    from transaction_queries import site_scope
    scope = site_scope(user)
    if scope:   # a site-limited person: only his own sites' history and his own actions (company-wide history stays with the owner)
        query["$and"] = [{"$or": [{"site_id": scope["site_id"]}, {"user_id": user["id"]}]}]
    seen = dict(query)   # the filter dropdown's types come from the rows this person may see
    if entity_type: query["entity_type"] = entity_type
    if entity_id: query["entity_id"] = entity_id
    if user_id: query["user_id"] = user_id
    if from_date: query["created_at"] = {"$gte": from_date}
    if to_date: query.setdefault("created_at", {})["$lte"] = to_date
    skip = (page - 1) * limit
    total = await db.audit_logs.count_documents(query)
    # limit=0 asks only for the total and the entity types (filter dropdown), never for every row.
    logs = await db.audit_logs.find(query, {"_id": 0}).sort("created_at", 1 if oldest_first else -1).skip(skip).limit(limit).to_list(limit) if limit else []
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
    entity_types = await db.audit_logs.distinct("entity_type", seen if scope else {"company_id": user["company_id"]})
    entity_types = sorted([t for t in entity_types if t])
    return {"logs": logs, "total": total, "page": page, "limit": limit, "pages": (total + limit - 1) // limit if limit else 0, "entity_types": entity_types}
