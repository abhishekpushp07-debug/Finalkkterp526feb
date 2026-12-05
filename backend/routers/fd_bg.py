"""
FD (Fixed Deposit) Module — Asset tracking, NOT expense.
BG (Bank Guarantee) Module — Commission/charges ARE site expenses.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime, timezone, timedelta
from collections import defaultdict
import uuid

from deps import db, get_current_user, serialize_doc, get_next_number, create_audit_log
from material_movements import valid_site
from payment_sources import payment_bank
from transaction_queries import assert_site_access, site_scope
from ledger_periods import validate_period
from supplier_settlement import money
from fd_lifecycle import close_deposit
from financial_access import fd_bg_access
from fd_bg_haal import haal, fd_money, watch, card_block, SOON_DAYS
from control_sources import today_ist
from site_status import counted_sites
from rejected_rule import counting
import fd_bg_changes as changes

router = APIRouter(prefix="/api/fd-bg", tags=["FD & BG"], dependencies=[Depends(fd_bg_access)])


# ═══════════════════════════════════════
# MODELS
# ═══════════════════════════════════════

class FDCreate(BaseModel):
    site_id: str
    bank_account_id: str
    fd_number: str
    principal_amount: float = Field(gt=0, allow_inf_nan=False)
    start_date: str
    maturity_date: str
    interest_rate: Optional[float] = Field(default=None, ge=0, le=100, allow_inf_nan=False)
    maturity_amount: Optional[float] = Field(default=None, gt=0, allow_inf_nan=False)
    notes: Optional[str] = None
    funding_basis: Literal["funded", "record_only"] = "funded"

class FDClose(BaseModel):
    amount_received: float = Field(ge=0, allow_inf_nan=False)
    interest_earned: float = Field(default=0, ge=0, allow_inf_nan=False)
    close_date: str
    interest_to_site: bool = True  # True=same site income, False=office income
    principal_loss: float = Field(default=0, ge=0, allow_inf_nan=False)
    reason: Optional[str] = None

class BGCreate(BaseModel):
    site_id: str
    bg_number: str
    bank_account_id: str
    beneficiary_name: Optional[str] = None
    bg_amount: float = Field(gt=0, allow_inf_nan=False)
    issue_date: str
    expiry_date: str
    linked_fd_id: Optional[str] = None
    notes: Optional[str] = None
    lien_amount: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    purpose_id: Optional[str] = None
    purpose_note: Optional[str] = Field(default=None, max_length=300)

class FDEdit(FDCreate):
    funding_basis: Literal["funded", "record_only", "opening_balance"] = "funded"

class DeleteRequest(BaseModel):
    reason: str = Field(min_length=3, max_length=500)

class BGChargeCreate(BaseModel):
    charge_date: str
    charge_type: str  # COMMISSION | STAMP | SWIFT | PROCESSING | GST | OTHER
    amount: float = Field(gt=0, allow_inf_nan=False)
    gst_amount: Optional[float] = Field(default=0, ge=0, allow_inf_nan=False)
    payment_reference: Optional[str] = None
    remarks: Optional[str] = None


# ═══════════════════════════════════════
# FD CRUD
# ═══════════════════════════════════════

@router.post("/fd")
async def create_fd(req: FDCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    validate_period(req.start_date, req.maturity_date)
    if money(req.principal_amount) != req.principal_amount:
        raise HTTPException(400, "FD principal must use at most two decimal places")
    await valid_site(user, req.site_id)
    await payment_bank(user, False, req.bank_account_id)
    if await db.fd_master.find_one({"company_id": cid, "bank_account_id": req.bank_account_id,
        "fd_number": req.fd_number}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This FD number already exists at this bank")
    if req.principal_amount <= 0:
        raise HTTPException(status_code=400, detail="Principal must be positive")
    site = await db.sites.find_one({"id": req.site_id, "company_id": cid}, {"_id": 0, "name": 1})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    bank = await db.bank_accounts.find_one({"id": req.bank_account_id, "company_id": cid}, {"_id": 0, "bank_name": 1, "account_name": 1})
    now = datetime.now(timezone.utc).isoformat()
    fd = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "site_id": req.site_id, "site_name": site["name"],
        "bank_account_id": req.bank_account_id,
        "bank_name": bank.get("bank_name", "") if bank else "",
        "fd_number": req.fd_number,
        "principal_amount": req.principal_amount,
        "funding_basis": req.funding_basis, "principal_remaining": req.principal_amount,
        "start_date": req.start_date, "maturity_date": req.maturity_date,
        "interest_rate": req.interest_rate,
        "maturity_amount": req.maturity_amount or req.principal_amount,
        "amount_received": 0, "interest_earned": 0,
        "status": "ACTIVE", "notes": req.notes,
        "linked_bg_ids": [],
        "checked_status": "unchecked",
        "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now,
    }
    await db.fd_master.insert_one(fd)
    await create_audit_log(cid, "fd", fd["id"], "create", user["id"], user["name"],
                           after_data={"fd_number": req.fd_number, "principal": req.principal_amount, "site": site["name"]})
    return {"message": "FD created", "fd": serialize_doc(fd)}


@router.put("/fd/{fd_id}")
async def update_fd(fd_id: str, req: FDEdit, user: dict = Depends(get_current_user)):
    return await changes.edit_fd(fd_id, req, user)


@router.post("/fd/{fd_id}/delete")
async def delete_fd(fd_id: str, req: DeleteRequest, user: dict = Depends(get_current_user)):
    return await changes.delete_fd(fd_id, req, user)


@router.get("/free-fds")
async def free_fds(site_id: str, bg_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """FDs a BG of this site may stand on: running, any bank, used by no other BG."""
    rows = await changes.free_fds(user, site_id, bg_id)
    return {"fds": rows, "message": None if rows else changes.NO_FREE_FD}


@router.get("/purposes")
async def bg_purposes(user: dict = Depends(get_current_user)):
    return {"purposes": await changes.list_purposes(user["company_id"])}


@router.get("/fd")
async def list_fds(site_id: Optional[str] = None, status: Optional[str] = None,
                   bank_account_id: Optional[str] = None,
                   date_from: Optional[str] = None, date_to: Optional[str] = None,
                   user: dict = Depends(get_current_user)):
    validate_period(date_from, date_to)
    q = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if status and status != "all": q["status"] = status
    if bank_account_id: q["bank_account_id"] = bank_account_id
    if date_from: q["start_date"] = {"$gte": date_from}
    if date_to: q.setdefault("start_date", {})["$lte"] = date_to
    fds = await db.fd_master.find(q, {"_id": 0}).sort("start_date", -1).to_list(500)
    return {"fds": await _with_fd_haal(user, fds), "total": len(fds)}


async def _with_fd_haal(user, fds):
    """Adds to each FD the running BG numbers behind it and its "Abhi ka haal" (with held / free money)."""
    backing, liens, hidden = {}, {}, set()
    allowed = site_scope(user).get("site_id", {}).get("$in")
    for b in await db.bg_master.find(counting({"company_id": user["company_id"], "status": "ACTIVE", "linked_fd_id": {"$in": [f["id"] for f in fds]}}),
                                     {"_id": 0, "linked_fd_id": 1, "bg_number": 1, "lien_amount": 1, "site_id": 1}).to_list(2000):
        backing.setdefault(b["linked_fd_id"], []).append(b["bg_number"])
        liens.setdefault(b["linked_fd_id"], []).append(b.get("lien_amount"))
        if allowed is not None and b.get("site_id") not in allowed:
            hidden.add(b["linked_fd_id"])   # same rule as the FD detail: a link on a site he cannot see is not disclosed
    for f in fds:
        f["active_bg_numbers"] = backing.get(f["id"], [])
        f["haal"] = {**haal(f, "maturity_date"), **fd_money(f, liens.get(f["id"], []), f["id"] in hidden)}
    return fds


@router.get("/fd/{fd_id}")
async def get_fd(fd_id: str, user: dict = Depends(get_current_user)):
    fd = await db.fd_master.find_one({"id": fd_id, "company_id": user["company_id"]}, {"_id": 0})
    if not fd:
        raise HTTPException(status_code=404, detail="FD not found")
    assert_site_access(user, fd["site_id"])
    scope = site_scope(user)
    linked_query = {"linked_fd_id": fd_id, "company_id": user["company_id"]}
    linked_bgs = await db.bg_master.find({**linked_query, **scope}, {"_id": 0}).limit(51).to_list(51)
    cash = await db.fd_cash_movements.find({"company_id": user["company_id"], "fd_id": fd_id}, {"_id": 0}).sort([("movement_date", -1), ("created_at", -1), ("id", -1)]).limit(51).to_list(51)
    from deposit_positions import deposit_position
    position = await deposit_position(fd)
    if scope.get("site_id"):
        hidden_link = await db.bg_master.find_one(counting({**linked_query, "site_id": {"$nin": scope["site_id"]["$in"]}, "status": "ACTIVE"}), {"_id": 0, "id": 1})
        if hidden_link:
            position.update(held_lien=None, available_withdrawal=None, collateral_coverage="Restricted source; availability not disclosed")
    return {"fd": fd, "linked_bgs": linked_bgs[:50], "has_more_linked_bgs": len(linked_bgs) > 50,
        "cash_movements": cash[:50], "has_more_cash_movements": len(cash) > 50, "position": position}


@router.post("/fd/{fd_id}/close")
async def close_fd(fd_id: str, req: FDClose, user: dict = Depends(get_current_user)):
    return await close_deposit(fd_id, req, user)


# ═══════════════════════════════════════
# ONGOING / TO BE BROKEN (a plan mark only: no money moves)
# ═══════════════════════════════════════

class IntentRequest(BaseModel):
    intent: Literal["ongoing", "to_be_broken"]
    break_date: Optional[str] = None
    note: Optional[str] = Field(None, max_length=500)


def _record_only(fd):
    return fd.get("funding_basis") == "record_only"


def _fd_amount(fd):
    """Funded money still in the FD, as the FD screen's "Total Principal": a record-only FD is counted, its money is not added."""
    if _record_only(fd):
        return 0.0
    return money(fd.get("principal_remaining") if fd.get("principal_remaining") is not None else fd.get("principal_amount") or 0)


@router.get("/intent-summary")
async def intent_summary(site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """The four buttons: running FDs and BGs split into Ongoing / To be broken, with count and amount."""
    q = counting({"company_id": user["company_id"], "status": "ACTIVE", **site_scope(user, site_id)})
    fds = await db.fd_master.find(q, {"_id": 0, "principal_amount": 1, "principal_remaining": 1, "funding_basis": 1, "break_intent": 1, "status": 1, "maturity_date": 1}).to_list(5000)
    bgs = await db.bg_master.find(q, {"_id": 0, "bg_amount": 1, "break_intent": 1, "status": 1, "expiry_date": 1}).to_list(5000)

    def bucket(rows, amount, marked):
        picked = [r for r in rows if (r.get("break_intent") == "to_be_broken") == marked]
        return {"count": len(picked), "amount": money(sum(amount(r) for r in picked))}

    def fd_bucket(marked):
        only = [f for f in fds if _record_only(f) and (f.get("break_intent") == "to_be_broken") == marked]
        return {**bucket(fds, _fd_amount, marked), "record_only": len(only)}
    bg_amount = lambda b: money(b.get("bg_amount") or 0)  # noqa: E731
    return {"ongoing_fd": fd_bucket(False), "fd_to_be_broken": fd_bucket(True),
            "ongoing_bg": bucket(bgs, bg_amount, False), "bg_to_be_broken": bucket(bgs, bg_amount, True),
            "running_fd": {"count": len(fds), "amount": money(sum(_fd_amount(f) for f in fds)), "record_only": len([f for f in fds if _record_only(f)])},
            "running_bg": {"count": len(bgs), "amount": money(sum(bg_amount(b) for b in bgs))},
            "watch": watch(fds, bgs)}


FD_CARD = {"_id": 0, "id": 1, "site_id": 1, "site_name": 1, "bank_name": 1, "fd_number": 1, "principal_amount": 1, "principal_remaining": 1,
           "funding_basis": 1, "start_date": 1, "maturity_date": 1, "status": 1, "break_intent": 1, "break_date": 1}
BG_CARD = {"_id": 0, "id": 1, "site_id": 1, "site_name": 1, "bank_name": 1, "bg_number": 1, "beneficiary_name": 1, "bg_amount": 1, "total_charges": 1,
           "issue_date": 1, "expiry_date": 1, "linked_fd_id": 1, "status": 1, "break_intent": 1, "break_date": 1}


@router.get("/card-blocks")
async def card_blocks(site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Current Status: the "FD / BG (sirf jaankari)" block of the company card and of each site card, with the running
    records behind it, as they stand today. Information only: it reads FD / BG and is added to no total."""
    cid = user["company_id"]
    shown = {s["id"] for s in await db.sites.find(counted_sites({"company_id": cid}), {"_id": 0, "id": 1}).to_list(5000)}
    q = counting({"company_id": cid, "status": "ACTIVE", **site_scope(user, site_id)})
    by_days = lambda r: (r["haal"]["days"] is None, r["haal"]["days"] or 0)  # noqa: E731
    fds = sorted((f for f in await _with_fd_haal(user, await db.fd_master.find(q, FD_CARD).to_list(5000)) if f["site_id"] in shown), key=by_days)
    bgs = sorted((b for b in await _with_bg_haal(user, await db.bg_master.find(q, BG_CARD).to_list(5000)) if b["site_id"] in shown), key=by_days)
    sites = {sid: card_block([f for f in fds if f["site_id"] == sid], [b for b in bgs if b["site_id"] == sid])
             for sid in dict.fromkeys(r["site_id"] for r in fds + bgs)}
    return {"as_of": today_ist(), "soon_days": SOON_DAYS, "company": card_block(fds, bgs), "sites": sites, "fds": fds, "bgs": bgs}


async def _set_intent(collection, module, record_id, req, user):
    doc = await collection.find_one({"id": record_id, "company_id": user["company_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Record not found")
    assert_site_access(user, doc["site_id"])
    if doc.get("status") != "ACTIVE":
        raise HTTPException(status_code=400, detail="Only a running (ACTIVE) record can be marked")
    if req.break_date:
        try:
            datetime.strptime(req.break_date, "%Y-%m-%d")
        except ValueError:
            raise HTTPException(status_code=400, detail="break_date must be YYYY-MM-DD")
    marked = req.intent == "to_be_broken"
    update = {"break_intent": req.intent, "break_date": req.break_date if marked else None, "break_note": (req.note or "").strip() or None if marked else None,
              "break_marked_by": user["id"], "break_marked_at": datetime.now(timezone.utc).isoformat()}
    await collection.update_one({"id": record_id, "company_id": user["company_id"]}, {"$set": update})
    await create_audit_log(user["company_id"], module, record_id, "break_intent", user["id"], user["name"],
                           before_data={k: doc.get(k) for k in ("break_intent", "break_date", "break_note")}, after_data=update)
    return {"message": "Marked to be broken" if marked else "Marked ongoing", **update}


@router.post("/fd/{fd_id}/intent")
async def set_fd_intent(fd_id: str, req: IntentRequest, user: dict = Depends(get_current_user)):
    return await _set_intent(db.fd_master, "fd", fd_id, req, user)


@router.post("/bg/{bg_id}/intent")
async def set_bg_intent(bg_id: str, req: IntentRequest, user: dict = Depends(get_current_user)):
    return await _set_intent(db.bg_master, "bg", bg_id, req, user)


# ═══════════════════════════════════════
# BG CRUD
# ═══════════════════════════════════════

@router.post("/bg")
async def create_bg(req: BGCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    validate_period(req.issue_date, req.expiry_date)
    await valid_site(user, req.site_id)
    await payment_bank(user, False, req.bank_account_id)
    if money(req.bg_amount) != req.bg_amount:
        raise HTTPException(400, "Guarantee amount must use at most two decimal places")
    if await db.bg_master.find_one({"company_id": cid, "bank_account_id": req.bank_account_id,
        "bg_number": req.bg_number}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This guarantee number already exists at this bank")
    if req.bg_amount <= 0:
        raise HTTPException(status_code=400, detail="BG amount must be positive")
    site = await db.sites.find_one({"id": req.site_id, "company_id": cid}, {"_id": 0, "name": 1})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    bank = await db.bank_accounts.find_one({"id": req.bank_account_id, "company_id": cid}, {"_id": 0, "bank_name": 1})

    # Owner rule 2026-12-01: a new BG stands on a free FD of the same site (any bank, record-only allowed) and has a Purpose.
    if not req.linked_fd_id:
        raise HTTPException(400, "Linked FD is required" if await changes.free_fds(user, req.site_id) else changes.NO_FREE_FD)
    _, lien = await changes.checked_fd(user, req.linked_fd_id, req.site_id, req.issue_date, req.lien_amount)
    purpose = await changes.purpose_fields(cid, req.purpose_id, req.purpose_note, required=True)

    now = datetime.now(timezone.utc).isoformat()
    bg = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "site_id": req.site_id, "site_name": site["name"],
        "bg_number": req.bg_number,
        "bank_account_id": req.bank_account_id,
        "bank_name": bank.get("bank_name", "") if bank else "",
        "beneficiary_name": req.beneficiary_name,
        "bg_amount": req.bg_amount,
        "issue_date": req.issue_date, "expiry_date": req.expiry_date,
        "linked_fd_id": req.linked_fd_id,
        "lien_amount": lien,
        **purpose,
        "total_charges": 0, "status": "ACTIVE",
        "notes": req.notes, "checked_status": "unchecked",
        "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now,
    }
    await db.bg_master.insert_one(bg)

    # Update FD linked_bg_ids
    if req.linked_fd_id:
        await db.fd_master.update_one({"id": req.linked_fd_id, "company_id": cid}, {
            "$addToSet": {"linked_bg_ids": bg["id"]},
        })

    await create_audit_log(cid, "bg", bg["id"], "create", user["id"], user["name"],
                           after_data={"bg_number": req.bg_number, "amount": req.bg_amount, "site": site["name"]})
    return {"message": "BG created", "bg": serialize_doc(bg)}


@router.get("/bg")
async def list_bgs(site_id: Optional[str] = None, status: Optional[str] = None,
                   bank_account_id: Optional[str] = None, linked_fd_id: Optional[str] = None,
                   date_from: Optional[str] = None, date_to: Optional[str] = None, purpose_id: Optional[str] = None,
                   user: dict = Depends(get_current_user)):
    validate_period(date_from, date_to)
    q = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if status and status != "all": q["status"] = status
    if bank_account_id: q["bank_account_id"] = bank_account_id
    if linked_fd_id: q["linked_fd_id"] = linked_fd_id
    if purpose_id: q["purpose_id"] = None if purpose_id == "none" else purpose_id
    if date_from: q["issue_date"] = {"$gte": date_from}
    if date_to: q.setdefault("issue_date", {})["$lte"] = date_to
    bgs = await db.bg_master.find(q, {"_id": 0}).sort("issue_date", -1).to_list(500)
    return {"bgs": await _with_bg_haal(user, bgs), "total": len(bgs)}


async def _with_bg_haal(user, bgs):
    """Adds to each BG the number of its linked FD, the "FD to be broken" warning and its "Abhi ka haal"."""
    fd_ids = list({b["linked_fd_id"] for b in bgs if b.get("linked_fd_id")})
    fds = {f["id"]: f for f in await db.fd_master.find({"company_id": user["company_id"], "id": {"$in": fd_ids}},
                                                       {"_id": 0, "id": 1, "fd_number": 1, "status": 1, "break_intent": 1, "break_date": 1}).to_list(len(fd_ids) or 1)}
    for b in bgs:
        fd = fds.get(b.get("linked_fd_id"))
        b["linked_fd_number"] = fd.get("fd_number") if fd else None
        b["linked_fd_to_be_broken"] = bool(fd and fd.get("status") == "ACTIVE" and fd.get("break_intent") == "to_be_broken" and b.get("status") == "ACTIVE")
        b["haal"] = haal(b, "expiry_date")
    return bgs


@router.get("/bg/{bg_id}")
async def get_bg(bg_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    bg = await db.bg_master.find_one({"id": bg_id, "company_id": cid}, {"_id": 0})
    if not bg:
        raise HTTPException(status_code=404, detail="BG not found")
    assert_site_access(user, bg["site_id"])
    charges = await db.bg_charges.find({"bg_id": bg_id, "company_id": cid}, {"_id": 0}).sort("charge_date", -1).to_list(200)
    linked_fd = None
    if bg.get("linked_fd_id"):
        linked_fd = await db.fd_master.find_one({"id": bg["linked_fd_id"], "company_id": cid, **site_scope(user)}, {"_id": 0, "fd_number": 1, "principal_amount": 1, "status": 1})
    return {"bg": bg, "charges": charges, "linked_fd": linked_fd}


@router.put("/bg/{bg_id}")
async def update_bg(bg_id: str, req: BGCreate, user: dict = Depends(get_current_user)):
    return await changes.edit_bg(bg_id, req, user)


@router.post("/bg/{bg_id}/delete")
async def delete_bg(bg_id: str, req: DeleteRequest, user: dict = Depends(get_current_user)):
    return await changes.delete_bg(bg_id, req, user)


@router.post("/bg/{bg_id}/close")
async def close_bg(bg_id: str, user: dict = Depends(get_current_user)):
    bg = await db.bg_master.find_one({"id": bg_id, "company_id": user["company_id"]}, {"_id": 0})
    if not bg:
        raise HTTPException(status_code=404, detail="BG not found")
    assert_site_access(user, bg["site_id"])
    from fdbg_rejects import refuse_rejected
    refuse_rejected(bg, "bg")
    if bg["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail=f"Cannot close BG in {bg['status']} status")
    update = {"status": "CLOSED", "closed_at": datetime.now(timezone.utc).isoformat(), "closed_by": user["id"], "checked_status": "unchecked"}
    await db.bg_master.update_one({"id": bg_id, "company_id": user["company_id"]}, {"$set": update})
    await create_audit_log(user["company_id"], "bg", bg_id, "close", user["id"], user["name"], before_data=bg, after_data=update)
    return {"message": "BG closed"}


# ═══════════════════════════════════════
# BG CHARGES (EXPENSES)
# ═══════════════════════════════════════

@router.post("/bg/{bg_id}/charges")
async def add_bg_charge(bg_id: str, req: BGChargeCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if money(req.amount) != req.amount or money(req.gst_amount or 0) != (req.gst_amount or 0):
        raise HTTPException(400, "Charge amounts must use at most two decimal places")
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    bg = await db.bg_master.find_one({"id": bg_id, "company_id": cid}, {"_id": 0})
    if not bg:
        raise HTTPException(status_code=404, detail="BG not found")
    assert_site_access(user, bg["site_id"])
    validate_period(bg["issue_date"], req.charge_date)
    if bg["status"] != "ACTIVE":
        raise HTTPException(409, "A closed guarantee cannot receive new charges")
    from fdbg_rejects import refuse_rejected
    refuse_rejected(bg, "bg")

    now = datetime.now(timezone.utc).isoformat()
    total_charge = req.amount + (req.gst_amount or 0)

    charge = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "bg_id": bg_id, "bg_number": bg["bg_number"],
        "site_id": bg["site_id"], "site_name": bg["site_name"],
        "charge_date": req.charge_date,
        "charge_type": req.charge_type,
        "amount": req.amount, "gst_amount": req.gst_amount or 0,
        "total_amount": total_charge,
        "payment_reference": req.payment_reference,
        "remarks": req.remarks,
        "checked_status": "unchecked",
        "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now,
    }
    await db.bg_charges.insert_one(charge)

    # Update BG total charges
    sums = await db.bg_charges.aggregate([{"$match": counting({"bg_id": bg_id, "company_id": cid})},
        {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}, {"$project": {"_id": 0, "total": 1}}], maxTimeMS=10000).to_list(1)
    new_total = money(sums[0]["total"])
    await db.bg_master.update_one({"id": bg_id, "company_id": cid}, {"$set": {"total_charges": new_total, "updated_at": now}})

    # Post as site expense for profit engine
    await db.bg_expenses.insert_one({
        "id": str(uuid.uuid4()), "company_id": cid,
        "source": "bg_charge", "bg_id": bg_id, "bg_charge_id": charge["id"],
        "expense_date": req.charge_date,
        "site_id": bg["site_id"], "site_name": bg["site_name"],
        "amount": total_charge,
        "category": f"BG {req.charge_type}",
        "purpose": f"BG {bg['bg_number']} - {req.charge_type}",
        "checked_status": "unchecked",
        "created_by": user["id"], "created_at": now,
    })

    await create_audit_log(cid, "bg_charge", charge["id"], "create", user["id"], user["name"],
                           after_data={"bg": bg["bg_number"], "type": req.charge_type, "amount": total_charge})
    return {"message": "Charge added", "charge": serialize_doc(charge), "bg_total_charges": new_total}


@router.get("/bg/{bg_id}/charges")
async def list_bg_charges(bg_id: str, user: dict = Depends(get_current_user)):
    await get_bg(bg_id, user)
    charges = await db.bg_charges.find({"bg_id": bg_id, "company_id": user["company_id"]}, {"_id": 0}).sort("charge_date", -1).to_list(200)
    return {"charges": charges}
