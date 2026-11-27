"""
Salary Module — Staff salary entry with auto site resolution.
- If staff has assigned_site_id → salary posts to that site
- Otherwise → salary posts to Office Site
- Creates a payment record for profit engine integration
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone
import uuid

from deps import db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log
from transaction_queries import site_scope, assert_site_access
from payment_sources import payment_bank
from ledger_periods import validate_period
from payroll_recoveries import period_end

router = APIRouter(prefix="/api/salary", tags=["Salary"])


class SalaryEntry(BaseModel):
    staff_party_id: str
    amount: float
    salary_month: str  # e.g. "2026-02"
    payment_date: str
    payment_mode: str = "bank"  # bank | cash | upi
    bank_account_id: Optional[str] = None
    is_cash: bool = False
    pay_from_wallet_id: Optional[str] = None   # cash salary from this wallet; empty = Factory Cash
    remarks: Optional[str] = None
    override_site_id: Optional[str] = None  # admin only


async def _resolve_salary_site(company_id: str, staff_party_id: str, override_site_id: str = None):
    """Resolve which site this salary posts to."""
    if override_site_id:
        site = await db.sites.find_one({"id": override_site_id, "company_id": company_id}, {"_id": 0})
        if site:
            return site["id"], site["name"], "admin_override"

    party = await db.parties.find_one({"id": staff_party_id, "company_id": company_id}, {"_id": 0})
    if party and party.get("assigned_site_id"):
        site = await db.sites.find_one({"id": party["assigned_site_id"], "company_id": company_id}, {"_id": 0})
        if site:
            return site["id"], site["name"], "staff_assigned"

    office = await db.sites.find_one({"company_id": company_id, "is_office": True}, {"_id": 0})
    if office:
        return office["id"], office["name"], "office_default"
    return None, "Unknown", "none"


@router.post("/entries")
async def create_salary_entry(req: SalaryEntry, user: dict = Depends(require_permission("salary_create"))):
    cid = user["company_id"]
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")

    party = await db.parties.find_one({"id": req.staff_party_id, "company_id": cid}, {"_id": 0})
    if not party:
        raise HTTPException(status_code=404, detail="Staff party not found")
    if party.get("party_type") != "staff":
        raise HTTPException(status_code=400, detail="Party must be of type 'staff'")

    # Admin override check
    if req.override_site_id and not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only admin can override salary site")

    site_id, site_name, source = await _resolve_salary_site(cid, req.staff_party_id, req.override_site_id)
    if not site_id:
        raise HTTPException(status_code=400, detail="No valid site found for salary posting")
    assert_site_access(user, site_id)
    period_end(req.salary_month)
    validate_period(None, req.payment_date)
    req.bank_account_id = await payment_bank(user, req.is_cash, req.bank_account_id)
    from factory_cash import cash_precheck, prepare_cash, commit_cash
    await cash_precheck(user, req.is_cash, req.amount, req.payment_date, req.pay_from_wallet_id)

    # Duplicate check for same staff + month
    existing = await db.salary_entries.find_one({
        "company_id": cid, "staff_party_id": req.staff_party_id, "salary_month": req.salary_month
    })
    if existing:
        raise HTTPException(status_code=400, detail=f"Salary already recorded for {party['name']} for {req.salary_month}")

    salary_no = await get_next_number(cid, "salary", "SAL")
    now = datetime.now(timezone.utc).isoformat()

    # Get site's project_id
    site_doc = await db.sites.find_one({"id": site_id, "company_id": cid}, {"_id": 0, "project_id": 1})

    entry = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "salary_no": salary_no,
        "staff_party_id": req.staff_party_id,
        "staff_name": party.get("name", ""),
        "salary_month": req.salary_month,
        "amount": req.amount,
        "site_id": site_id, "site_name": site_name,
        "site_resolution": source,
        "payment_date": req.payment_date,
        "payment_mode": req.payment_mode,
        "bank_account_id": req.bank_account_id,
        "is_cash": req.is_cash,
        "remarks": req.remarks,
        "checked_status": "unchecked",
        "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now,
    }
    await db.salary_entries.insert_one(entry)

    # Also create a payment record so it flows into profit engine
    payment_no = await get_next_number(cid, "payment", "PAY")
    payment = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "payment_no": payment_no,
        "payment_date": req.payment_date,
        "payment_type": "staff_salary",
        "site_id": site_id,
        "project_id": site_doc.get("project_id") if site_doc else None,
        "party_id": req.staff_party_id,
        "party_type": "staff",
        "bank_account_id": req.bank_account_id,
        "is_cash": req.is_cash,
        "amount": req.amount,
        "reference_no": salary_no,
        "remarks": f"Salary {req.salary_month} - {party['name']}",
        "salary_entry_id": entry["id"],
        "checked_status": "unchecked",
        "created_by": user["id"],
        "created_at": now, "updated_at": now,
    }
    cash_leg = await prepare_cash(user, payment, wallet_id=req.pay_from_wallet_id)
    await db.payments.insert_one(payment)
    await commit_cash(user, cash_leg)

    await create_audit_log(cid, "salary", entry["id"], "create", user["id"], user["name"],
                           after_data={"staff": party["name"], "month": req.salary_month, "amount": req.amount, "site": site_name, "resolution": source})

    return {"message": "Salary recorded", "entry": serialize_doc(entry), "payment_no": payment_no, "site_resolution": source}


@router.get("/entries")
async def list_salary_entries(
    salary_month: Optional[str] = None,
    staff_party_id: Optional[str] = None,
    site_id: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = Query(1, ge=1, le=200), limit: int = Query(50, ge=1, le=200),
    user: dict = Depends(get_current_user)
):
    q = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if salary_month: q["salary_month"] = salary_month
    if staff_party_id: q["staff_party_id"] = staff_party_id
    if date_from: q["payment_date"] = {"$gte": date_from}
    if date_to: q.setdefault("payment_date", {})["$lte"] = date_to
    total = await db.salary_entries.count_documents(q)
    entries = await db.salary_entries.find(q, {"_id": 0}).sort("payment_date", -1).skip((page - 1) * limit).limit(limit).to_list(limit)
    return {"entries": entries, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.get("/site-resolution/{staff_party_id}")
async def get_salary_site_resolution(staff_party_id: str, user: dict = Depends(get_current_user)):
    """Preview which site a salary will post to."""
    site_id, site_name, source = await _resolve_salary_site(user["company_id"], staff_party_id)
    party = await db.parties.find_one({"company_id": user["company_id"], "id": staff_party_id, "party_type": "staff"}, {"_id": 0, "id": 1})
    if not party or not site_id:
        raise HTTPException(404, "Staff posting site not found")
    assert_site_access(user, site_id)
    return {"site_id": site_id, "site_name": site_name, "source": source}
