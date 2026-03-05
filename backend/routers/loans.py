"""Loan Module — Auto-schedule, daily accrual, editable interest with audit."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone, date, timedelta
from calendar import monthrange
import uuid

from deps import db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log

router = APIRouter(prefix="/api/loans-v2", tags=["Loans"])


# ── Models ────────────────────────────────────────────────────────────────────

class LoanCreateReq(BaseModel):
    lender_type: str = "PARTY"           # BANK | PARTY
    lender_bank_id: Optional[str] = None
    lender_party_id: Optional[str] = None
    loan_name: Optional[str] = None
    start_date: str
    principal_amount: float
    interest_rate: float
    interest_frequency: str = "MONTHLY"
    repayment_type: str = "INTEREST_ONLY"
    day_count_convention: str = "ACTUAL/365"
    tenure_months: Optional[int] = None
    site_id: Optional[str] = None
    bank_account_id: Optional[str] = None
    notes: Optional[str] = None

class LoanUpdateReq(BaseModel):
    interest_rate: Optional[float] = None
    interest_frequency: Optional[str] = None
    status: Optional[str] = None
    tenure_months: Optional[int] = None
    notes: Optional[str] = None

class DisbReq(BaseModel):
    date: str
    amount: float
    bank_account_id: Optional[str] = None
    reference: Optional[str] = None
    remarks: Optional[str] = None

class PayReq(BaseModel):
    date: str
    amount_total: float
    allocation_interest: Optional[float] = None
    allocation_principal: Optional[float] = None
    linked_schedule_id: Optional[str] = None
    bank_account_id: Optional[str] = None
    remarks: Optional[str] = None

class OverrideReq(BaseModel):
    interest_due_override: float
    reason: str


# ── Schedule helpers ──────────────────────────────────────────────────────────

def _period_end(start: date, freq: str) -> date:
    if freq == "MONTHLY":
        m = start.month % 12 + 1
        y = start.year + (1 if start.month == 12 else 0)
        return date(y, m, 1) - timedelta(days=1)
    elif freq == "QUARTERLY":
        m = start.month + 3
        y = start.year + (m - 1) // 12
        m = ((m - 1) % 12) + 1
        return date(y, m, monthrange(y, m)[1])
    elif freq == "HALF_YEARLY":
        m = start.month + 6
        y = start.year + (m - 1) // 12
        m = ((m - 1) % 12) + 1
        return date(y, m, monthrange(y, m)[1])
    elif freq == "YEARLY":
        return date(start.year + 1, start.month, start.day) - timedelta(days=1)
    return date(start.year, start.month, monthrange(start.year, start.month)[1])


def _calc_interest(ps: date, pe: date, principal: float, rate: float, conv: str) -> float:
    if principal <= 0:
        return 0.0
    base = 360.0 if "360" in conv else 365.0
    days = (pe - ps).days + 1
    return round(principal * (rate / 100) * days / base, 2)


def _outstanding_fn(disbs, pays, principal):
    def fn(d: date) -> float:
        disb_total = sum(float(x["amount"]) for x in disbs if date.fromisoformat(x["date"]) <= d)
        repaid     = sum(float(x.get("allocation_principal") or 0) for x in pays if date.fromisoformat(x["date"]) <= d)
        return max(0.0, (disb_total or principal) - repaid)
    return fn


async def ensure_schedule(loan_id: str, cid: str) -> int:
    loan = await db.loans_v2.find_one({"id": loan_id, "company_id": cid}, {"_id": 0})
    if not loan or loan.get("status") != "active":
        return 0

    start_dt = date.fromisoformat(loan["start_date"])
    rate     = float(loan.get("interest_rate", 0))
    freq     = loan.get("interest_frequency", "MONTHLY")
    conv     = loan.get("day_count_convention", "ACTUAL/365")
    principal = float(loan.get("principal_amount", 0))
    tenure   = loan.get("tenure_months")
    today    = date.today()

    if tenure:
        horizon = start_dt
        for _ in range(tenure):
            horizon = _period_end(horizon, freq) + timedelta(days=1)
        horizon = horizon - timedelta(days=1)
    else:
        horizon = today + timedelta(days=400)

    existing = {e["period_start_date"] for e in
                await db.loan_schedule_v2.find({"loan_id": loan_id}, {"_id": 0, "period_start_date": 1}).to_list(10000)}
    disbs = await db.loan_disbursements_v2.find({"loan_id": loan_id}, {"_id": 0, "date": 1, "amount": 1}).to_list(5000)
    pays  = await db.loan_payments_v2.find({"loan_id": loan_id}, {"_id": 0, "date": 1, "allocation_principal": 1}).to_list(5000)
    outstanding = _outstanding_fn(disbs, pays, principal)

    new_entries = []
    ps = start_dt
    while ps <= horizon:
        pe = _period_end(ps, freq)
        if pe > horizon:
            pe = horizon
        ps_str = ps.isoformat()
        pe_str = pe.isoformat()
        if ps_str not in existing:
            p_out    = outstanding(ps)
            interest = _calc_interest(ps, pe, p_out, rate, conv)
            new_entries.append({
                "id": str(uuid.uuid4()), "company_id": cid, "loan_id": loan_id,
                "period_start_date": ps_str, "period_end_date": pe_str,
                "due_date": pe_str,
                "interest_due_system": interest,
                "interest_due_override": None,
                "interest_due_final": interest,
                "principal_due": 0.0,
                "interest_paid": 0.0,
                "status": "DUE" if pe <= today else "UPCOMING",
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        ps = pe + timedelta(days=1)
        if ps > horizon:
            break

    if new_entries:
        await db.loan_schedule_v2.insert_many(new_entries)

    await db.loan_schedule_v2.update_many(
        {"loan_id": loan_id, "status": "UPCOMING", "due_date": {"$lte": today.isoformat()}},
        {"$set": {"status": "DUE"}}
    )
    return len(new_entries)


async def recompute_interest(loan_id: str, cid: str):
    loan = await db.loans_v2.find_one({"id": loan_id, "company_id": cid}, {"_id": 0})
    if not loan:
        return
    rate      = float(loan.get("interest_rate", 0))
    conv      = loan.get("day_count_convention", "ACTUAL/365")
    principal = float(loan.get("principal_amount", 0))
    disbs     = await db.loan_disbursements_v2.find({"loan_id": loan_id}, {"_id": 0, "date": 1, "amount": 1}).to_list(5000)
    pays      = await db.loan_payments_v2.find({"loan_id": loan_id}, {"_id": 0, "date": 1, "allocation_principal": 1}).to_list(5000)
    outstanding = _outstanding_fn(disbs, pays, principal)
    open_entries = await db.loan_schedule_v2.find(
        {"loan_id": loan_id, "status": {"$in": ["DUE", "UPCOMING", "PARTIAL"]},
         "interest_due_override": None},
        {"_id": 0, "id": 1, "period_start_date": 1, "period_end_date": 1}
    ).to_list(5000)
    for e in open_entries:
        ps = date.fromisoformat(e["period_start_date"])
        pe = date.fromisoformat(e["period_end_date"])
        new_int = _calc_interest(ps, pe, outstanding(ps), rate, conv)
        await db.loan_schedule_v2.update_one(
            {"id": e["id"]},
            {"$set": {"interest_due_system": new_int, "interest_due_final": new_int}}
        )


async def _lender_display(loan: dict) -> str:
    if loan.get("lender_type") == "BANK":
        b = await db.bank_accounts.find_one({"id": loan.get("lender_bank_id")}, {"_id": 0, "name": 1})
        return b["name"] if b else "Unknown Bank"
    p = await db.parties.find_one({"id": loan.get("lender_party_id")}, {"_id": 0, "name": 1})
    return p["name"] if p else loan.get("lender_name", "Unknown")


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/lenders")
async def get_lenders(user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    banks   = await db.bank_accounts.find({"company_id": cid}, {"_id": 0, "id": 1, "bank_name": 1, "name": 1, "account_number": 1, "account_no": 1}).to_list(200)
    parties = await db.parties.find({"company_id": cid, "party_type": "lender", "status": "active"}, {"_id": 0, "id": 1, "name": 1, "phone": 1}).to_list(500)
    return {
        "banks":   [{"id": b["id"], "name": b.get("bank_name") or b.get("name", "Bank"), "account_number": b.get("account_number") or b.get("account_no", ""), "lender_type": "BANK"} for b in banks],
        "parties": [{"id": p["id"], "name": p["name"], "phone": p.get("phone", ""), "lender_type": "PARTY"} for p in parties],
    }


@router.get("/by-party/{party_id}")
async def get_loans_by_party(party_id: str, user: dict = Depends(get_current_user)):
    """Get active loans for a specific lender party — used by Payment module for cross-linking."""
    cid = user["company_id"]
    loans = await db.loans_v2.find(
        {"company_id": cid, "status": "active",
         "$or": [{"lender_party_id": party_id}, {"lender_bank_id": party_id}]},
        {"_id": 0, "id": 1, "loan_name": 1, "loan_no": 1, "principal_amount": 1, "outstanding_amount": 1}
    ).to_list(50)
    return {"loans": loans}


@router.get("")
async def list_loans(
    status: Optional[str] = None,
    lender_type: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    user: dict = Depends(require_permission("loan_view"))
):
    cid = user["company_id"]
    q: dict = {"company_id": cid}
    if status:      q["status"]      = status
    if lender_type: q["lender_type"] = lender_type
    if date_from:   q.setdefault("start_date", {})["$gte"] = date_from
    if date_to:     q.setdefault("start_date", {})["$lte"] = date_to

    loans = await db.loans_v2.find(q, {"_id": 0}).sort("created_at", -1).to_list(500)
    today = date.today().isoformat()

    bank_ids  = {l["lender_bank_id"]  for l in loans if l.get("lender_bank_id")}
    party_ids = {l["lender_party_id"] for l in loans if l.get("lender_party_id")}
    bank_map  = {b["id"]: b["name"] for b in await db.bank_accounts.find({"id": {"$in": list(bank_ids)}},  {"_id": 0, "id": 1, "name": 1}).to_list(200)} if bank_ids  else {}
    party_map = {p["id"]: p["name"] for p in await db.parties.find(    {"id": {"$in": list(party_ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(200)} if party_ids else {}

    loan_ids = [l["id"] for l in loans]
    sched_agg = await db.loan_schedule_v2.aggregate([
        {"$match": {"loan_id": {"$in": loan_ids}}},
        {"$group": {
            "_id": "$loan_id",
            "total_due":  {"$sum": {"$cond": [{"$in": ["$status", ["DUE", "PARTIAL"]]}, "$interest_due_final", 0]}},
            "total_paid": {"$sum": "$interest_paid"},
            "next_due":   {"$min": {"$cond": [{"$and": [{"$in": ["$status", ["DUE", "UPCOMING"]]}, {"$gte": ["$due_date", today]}]}, "$due_date", None]}},
        }}
    ]).to_list(500)
    sched_map = {s["_id"]: s for s in sched_agg}

    for l in loans:
        lt = l.get("lender_type", "PARTY")
        l["lender_display_name"] = (
            bank_map.get(l.get("lender_bank_id", ""), l.get("lender_name", ""))
            if lt == "BANK" else
            party_map.get(l.get("lender_party_id", ""), l.get("lender_name", ""))
        )
        sm = sched_map.get(l["id"], {})
        l["interest_due_unpaid"] = round(sm.get("total_due",  0), 2)
        l["interest_paid_total"] = round(sm.get("total_paid", 0), 2)
        l["next_due_date"]       = sm.get("next_due")
    return {"loans": loans}


@router.post("")
async def create_loan(req: LoanCreateReq, user: dict = Depends(require_permission("loan_manage"))):
    cid = user["company_id"]
    if req.lender_type == "BANK" and not req.lender_bank_id:
        raise HTTPException(400, "Select a bank")
    if req.lender_type == "PARTY" and not req.lender_party_id:
        raise HTTPException(400, "Select a lender party")

    if req.lender_type == "BANK":
        b = await db.bank_accounts.find_one({"id": req.lender_bank_id}, {"_id": 0, "name": 1})
        lname = b["name"] if b else "Bank"
    else:
        p = await db.parties.find_one({"id": req.lender_party_id}, {"_id": 0, "name": 1})
        lname = p["name"] if p else "Lender"

    loan_no   = await get_next_number(cid, "loan_v2", "LOAN")
    loan_name = req.loan_name or f"{lname} Loan — {req.start_date}"
    loan = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "loan_no": loan_no, "loan_name": loan_name,
        "lender_type": req.lender_type,
        "lender_bank_id": req.lender_bank_id,
        "lender_party_id": req.lender_party_id,
        "lender_name": lname,
        "start_date": req.start_date,
        "principal_amount": req.principal_amount,
        "outstanding_amount": req.principal_amount,
        "interest_rate": req.interest_rate,
        "interest_frequency": req.interest_frequency,
        "repayment_type": req.repayment_type,
        "day_count_convention": req.day_count_convention,
        "tenure_months": req.tenure_months,
        "site_id": req.site_id,
        "bank_account_id": req.bank_account_id,
        "status": "active", "notes": req.notes,
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.loans_v2.insert_one(loan)
    generated = await ensure_schedule(loan["id"], cid)
    return {"message": "Loan created", "loan": serialize_doc(loan), "schedules_generated": generated or 0}


@router.get("/pnl-interest")
async def pnl_interest(date_from: Optional[str] = None, date_to: Optional[str] = None,
                       user: dict = Depends(get_current_user)):
    """Total interest accrued (due) for P&L integration."""
    cid = user["company_id"]
    loan_ids = [l["id"] for l in await db.loans_v2.find({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1}).to_list(500)]
    q: dict = {"loan_id": {"$in": loan_ids}}
    if date_from: q["period_end_date"] = {"$gte": date_from}
    if date_to:   q.setdefault("period_end_date", {})["$lte"] = date_to
    agg = await db.loan_schedule_v2.aggregate([
        {"$match": q},
        {"$group": {"_id": None, "accrued": {"$sum": "$interest_due_final"}, "paid": {"$sum": "$interest_paid"}}}
    ]).to_list(1)
    sm = agg[0] if agg else {}
    return {"total_interest_accrued": round(sm.get("accrued", 0), 2), "total_interest_paid": round(sm.get("paid", 0), 2)}


@router.get("/{loan_id}")
async def get_loan(loan_id: str, user: dict = Depends(require_permission("loan_view"))):
    loan = await db.loans_v2.find_one({"id": loan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not loan: raise HTTPException(404, "Loan not found")
    loan["lender_display_name"] = await _lender_display(loan)
    await ensure_schedule(loan_id, user["company_id"])
    sched = await db.loan_schedule_v2.find({"loan_id": loan_id}, {"_id": 0, "interest_due_final": 1, "interest_paid": 1, "status": 1, "due_date": 1}).to_list(2000)
    disbs = await db.loan_disbursements_v2.find({"loan_id": loan_id}, {"_id": 0, "amount": 1}).to_list(1000)
    pays  = await db.loan_payments_v2.find({"loan_id": loan_id}, {"_id": 0, "allocation_principal": 1}).to_list(1000)
    total_disb    = sum(float(d["amount"]) for d in disbs) or loan["principal_amount"]
    total_int_due = sum(s["interest_due_final"] for s in sched if s["status"] in ("DUE", "PARTIAL"))
    total_int_paid = sum(s.get("interest_paid", 0) for s in sched)
    total_repaid  = sum(float(p.get("allocation_principal") or 0) for p in pays)
    today_str     = date.today().isoformat()
    next_due      = min((s["due_date"] for s in sched if s["status"] in ("DUE", "UPCOMING") and s["due_date"] >= today_str), default=None)
    loan["stats"] = {
        "principal_disbursed":   round(total_disb, 2),
        "principal_outstanding": round(max(0, total_disb - total_repaid), 2),
        "interest_due_unpaid":   round(total_int_due, 2),
        "interest_paid_total":   round(total_int_paid, 2),
        "next_due_date": next_due,
    }
    return loan


@router.put("/{loan_id}")
async def update_loan(loan_id: str, req: LoanUpdateReq, user: dict = Depends(require_permission("loan_manage"))):
    loan = await db.loans_v2.find_one({"id": loan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not loan: raise HTTPException(404, "Loan not found")
    upd = {k: v for k, v in req.dict().items() if v is not None}
    upd["updated_at"] = datetime.now(timezone.utc).isoformat()
    await db.loans_v2.update_one({"id": loan_id}, {"$set": upd})
    if req.interest_rate:
        await recompute_interest(loan_id, user["company_id"])
    return {"message": "Loan updated"}


@router.get("/{loan_id}/schedule")
async def get_schedule(
    loan_id: str,
    status: Optional[str] = None,
    period: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    user: dict = Depends(require_permission("loan_view"))
):
    loan = await db.loans_v2.find_one({"id": loan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not loan: raise HTTPException(404, "Loan not found")
    await ensure_schedule(loan_id, user["company_id"])
    q: dict = {"loan_id": loan_id}
    today = date.today()
    if period == "1Y":   q["period_start_date"] = {"$gte": (today - timedelta(days=365)).isoformat()}
    elif period == "2Y": q["period_start_date"] = {"$gte": (today - timedelta(days=730)).isoformat()}
    elif period == "3Y": q["period_start_date"] = {"$gte": (today - timedelta(days=1095)).isoformat()}
    else:
        if date_from: q.setdefault("period_start_date", {})["$gte"] = date_from
        if date_to:   q.setdefault("period_end_date",   {})["$lte"] = date_to
    if status: q["status"] = status
    entries = await db.loan_schedule_v2.find(q, {"_id": 0}).sort("period_start_date", 1).to_list(5000)
    total_due  = sum(e["interest_due_final"] for e in entries if e["status"] in ("DUE", "PARTIAL"))
    total_paid = sum(e.get("interest_paid", 0) for e in entries)
    return {"schedule": entries, "summary": {"total_due": round(total_due, 2), "total_paid": round(total_paid, 2), "count": len(entries)}}


@router.patch("/{loan_id}/schedule/{schedule_id}")
async def override_interest(loan_id: str, schedule_id: str, req: OverrideReq,
                            user: dict = Depends(require_permission("loan_manage"))):
    entry = await db.loan_schedule_v2.find_one({"id": schedule_id, "loan_id": loan_id}, {"_id": 0})
    if not entry: raise HTTPException(404, "Schedule entry not found")
    old_val = entry["interest_due_final"]
    await db.loan_schedule_v2.update_one({"id": schedule_id},
        {"$set": {"interest_due_override": req.interest_due_override, "interest_due_final": req.interest_due_override,
                  "updated_at": datetime.now(timezone.utc).isoformat()}})
    await db.loan_interest_audit.insert_one({
        "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "loan_id": loan_id, "schedule_id": schedule_id,
        "old_value": old_val, "new_value": req.interest_due_override,
        "reason": req.reason, "changed_by": user["id"],
        "changed_by_name": user.get("name", ""),
        "changed_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"message": "Interest due updated", "old": old_val, "new": req.interest_due_override}


@router.post("/{loan_id}/disbursements")
async def add_disbursement(loan_id: str, req: DisbReq, user: dict = Depends(require_permission("loan_manage"))):
    loan = await db.loans_v2.find_one({"id": loan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not loan: raise HTTPException(404, "Loan not found")
    d = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "loan_id": loan_id,
         "date": req.date, "amount": req.amount, "bank_account_id": req.bank_account_id,
         "reference": req.reference, "remarks": req.remarks, "created_by": user["id"],
         "created_at": datetime.now(timezone.utc).isoformat()}
    await db.loan_disbursements_v2.insert_one(d)
    await recompute_interest(loan_id, user["company_id"])
    return {"message": "Disbursement added", "disbursement": serialize_doc(d)}


@router.get("/{loan_id}/disbursements")
async def get_disbursements(loan_id: str, user: dict = Depends(require_permission("loan_view"))):
    entries = await db.loan_disbursements_v2.find({"loan_id": loan_id}, {"_id": 0}).sort("date", 1).to_list(1000)
    return {"disbursements": entries, "total": round(sum(e["amount"] for e in entries), 2)}


@router.post("/{loan_id}/payments")
async def add_payment(loan_id: str, req: PayReq, user: dict = Depends(require_permission("loan_manage"))):
    cid = user["company_id"]
    loan = await db.loans_v2.find_one({"id": loan_id, "company_id": cid}, {"_id": 0})
    if not loan: raise HTTPException(404, "Loan not found")
    alloc_int  = req.allocation_interest  if req.allocation_interest  is not None else req.amount_total
    alloc_prin = req.allocation_principal if req.allocation_principal is not None else 0.0
    now_ts = datetime.now(timezone.utc).isoformat()
    pay = {"id": str(uuid.uuid4()), "company_id": cid, "loan_id": loan_id,
           "date": req.date, "amount_total": req.amount_total,
           "allocation_interest": alloc_int, "allocation_principal": alloc_prin,
           "linked_schedule_id": req.linked_schedule_id, "bank_account_id": req.bank_account_id,
           "remarks": req.remarks, "created_by": user["id"],
           "created_at": now_ts}
    await db.loan_payments_v2.insert_one(pay)
    if alloc_int > 0:
        remaining = alloc_int
        due_list = await db.loan_schedule_v2.find(
            {"loan_id": loan_id, "status": {"$in": ["DUE", "PARTIAL"]}},
            {"_id": 0, "id": 1, "interest_due_final": 1, "interest_paid": 1}
        ).sort("period_start_date", 1).to_list(500)
        for e in due_list:
            if remaining <= 0: break
            unpaid  = e["interest_due_final"] - e.get("interest_paid", 0)
            applied = min(remaining, unpaid)
            new_paid   = round(e.get("interest_paid", 0) + applied, 2)
            new_status = "PAID" if new_paid >= e["interest_due_final"] else "PARTIAL"
            await db.loan_schedule_v2.update_one({"id": e["id"]},
                {"$set": {"interest_paid": new_paid, "status": new_status}})
            remaining = round(remaining - applied, 2)

    # ── DUAL WRITE: Also create record in main payments collection ────────────
    # This ensures loan payments show in Payment ledger, profit engine, reports
    lender_party_id = loan.get("lender_party_id") or loan.get("lender_bank_id")
    site_id = loan.get("site_id")
    if not site_id:
        office = await db.sites.find_one({"company_id": cid, "is_office": True}, {"_id": 0})
        site_id = office["id"] if office else None
    if site_id and lender_party_id:
        site = await db.sites.find_one({"id": site_id}, {"_id": 0})
        payment_no = await get_next_number(cid, "payment", "PAY")
        main_payment = {
            "id": str(uuid.uuid4()), "company_id": cid,
            "payment_no": payment_no, "payment_date": req.date,
            "payment_type": "loan_repayment",
            "site_id": site_id,
            "project_id": site.get("project_id") if site else None,
            "party_id": lender_party_id,
            "party_type": loan.get("lender_type", "PARTY").lower(),
            "bank_account_id": req.bank_account_id,
            "is_cash": False, "is_audit": True,
            "amount": req.amount_total,
            "reference_no": loan.get("loan_no", ""),
            "remarks": req.remarks or f"Loan Repayment - {loan.get('loan_name', '')}",
            "source_module": "loan",
            "source_loan_id": loan_id,
            "source_loan_payment_id": pay["id"],
            "checked_status": "unchecked",
            "created_by": user["id"],
            "created_at": now_ts, "updated_at": now_ts,
        }
        await db.payments.insert_one(main_payment)

    return {"message": "Payment recorded", "payment": serialize_doc(pay)}


@router.get("/{loan_id}/payments")
async def get_payments(loan_id: str, user: dict = Depends(require_permission("loan_view"))):
    entries = await db.loan_payments_v2.find({"loan_id": loan_id}, {"_id": 0}).sort("date", -1).to_list(1000)
    return {"payments": entries, "total": round(sum(e["amount_total"] for e in entries), 2)}


@router.get("/{loan_id}/audit")
async def get_audit(loan_id: str, user: dict = Depends(require_permission("loan_view"))):
    entries = await db.loan_interest_audit.find({"loan_id": loan_id}, {"_id": 0}).sort("changed_at", -1).to_list(500)
    return {"audit": entries}
