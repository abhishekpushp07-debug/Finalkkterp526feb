"""
FD (Fixed Deposit) Module — Asset tracking, NOT expense.
BG (Bank Guarantee) Module — Commission/charges ARE site expenses.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timezone, timedelta
from collections import defaultdict
import uuid

from deps import db, get_current_user, serialize_doc, get_next_number, create_audit_log

router = APIRouter(prefix="/api/fd-bg", tags=["FD & BG"])


# ═══════════════════════════════════════
# MODELS
# ═══════════════════════════════════════

class FDCreate(BaseModel):
    site_id: str
    bank_account_id: str
    fd_number: str
    principal_amount: float
    start_date: str
    maturity_date: str
    interest_rate: Optional[float] = None
    maturity_amount: Optional[float] = None
    notes: Optional[str] = None

class FDClose(BaseModel):
    amount_received: float
    interest_earned: float = 0
    close_date: str
    interest_to_site: bool = True  # True=same site income, False=office income

class BGCreate(BaseModel):
    site_id: str
    bg_number: str
    bank_account_id: str
    beneficiary_name: Optional[str] = None
    bg_amount: float
    issue_date: str
    expiry_date: str
    linked_fd_id: Optional[str] = None
    notes: Optional[str] = None

class BGChargeCreate(BaseModel):
    charge_date: str
    charge_type: str  # COMMISSION | STAMP | SWIFT | PROCESSING | GST | OTHER
    amount: float
    gst_amount: Optional[float] = 0
    payment_reference: Optional[str] = None
    remarks: Optional[str] = None


# ═══════════════════════════════════════
# FD CRUD
# ═══════════════════════════════════════

@router.post("/fd")
async def create_fd(req: FDCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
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


@router.get("/fd")
async def list_fds(site_id: Optional[str] = None, status: Optional[str] = None,
                   bank_account_id: Optional[str] = None,
                   date_from: Optional[str] = None, date_to: Optional[str] = None,
                   user: dict = Depends(get_current_user)):
    q = {"company_id": user["company_id"]}
    if site_id: q["site_id"] = site_id
    if status and status != "all": q["status"] = status
    if bank_account_id: q["bank_account_id"] = bank_account_id
    if date_from: q["start_date"] = {"$gte": date_from}
    if date_to: q.setdefault("start_date", {})["$lte"] = date_to
    fds = await db.fd_master.find(q, {"_id": 0}).sort("start_date", -1).to_list(500)
    return {"fds": fds, "total": len(fds)}


@router.get("/fd/{fd_id}")
async def get_fd(fd_id: str, user: dict = Depends(get_current_user)):
    fd = await db.fd_master.find_one({"id": fd_id, "company_id": user["company_id"]}, {"_id": 0})
    if not fd:
        raise HTTPException(status_code=404, detail="FD not found")
    linked_bgs = await db.bg_master.find({"linked_fd_id": fd_id, "company_id": user["company_id"]}, {"_id": 0}).to_list(50)
    return {"fd": fd, "linked_bgs": linked_bgs}


@router.post("/fd/{fd_id}/close")
async def close_fd(fd_id: str, req: FDClose, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    fd = await db.fd_master.find_one({"id": fd_id, "company_id": cid}, {"_id": 0})
    if not fd:
        raise HTTPException(status_code=404, detail="FD not found")
    if fd["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail=f"Cannot close FD in {fd['status']} status")

    now = datetime.now(timezone.utc).isoformat()
    new_status = "MATURED" if req.close_date >= fd.get("maturity_date", "9999") else "BROKEN"

    await db.fd_master.update_one({"id": fd_id}, {"$set": {
        "status": new_status, "amount_received": req.amount_received,
        "interest_earned": req.interest_earned,
        "close_date": req.close_date, "updated_at": now,
    }})

    # Record interest as income if any
    if req.interest_earned > 0:
        income_site = fd["site_id"] if req.interest_to_site else None
        if not income_site:
            office = await db.sites.find_one({"company_id": cid, "is_office": True}, {"_id": 0})
            income_site = office["id"] if office else fd["site_id"]
        site_doc = await db.sites.find_one({"id": income_site}, {"_id": 0, "name": 1})
        await db.fd_income.insert_one({
            "id": str(uuid.uuid4()), "company_id": cid,
            "fd_id": fd_id, "fd_number": fd["fd_number"],
            "income_date": req.close_date,
            "site_id": income_site, "site_name": site_doc["name"] if site_doc else "",
            "amount": req.interest_earned,
            "source": "fd_interest",
            "created_by": user["id"], "created_at": now,
        })

    await create_audit_log(cid, "fd", fd_id, "close", user["id"], user["name"],
                           after_data={"status": new_status, "received": req.amount_received, "interest": req.interest_earned})
    return {"message": f"FD {new_status.lower()}", "status": new_status}


# ═══════════════════════════════════════
# BG CRUD
# ═══════════════════════════════════════

@router.post("/bg")
async def create_bg(req: BGCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if req.bg_amount <= 0:
        raise HTTPException(status_code=400, detail="BG amount must be positive")
    site = await db.sites.find_one({"id": req.site_id, "company_id": cid}, {"_id": 0, "name": 1})
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    bank = await db.bank_accounts.find_one({"id": req.bank_account_id, "company_id": cid}, {"_id": 0, "bank_name": 1})

    # Validate linked FD
    if req.linked_fd_id:
        fd = await db.fd_master.find_one({"id": req.linked_fd_id, "company_id": cid, "status": "ACTIVE"}, {"_id": 0})
        if not fd:
            raise HTTPException(status_code=400, detail="Linked FD not found or not active")
        await db.fd_master.update_one({"id": req.linked_fd_id}, {"$push": {"linked_bg_ids": "placeholder"}})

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
        "total_charges": 0, "status": "ACTIVE",
        "notes": req.notes, "checked_status": "unchecked",
        "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now,
    }
    await db.bg_master.insert_one(bg)

    # Update FD linked_bg_ids properly
    if req.linked_fd_id:
        await db.fd_master.update_one({"id": req.linked_fd_id}, {
            "$pull": {"linked_bg_ids": "placeholder"},
            "$addToSet": {"linked_bg_ids": bg["id"]},
        })

    await create_audit_log(cid, "bg", bg["id"], "create", user["id"], user["name"],
                           after_data={"bg_number": req.bg_number, "amount": req.bg_amount, "site": site["name"]})
    return {"message": "BG created", "bg": serialize_doc(bg)}


@router.get("/bg")
async def list_bgs(site_id: Optional[str] = None, status: Optional[str] = None,
                   bank_account_id: Optional[str] = None, linked_fd_id: Optional[str] = None,
                   date_from: Optional[str] = None, date_to: Optional[str] = None,
                   user: dict = Depends(get_current_user)):
    q = {"company_id": user["company_id"]}
    if site_id: q["site_id"] = site_id
    if status and status != "all": q["status"] = status
    if bank_account_id: q["bank_account_id"] = bank_account_id
    if linked_fd_id: q["linked_fd_id"] = linked_fd_id
    if date_from: q["issue_date"] = {"$gte": date_from}
    if date_to: q.setdefault("issue_date", {})["$lte"] = date_to
    bgs = await db.bg_master.find(q, {"_id": 0}).sort("issue_date", -1).to_list(500)
    return {"bgs": bgs, "total": len(bgs)}


@router.get("/bg/{bg_id}")
async def get_bg(bg_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    bg = await db.bg_master.find_one({"id": bg_id, "company_id": cid}, {"_id": 0})
    if not bg:
        raise HTTPException(status_code=404, detail="BG not found")
    charges = await db.bg_charges.find({"bg_id": bg_id, "company_id": cid}, {"_id": 0}).sort("charge_date", -1).to_list(200)
    linked_fd = None
    if bg.get("linked_fd_id"):
        linked_fd = await db.fd_master.find_one({"id": bg["linked_fd_id"]}, {"_id": 0, "fd_number": 1, "principal_amount": 1, "status": 1})
    return {"bg": bg, "charges": charges, "linked_fd": linked_fd}


@router.post("/bg/{bg_id}/close")
async def close_bg(bg_id: str, user: dict = Depends(get_current_user)):
    bg = await db.bg_master.find_one({"id": bg_id, "company_id": user["company_id"]}, {"_id": 0})
    if not bg:
        raise HTTPException(status_code=404, detail="BG not found")
    if bg["status"] != "ACTIVE":
        raise HTTPException(status_code=400, detail=f"Cannot close BG in {bg['status']} status")
    await db.bg_master.update_one({"id": bg_id}, {"$set": {"status": "CLOSED", "updated_at": datetime.now(timezone.utc).isoformat()}})
    return {"message": "BG closed"}


# ═══════════════════════════════════════
# BG CHARGES (EXPENSES)
# ═══════════════════════════════════════

@router.post("/bg/{bg_id}/charges")
async def add_bg_charge(bg_id: str, req: BGChargeCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    bg = await db.bg_master.find_one({"id": bg_id, "company_id": cid}, {"_id": 0})
    if not bg:
        raise HTTPException(status_code=404, detail="BG not found")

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
    all_charges = await db.bg_charges.find({"bg_id": bg_id, "company_id": cid}, {"_id": 0, "total_amount": 1}).to_list(500)
    new_total = sum(c.get("total_amount", 0) for c in all_charges)
    await db.bg_master.update_one({"id": bg_id}, {"$set": {"total_charges": new_total, "updated_at": now}})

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
    charges = await db.bg_charges.find({"bg_id": bg_id, "company_id": user["company_id"]}, {"_id": 0}).sort("charge_date", -1).to_list(200)
    return {"charges": charges}
