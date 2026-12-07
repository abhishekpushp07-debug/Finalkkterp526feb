"""Loan Module — Auto-schedule, daily accrual, editable interest with audit."""
from rejected_rule import counting
from fastapi import APIRouter, Depends, HTTPException, Query
from typing import Optional
from datetime import datetime, timezone, date, timedelta
from dateutil.relativedelta import relativedelta
import uuid
import re

from deps import db, get_current_user, require_permission, serialize_doc, get_next_number, create_audit_log
from loan_models import LoanCreateReq, LoanUpdateReq, DisbReq, PayReq, OverrideReq
from loan_calculations import ist_today, period_end as _period_end, period_interest, outstanding_at, rounded
from transaction_queries import assert_site_access, site_scope
from materialized_changes import on_source_change
from payment_sources import loan_site
from loan_positions import loan_position, calculate_position, loan_sources, sources_for_loans

router = APIRouter(prefix="/api/loans-v2", tags=["Loans"])


async def _loan_record(loan_id, user):
    loan = await db.loans_v2.find_one({"id": loan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not loan:
        raise HTTPException(404, "Loan not found")
    if loan.get("site_id"):
        assert_site_access(user, loan["site_id"])
    elif site_scope(user):
        raise HTTPException(403, "Company-wide loan requires company-wide access")
    return loan


async def _event_allowed(loan, event_date, bank_id):
    if event_date < loan["start_date"]:
        raise HTTPException(400, "Transaction date cannot precede loan start date")
    if loan.get("status") != "active":
        raise HTTPException(400, "Loan is not active")
    if bank_id and not await db.bank_accounts.find_one({"id": bank_id, "company_id": loan["company_id"]}, {"_id": 0, "id": 1}):
        raise HTTPException(400, "Bank account not found in this company")


# ── Models ────────────────────────────────────────────────────────────────────

# ── Schedule helpers ──────────────────────────────────────────────────────────

def _calc_interest(ps: date, pe: date, principal: float, rate: float, conv: str) -> float:
    return period_interest(ps, pe, principal, rate, conv)


def _outstanding_fn(disbs, pays, principal):
    def fn(d: date) -> float:
        return float(outstanding_at(d, disbs, pays, principal))
    return fn


async def ensure_schedule(loan_id: str, cid: str) -> int:
    loan = await db.loans_v2.find_one({"id": loan_id, "company_id": cid}, {"_id": 0})
    if not loan or loan.get("status") != "active":
        return 0

    if loan.get("interest_contract_version") == 2:
        position = await loan_position(loan)
        new_rows = [{**row, "created_at": datetime.now(timezone.utc).isoformat()}
                    for row in position["schedule"] if not row["is_materialized"]]
        if new_rows:
            await db.loan_schedule_v2.insert_many(new_rows)
        return len(new_rows)

    start_dt = date.fromisoformat(loan["start_date"])
    rate     = float(loan.get("interest_rate", 0))
    freq     = loan.get("interest_frequency", "MONTHLY")
    conv     = loan.get("day_count_convention", "ACTUAL/365")
    principal = float(loan.get("principal_amount", 0))
    tenure   = loan.get("tenure_months")
    today    = ist_today()

    if tenure:
        horizon = start_dt + relativedelta(months=tenure) - timedelta(days=1)
    else:
        horizon = today + timedelta(days=400)

    existing = {e["period_start_date"] for e in
                await db.loan_schedule_v2.find({"loan_id": loan_id}, {"_id": 0, "period_start_date": 1}).to_list(None)}
    disbs = await db.loan_disbursements_v2.find(counting({"loan_id": loan_id}), {"_id": 0, "date": 1, "amount": 1}).to_list(None)
    pays  = await db.loan_payments_v2.find(counting({"loan_id": loan_id}), {"_id": 0, "date": 1, "allocation_principal": 1}).to_list(None)

    new_entries = []
    ps = start_dt
    while ps <= horizon:
        pe = _period_end(ps, freq)
        if pe > horizon:
            pe = horizon
        ps_str = ps.isoformat()
        pe_str = pe.isoformat()
        if ps_str not in existing:
            interest = period_interest(ps, pe, principal, rate, conv, disbs, pays)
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
    disbs     = await db.loan_disbursements_v2.find(counting({"loan_id": loan_id}), {"_id": 0, "date": 1, "amount": 1}).to_list(None)
    pays      = await db.loan_payments_v2.find(counting({"loan_id": loan_id}), {"_id": 0, "date": 1, "allocation_principal": 1}).to_list(None)
    open_entries = await db.loan_schedule_v2.find(
        {"loan_id": loan_id, "status": {"$in": ["DUE", "UPCOMING", "PARTIAL"]},
         "interest_due_override": None},
        {"_id": 0, "id": 1, "period_start_date": 1, "period_end_date": 1}
    ).to_list(None)
    for e in open_entries:
        ps = date.fromisoformat(e["period_start_date"])
        pe = date.fromisoformat(e["period_end_date"])
        new_int = period_interest(ps, pe, principal, rate, conv, disbs, pays)
        await db.loan_schedule_v2.update_one(
            {"id": e["id"]},
            {"$set": {"interest_due_system": new_int, "interest_due_final": new_int}}
        )


async def _lender_display(loan: dict) -> str:
    if loan.get("lender_type") == "BANK":
        b = await db.bank_accounts.find_one({"id": loan.get("lender_bank_id"), "company_id": loan["company_id"]}, {"_id": 0, "name": 1, "bank_name": 1, "account_name": 1})
        return (b or {}).get("bank_name") or (b or {}).get("account_name") or (b or {}).get("name") or loan.get("lender_name") or "Unknown Bank"
    p = await db.parties.find_one({"id": loan.get("lender_party_id"), "company_id": loan["company_id"]}, {"_id": 0, "name": 1})
    return (p or {}).get("name") or loan.get("lender_name", "Unknown")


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
         **site_scope(user),
         "$or": [{"lender_party_id": party_id}, {"lender_bank_id": party_id}]},
        {"_id": 0}
    ).to_list(50)
    office = await db.sites.find_one({"company_id": cid, "is_office": True}, {"_id": 0, "id": 1}) if any(not row.get("site_id") for row in loans) else None
    new_sources = await sources_for_loans([row for row in loans if row.get("interest_contract_version") == 2])
    for row in loans:
        row["payment_site_id"] = row.get("site_id") or (office or {}).get("id")
        if row.get("interest_contract_version") == 2:
            row["outstanding_amount"] = calculate_position(row, new_sources[row["id"]], ist_today())["stats"]["principal_outstanding"]
    return {"loans": loans}


@router.get("")
async def list_loans(
    status: Optional[str] = None,
    lender_type: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = Query(1, ge=1, le=10000),
    limit: int = Query(25, ge=1, le=100),
    search: Optional[str] = Query(None, max_length=120),
    cursor_date: Optional[str] = None,
    cursor_id: Optional[str] = None,
    user: dict = Depends(require_permission("loan_view"))
):
    cid = user["company_id"]
    q: dict = {"company_id": cid, **site_scope(user)}
    if status:      q["status"]      = status
    if lender_type: q["lender_type"] = lender_type
    if date_from:   q.setdefault("start_date", {})["$gte"] = date_from
    if date_to:     q.setdefault("start_date", {})["$lte"] = date_to
    if search:
        q["$or"] = [{field: {"$regex": re.escape(search.strip()), "$options": "i"}} for field in ("loan_name", "lender_name", "loan_no")]
    if bool(cursor_date) != bool(cursor_id):
        raise HTTPException(400, "Both loan cursor fields are required")
    if cursor_id:
        q = {"$and": [q, {"$or": [{"created_at": {"$lt": cursor_date}}, {"created_at": cursor_date, "id": {"$lt": cursor_id}}]}]}
    skip = 0 if cursor_id else (page - 1) * limit
    if skip > 10000:
        raise HTTPException(400, "Use cursor pagination beyond 10000 loans")

    loans = await db.loans_v2.find(q, {"_id": 0}).sort([("created_at", -1), ("id", -1)]).skip(skip).limit(limit + 1).max_time_ms(10000).to_list(limit + 1)
    has_more, loans = len(loans) > limit, loans[:limit]
    new_loans = [l for l in loans if l.get("interest_contract_version") == 2]
    source_map = await sources_for_loans(new_loans)
    today = ist_today().isoformat()

    bank_ids  = {l["lender_bank_id"]  for l in loans if l.get("lender_bank_id")}
    party_ids = {l["lender_party_id"] for l in loans if l.get("lender_party_id")}
    bank_map = {b["id"]: b.get("bank_name") or b.get("name", "") for b in await db.bank_accounts.find({"company_id": cid, "id": {"$in": list(bank_ids)}}, {"_id": 0, "id": 1, "name": 1, "bank_name": 1}).to_list(500)} if bank_ids else {}
    party_map = {p["id"]: p["name"] for p in await db.parties.find({"company_id": cid, "id": {"$in": list(party_ids)}}, {"_id": 0, "id": 1, "name": 1}).to_list(500)} if party_ids else {}

    loan_ids = [l["id"] for l in loans]
    sched_agg = await db.loan_schedule_v2.aggregate([
        {"$match": {"company_id": cid, "loan_id": {"$in": loan_ids}}},
        {"$set": {"status": {"$cond": [{"$and": [{"$eq": ["$status", "UPCOMING"]}, {"$lte": ["$due_date", today]}]}, "DUE", "$status"]}}},
        {"$group": {
            "_id": "$loan_id",
            "total_due":  {"$sum": {"$cond": [{"$in": ["$status", ["DUE", "PARTIAL"]]}, {"$max": [0, {"$subtract": ["$interest_due_final", {"$ifNull": ["$interest_paid", 0]}]}]}, 0]}},
            "total_paid": {"$sum": "$interest_paid"},
            "next_due":   {"$min": {"$cond": [{"$and": [{"$in": ["$status", ["DUE", "UPCOMING"]]}, {"$gte": ["$due_date", today]}]}, "$due_date", None]}},
        }}
    ]).to_list(500)
    sched_map = {s["_id"]: s for s in sched_agg}
    paid_rows = await db.loan_payments_v2.aggregate([
        {"$match": counting({"company_id": cid, "loan_id": {"$in": loan_ids}})},
        {"$group": {"_id": "$loan_id", "amount": {"$sum": "$allocation_interest"}}},
        {"$project": {"_id": 0, "loan_id": "$_id", "amount": 1}},
    ], maxTimeMS=10000).to_list(500)
    paid_map = {row["loan_id"]: row["amount"] for row in paid_rows}

    for l in loans:
        lt = l.get("lender_type", "PARTY")
        l["lender_display_name"] = (
            bank_map.get(l.get("lender_bank_id", ""), l.get("lender_name", ""))
            if lt == "BANK" else
            party_map.get(l.get("lender_party_id", ""), l.get("lender_name", ""))
        )
        sm = sched_map.get(l["id"], {})
        l["interest_due_unpaid"] = round(sm.get("total_due",  0), 2)
        l["interest_paid_total"] = round(paid_map.get(l["id"], 0), 2)
        l["next_due_date"]       = sm.get("next_due")
        if l.get("interest_contract_version") == 2:
            stats = calculate_position(l, source_map[l["id"]], today)["stats"]
            l.update(stats)
            l["outstanding_amount"] = stats["principal_outstanding"]
    return {"loans": loans, "page": page, "has_more": has_more, "next_cursor": {"cursor_date": loans[-1]["created_at"], "cursor_id": loans[-1]["id"]} if has_more else None}


@router.post("")
async def create_loan(req: LoanCreateReq, user: dict = Depends(require_permission("loan_manage"))):
    cid = user["company_id"]
    if req.lender_type == "BANK" and not req.lender_bank_id:
        raise HTTPException(400, "Select a bank")
    if req.lender_type == "PARTY" and not req.lender_party_id:
        raise HTTPException(400, "Select a lender party")

    collection = db.bank_accounts if req.lender_type == "BANK" else db.parties
    lender_id = req.lender_bank_id if req.lender_type == "BANK" else req.lender_party_id
    lender = await collection.find_one({"id": lender_id, "company_id": cid}, {"_id": 0, "name": 1, "bank_name": 1})
    if not lender:
        raise HTTPException(400, "Lender not found in this company")
    lname = lender.get("name") or lender.get("bank_name") or "Lender"
    if req.site_id:
        assert_site_access(user, req.site_id)
        if not await db.sites.find_one({"id": req.site_id, "company_id": cid}, {"_id": 0, "id": 1}):
            raise HTTPException(400, "Site not found in this company")
    if req.bank_account_id and not await db.bank_accounts.find_one({"id": req.bank_account_id, "company_id": cid}, {"_id": 0, "id": 1}):
        raise HTTPException(400, "Bank account not found in this company")
    # Every new loan has an explicit cost/access site, including office loans.
    payment_site = await loan_site(user, {"site_id": req.site_id})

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
        "outstanding_amount": req.principal_amount if req.principal_basis == "opening_balance" else 0,
        "interest_contract_version": 2, "principal_basis": req.principal_basis, "revision": 1,
        "interest_rate": req.interest_rate,
        "interest_frequency": req.interest_frequency,
        "repayment_type": req.repayment_type,
        "day_count_convention": req.day_count_convention,
        "tenure_months": req.tenure_months,
        "site_id": payment_site["id"],
        "bank_account_id": req.bank_account_id,
        "status": "active", "notes": req.notes,
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.loans_v2.insert_one(loan)
    generated = await ensure_schedule(loan["id"], cid)
    await create_audit_log(cid, "loan", loan["id"], "create", user["id"], user.get("name", ""), after_data=serialize_doc(loan))
    return {"message": "Loan created", "loan": serialize_doc(loan), "schedules_generated": generated or 0}


@router.get("/{loan_id}")
async def get_loan(loan_id: str, as_of: Optional[date] = None, user: dict = Depends(require_permission("loan_view"))):
    loan = await _loan_record(loan_id, user)
    loan["lender_display_name"] = await _lender_display(loan)
    if loan.get("interest_contract_version") == 2:
        position = await loan_position(loan, as_of)
        loan.update({"stats": position["stats"], "as_of": position["as_of"], "interest_pools": position["interest_pools"]})
        return loan
    sched = await db.loan_schedule_v2.find({"loan_id": loan_id, "company_id": user["company_id"]}, {"_id": 0, "interest_due_final": 1, "interest_paid": 1, "status": 1, "due_date": 1}).to_list(2000)
    for row in sched:
        if row["status"] == "UPCOMING" and row["due_date"] <= ist_today().isoformat():
            row["status"] = "DUE"
    scope = {"loan_id": loan_id, "company_id": user["company_id"]}
    disbs = await db.loan_disbursements_v2.aggregate([
        {"$match": counting(scope)}, {"$group": {"_id": None, "amount": {"$sum": "$amount"}}},
        {"$project": {"_id": 0, "amount": 1}}], maxTimeMS=10000).to_list(1)
    pays = await db.loan_payments_v2.aggregate([
        {"$match": counting(scope)}, {"$group": {"_id": None, "principal": {"$sum": "$allocation_principal"},
            "interest": {"$sum": "$allocation_interest"}}},
        {"$project": {"_id": 0, "principal": 1, "interest": 1}}], maxTimeMS=10000).to_list(1)
    total_disb = disbs[0]["amount"] if disbs else loan["principal_amount"]
    total_int_due = sum(max(0, s["interest_due_final"] - s.get("interest_paid", 0)) for s in sched if s["status"] in ("DUE", "PARTIAL"))
    total_int_paid = pays[0]["interest"] if pays else 0
    total_int_allocated = sum(s.get("interest_paid", 0) for s in sched)
    total_repaid = pays[0]["principal"] if pays else 0
    today_str     = ist_today().isoformat()
    next_due      = min((s["due_date"] for s in sched if s["status"] in ("DUE", "UPCOMING") and s["due_date"] >= today_str), default=None)
    loan["stats"] = {
        "principal_disbursed":   round(total_disb, 2),
        "principal_outstanding": round(max(0, total_disb - total_repaid), 2),
        "interest_due_unpaid":   round(total_int_due, 2),
        "interest_paid_total":   round(total_int_paid, 2),
        "interest_allocated_total": round(total_int_allocated, 2),
        "interest_unapplied_total": round(max(0, total_int_paid - total_int_allocated), 2),
        "next_due_date": next_due,
    }
    return loan


@router.put("/{loan_id}")
async def update_loan(loan_id: str, req: LoanUpdateReq, user: dict = Depends(require_permission("loan_manage"))):
    loan = await _loan_record(loan_id, user)
    if any(getattr(req, field) is not None and getattr(req, field) != loan.get(field) for field in ("interest_rate", "status")):
        raise HTTPException(409, "Use dated rate change or closure; master edits cannot rewrite loan history")
    if loan.get("interest_contract_version") == 2 and any(getattr(req, field) is not None and getattr(req, field) != loan.get(field) for field in ("interest_frequency", "tenure_months")):
        raise HTTPException(409, "Contract periods are immutable; preserve the original schedule identity")
    structural_change = any(getattr(req, field) is not None and getattr(req, field) != loan.get(field)
                            for field in ("interest_frequency", "tenure_months"))
    if structural_change and await db.loan_payments_v2.find_one({"loan_id": loan_id, "company_id": user["company_id"]}, {"_id": 0, "id": 1}):
        raise HTTPException(400, "Cannot change schedule periods after payments; existing paid periods must remain auditable")
    upd = {k: v for k, v in req.dict().items() if v is not None}
    upd["updated_at"] = datetime.now(timezone.utc).isoformat()
    await db.loans_v2.update_one({"id": loan_id}, {"$set": upd})
    if structural_change:
        await db.loan_schedule_v2.delete_many({"loan_id": loan_id, "company_id": user["company_id"]})
        await ensure_schedule(loan_id, user["company_id"])
    if req.interest_rate is not None:
        await recompute_interest(loan_id, user["company_id"])
    return {"message": "Loan updated"}


@router.get("/{loan_id}/schedule")
async def get_schedule(
    loan_id: str,
    status: Optional[str] = None,
    period: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    as_of: Optional[date] = None,
    user: dict = Depends(require_permission("loan_view"))
):
    loan = await _loan_record(loan_id, user)
    if loan.get("interest_contract_version") == 2:
        position = await loan_position(loan, as_of)
        entries = position["schedule"]
        if period in ("1Y", "2Y", "3Y"):
            date_from = ((as_of or ist_today()) - timedelta(days=int(period[0]) * 365)).isoformat()
        entries = [row for row in entries if (not status or row["status"] == status) and
                   (not date_from or row["period_start_date"] >= date_from) and (not date_to or row["period_end_date"] <= date_to)]
        return {"schedule": entries, "as_of": position["as_of"], "summary": position["stats"]}
    q: dict = {"loan_id": loan_id, "company_id": user["company_id"]}
    today = ist_today()
    if period == "1Y":   q["period_start_date"] = {"$gte": (today - timedelta(days=365)).isoformat()}
    elif period == "2Y": q["period_start_date"] = {"$gte": (today - timedelta(days=730)).isoformat()}
    elif period == "3Y": q["period_start_date"] = {"$gte": (today - timedelta(days=1095)).isoformat()}
    else:
        if date_from: q.setdefault("period_start_date", {})["$gte"] = date_from
        if date_to:   q.setdefault("period_end_date",   {})["$lte"] = date_to
    entries = await db.loan_schedule_v2.find(q, {"_id": 0}).sort("period_start_date", 1).to_list(None)
    for row in entries:
        if row["status"] == "UPCOMING" and row["due_date"] <= today.isoformat():
            row["status"] = "DUE"
    if status:
        entries = [row for row in entries if row["status"] == status]
    total_due  = sum(max(0, e["interest_due_final"] - e.get("interest_paid", 0)) for e in entries if e["status"] in ("DUE", "PARTIAL"))
    total_paid = sum(e.get("interest_paid", 0) for e in entries)
    return {"schedule": entries, "summary": {"total_due": round(total_due, 2), "total_paid": round(total_paid, 2), "count": len(entries)}}


@router.post("/{loan_id}/schedule/refresh")
async def refresh_schedule(loan_id: str, user: dict = Depends(require_permission("loan_manage"))):
    await _loan_record(loan_id, user)
    generated = await ensure_schedule(loan_id, user["company_id"])
    return {"schedules_generated": generated, "message": "Schedule extended"}


@router.patch("/{loan_id}/schedule/{schedule_id}")
async def override_interest(loan_id: str, schedule_id: str, req: OverrideReq,
                            user: dict = Depends(require_permission("loan_manage"))):
    loan = await _loan_record(loan_id, user)
    entry = await db.loan_schedule_v2.find_one({"id": schedule_id, "loan_id": loan_id, "company_id": user["company_id"]}, {"_id": 0})
    if not entry: raise HTTPException(404, "Schedule entry not found")
    if loan.get("interest_contract_version") == 2:
        from loan_commands import writable, event, touch
        if not req.effective_date or req.effective_date < entry["period_end_date"]:
            raise HTTPException(400, "Override needs an effective date on or after the period end")
        sources = await writable(loan, req.effective_date)
        if any(row["date"] > req.effective_date for row in sources["payments"]):
            raise HTTPException(409, "Override cannot precede later committed payments")
        if any(row["schedule_id"] == schedule_id and row["effective_date"] == req.effective_date for row in sources["overrides"]):
            raise HTTPException(409, "This period already has an override on this date")
        row = event(loan, user, req.effective_date, schedule_id=schedule_id, effective_date=req.effective_date, amount=req.interest_due_override, reason=req.reason)
        await db.loan_interest_overrides.insert_one(dict(row))
        await touch(loan, user, "interest_override", row)
        return {"message": "Dated interest override recorded", "override": row}
    old_val = entry["interest_due_final"]
    await db.loan_schedule_v2.update_one({"id": schedule_id, "company_id": user["company_id"]},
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
    loan = await _loan_record(loan_id, user)
    if loan.get("interest_contract_version") == 2:
        from loan_commands import draw_loan
        return await draw_loan(loan, req, user)
    if req.is_cash:
        raise HTTPException(409, "Purane loan me cash drawdown nahi hota; naya loan banaiye")
    await _event_allowed(loan, req.date, req.bank_account_id)
    await ensure_schedule(loan_id, user["company_id"])
    d = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "loan_id": loan_id,
         "date": req.date, "amount": req.amount, "bank_account_id": req.bank_account_id,
         "reference": req.reference, "remarks": req.remarks, "created_by": user["id"],
         "created_at": datetime.now(timezone.utc).isoformat()}
    await db.loan_disbursements_v2.insert_one(d)
    await recompute_interest(loan_id, user["company_id"])
    return {"message": "Disbursement added", "disbursement": serialize_doc(d)}


@router.get("/{loan_id}/disbursements")
async def get_disbursements(loan_id: str, user: dict = Depends(require_permission("loan_view"))):
    await _loan_record(loan_id, user)
    entries = await db.loan_disbursements_v2.find({"loan_id": loan_id, "company_id": user["company_id"]}, {"_id": 0}).sort("date", 1).to_list(None)
    return {"disbursements": entries, "total": round(sum(e["amount"] for e in entries), 2)}


@router.post("/{loan_id}/payments")
async def add_payment(loan_id: str, req: PayReq, user: dict = Depends(require_permission("loan_manage"))):
    cid = user["company_id"]
    loan = await _loan_record(loan_id, user)
    if loan.get("interest_contract_version") == 2:
        from loan_commands import pay_loan
        return await pay_loan(loan, req, user)
    await _event_allowed(loan, req.date, req.bank_account_id)
    from factory_cash import cash_precheck, prepare_cash, commit_cash
    await cash_precheck(user, not req.bank_account_id, req.amount_total, req.date, req.pay_from_wallet_id)
    payment_site = await loan_site(user, loan)
    await ensure_schedule(loan_id, cid)
    alloc_int  = req.allocation_interest  if req.allocation_interest  is not None else req.amount_total
    alloc_prin = req.allocation_principal if req.allocation_principal is not None else 0.0
    disbs = await db.loan_disbursements_v2.find(counting({"loan_id": loan_id, "company_id": cid}), {"_id": 0, "date": 1, "amount": 1}).to_list(None)
    prior_pays = await db.loan_payments_v2.find(counting({"loan_id": loan_id, "company_id": cid}), {"_id": 0, "date": 1, "allocation_principal": 1}).to_list(None)
    available = outstanding_at(date.fromisoformat(req.date), disbs, prior_pays, loan["principal_amount"])
    if rounded(alloc_prin) > available:
        raise HTTPException(400, "Principal repayment exceeds outstanding principal on this date")
    if req.linked_schedule_id and not await db.loan_schedule_v2.find_one({"id": req.linked_schedule_id, "loan_id": loan_id, "company_id": cid}, {"_id": 0, "id": 1}):
        raise HTTPException(400, "Linked schedule not found for this loan")
    now_ts = datetime.now(timezone.utc).isoformat()
    pay = {"id": str(uuid.uuid4()), "company_id": cid, "loan_id": loan_id,
           "date": req.date, "amount_total": req.amount_total,
           "allocation_interest": alloc_int, "allocation_principal": alloc_prin,
           "linked_schedule_id": req.linked_schedule_id, "bank_account_id": req.bank_account_id,
           "is_cash": not bool(req.bank_account_id),
           "remarks": req.remarks, "created_by": user["id"],
           "created_at": now_ts}
    await db.loan_payments_v2.insert_one(pay)
    await recompute_interest(loan_id, cid)
    if alloc_int > 0:
        remaining = alloc_int
        due_list = await db.loan_schedule_v2.find(
            {"loan_id": loan_id, "company_id": cid, "status": {"$in": ["DUE", "PARTIAL"]}},
            {"_id": 0, "id": 1, "interest_due_final": 1, "interest_paid": 1}
        ).sort("period_start_date", 1).to_list(500)
        for e in due_list:
            if remaining <= 0: break
            unpaid  = max(0, e["interest_due_final"] - e.get("interest_paid", 0))
            applied = min(remaining, unpaid)
            new_paid   = round(e.get("interest_paid", 0) + applied, 2)
            new_status = "PAID" if new_paid >= e["interest_due_final"] else "PARTIAL"
            await db.loan_schedule_v2.update_one({"id": e["id"]},
                {"$set": {"interest_paid": new_paid, "status": new_status}})
            remaining = round(remaining - applied, 2)

    # ── DUAL WRITE: Also create record in main payments collection ────────────
    # This ensures loan payments show in Payment ledger, profit engine, reports
    lender_party_id = loan.get("lender_party_id") or loan.get("lender_bank_id")
    site_id = payment_site["id"]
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
            "party_type": "bank" if loan.get("lender_type") == "BANK" else "lender",
            "bank_account_id": req.bank_account_id,
            "is_cash": not bool(req.bank_account_id), "is_audit": bool(req.bank_account_id),
            "amount": req.amount_total,
            "reference_no": loan.get("loan_no", ""),
            "remarks": req.remarks or f"Loan Repayment - {loan.get('loan_name', '')}",
            "source_module": "loan",
            "source_loan_id": loan_id,
            "source_loan_payment_id": pay["id"],
            "allocation_principal": alloc_prin, "allocation_interest": alloc_int,
            "checked_status": "unchecked",
            "created_by": user["id"],
            "created_at": now_ts, "updated_at": now_ts,
        }
        cash_leg = await prepare_cash(user, main_payment, wallet_id=req.pay_from_wallet_id)
        await db.payments.insert_one(main_payment)
        await commit_cash(user, cash_leg)
        await db.loan_payments_v2.update_one({"id": pay["id"], "company_id": cid},
            {"$set": {"source_payment_id": main_payment["id"]}})
        await create_audit_log(cid, "payment", main_payment["id"], "create", user["id"], user["name"], after_data=main_payment)
        await on_source_change(cid, "payments", None, main_payment)

    balance = outstanding_at(date.max, disbs, [*prior_pays, pay], loan["principal_amount"])
    await db.loans_v2.update_one({"id": loan_id, "company_id": cid}, {"$set": {"outstanding_amount": float(rounded(balance))}})
    await create_audit_log(cid, "loan_payment", pay["id"], "create", user["id"], user["name"], after_data=pay)
    return {"message": "Payment recorded", "payment": serialize_doc(pay)}


@router.get("/{loan_id}/payments")
async def get_payments(loan_id: str, user: dict = Depends(require_permission("loan_view"))):
    await _loan_record(loan_id, user)
    entries = await db.loan_payments_v2.find({"loan_id": loan_id, "company_id": user["company_id"]}, {"_id": 0}).sort("date", -1).to_list(None)
    return {"payments": entries, "total": round(sum(e["amount_total"] for e in entries), 2)}


@router.get("/{loan_id}/audit")
async def get_audit(loan_id: str, user: dict = Depends(require_permission("loan_view"))):
    await _loan_record(loan_id, user)
    entries = await db.loan_interest_audit.find({"loan_id": loan_id, "company_id": user["company_id"]}, {"_id": 0}).sort("changed_at", -1).to_list(None)
    return {"audit": entries}
