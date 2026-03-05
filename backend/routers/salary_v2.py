"""
SALARY MODULE V2 — Full payroll: Staff Master + Templates + Payroll Run + Payments + Ledgers + Reports
- Staff with site attachment + allocation %
- Salary structure: Basic, HRA, TA, Bonus, Overtime, Deductions (PF, ESI, TDS, Advance, Penalty)
- Payroll run = generate slips for a month
- Payments: partial allowed, multi-mode
- Ledger: staff-wise + site-wise
- 6 reports with advanced filters
- All entries editable
- Attendance NOT attached to salary
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone
from collections import defaultdict
import uuid

from deps import db, get_current_user, serialize_doc, get_next_number, create_audit_log

router = APIRouter(prefix="/api/salary-v2", tags=["Salary V2"])

def _now():
    return datetime.now(timezone.utc).isoformat()


# ═══════════════════════════════════════════
# PYDANTIC MODELS
# ═══════════════════════════════════════════

class StaffCreate(BaseModel):
    name: str
    phone: Optional[str] = ""
    designation: str = ""
    joining_date: Optional[str] = None
    salary_type: str = "monthly"  # monthly | daily | contract
    base_salary: float = 0
    site_allocations: List[dict] = []  # [{site_id, allocation_pct, effective_from}]
    bank_details: Optional[dict] = None  # {upi, bank_acct, ifsc}
    pf_enabled: bool = False
    esi_enabled: bool = False
    status: str = "active"
    masters_party_id: Optional[str] = None  # Link to db.parties (party_type=staff)

class StaffUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    designation: Optional[str] = None
    salary_type: Optional[str] = None
    base_salary: Optional[float] = None
    site_allocations: Optional[List[dict]] = None
    bank_details: Optional[dict] = None
    pf_enabled: Optional[bool] = None
    esi_enabled: Optional[bool] = None
    status: Optional[str] = None

class TemplateCreate(BaseModel):
    name: str
    designation: str = ""
    earnings: List[dict] = []   # [{name, type: "fixed"|"pct_of_basic", value}]
    deductions: List[dict] = [] # [{name, type: "fixed"|"pct_of_basic", value}]

class TemplateUpdate(BaseModel):
    name: Optional[str] = None
    designation: Optional[str] = None
    earnings: Optional[List[dict]] = None
    deductions: Optional[List[dict]] = None

class PayrollRunRequest(BaseModel):
    month: str  # "2026-02"
    staff_ids: List[str] = []  # empty = all active staff
    override_components: Optional[dict] = None  # {staff_id: {bonus: X, penalty: Y}}

class SlipUpdate(BaseModel):
    earnings: Optional[List[dict]] = None
    deductions: Optional[List[dict]] = None
    remarks: Optional[str] = None

class SalaryPaymentRequest(BaseModel):
    slip_id: str
    amount: float
    payment_date: str
    payment_mode: str = "bank"  # bank | cash | upi | wallet
    bank_account_id: Optional[str] = None
    remarks: Optional[str] = None


# ═══════════════════════════════════════════
# 1) STAFF MASTER
# ═══════════════════════════════════════════

@router.get("/home-kpis")
async def salary_home_kpis(site_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    """4 KPIs for Salary Home: CTC(=payments only), Total Dues(positive only), Advance(negative only), Staff count."""
    cid = user["company_id"]
    # Get staff
    sq = {"company_id": cid, "record_type": "staff_master", "status": "active"}
    staff_list = await db.salary_staff.find(sq, {"_id": 0, "id": 1, "site_allocations": 1}).to_list(1000)
    s_ids = [s.strip() for s in site_id.split(",") if s.strip()] if site_id else []
    if s_ids:
        staff_list = [s for s in staff_list if any(a.get("site_id") in s_ids for a in s.get("site_allocations", []))]
    staff_ids = [s["id"] for s in staff_list]

    # Get slips
    slip_q = {"company_id": cid}
    if staff_ids:
        slip_q["staff_id"] = {"$in": staff_ids}
    slips = await db.salary_slips.find(slip_q, {"_id": 0, "net_salary": 1, "paid_amount": 1, "month": 1}).to_list(50000)
    if date_from:
        slips = [s for s in slips if s.get("month", "") >= date_from[:7]]
    if date_to:
        slips = [s for s in slips if s.get("month", "") <= date_to[:7]]

    # CTC = total salary PAYMENTS made (not dues)
    cost_to_company = round(sum(s.get("paid_amount", 0) for s in slips), 2)

    # Dues = sum of positive balances only (do NOT deduct advance)
    total_dues = 0
    total_advance = 0
    for s in slips:
        bal = s.get("net_salary", 0) - s.get("paid_amount", 0)
        if bal > 0:
            total_dues += bal
        elif bal < 0:
            total_advance += abs(bal)

    return {
        "cost_to_company": cost_to_company,
        "total_dues": round(total_dues, 2),
        "advance_salary": round(total_advance, 2),
        "staff_count": len(staff_ids),
    }


@router.get("/staff")
async def list_staff(status: Optional[str] = "active", site_id: Optional[str] = None, search: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid, "record_type": "staff_master"}
    if status:
        q["status"] = status
    if search:
        q["name"] = {"$regex": search, "$options": "i"}
    staff = await db.salary_staff.find(q, {"_id": 0}).sort("name", 1).to_list(1000)
    if site_id:
        staff = [s for s in staff if any(a.get("site_id") == site_id for a in s.get("site_allocations", []))]
    return {"staff": staff, "total": len(staff)}


@router.post("/staff")
async def create_staff(req: StaffCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    # Validate allocations sum to 100
    allocs = req.site_allocations or []
    if allocs:
        total_pct = sum(a.get("allocation_pct", 0) for a in allocs)
        if abs(total_pct - 100) > 0.5:
            raise HTTPException(400, f"Site allocations must total 100%. Got {total_pct}%")

    # ── MASTERS LINK: Ensure staff exists in db.parties (Single Source of Truth) ──
    masters_party_id = req.masters_party_id
    if masters_party_id:
        # Validate provided party exists and is of type staff
        existing = await db.parties.find_one(
            {"id": masters_party_id, "company_id": cid, "status": "active"}, {"_id": 0})
        if not existing:
            raise HTTPException(400, "Provided masters_party_id not found in Masters")
        if existing.get("party_type") != "staff":
            raise HTTPException(400, f"Party is type '{existing.get('party_type')}', expected 'staff'")
    else:
        # Auto-create party in Masters with party_type=staff
        # Check if same name+phone already exists
        match_q = {"company_id": cid, "party_type": "staff", "status": "active"}
        if req.phone:
            match_q["phone"] = req.phone
        else:
            match_q["name"] = req.name
        existing = await db.parties.find_one(match_q, {"_id": 0})
        if existing:
            masters_party_id = existing["id"]
        else:
            masters_party_id = str(uuid.uuid4())
            party_doc = {
                "id": masters_party_id, "company_id": cid,
                "name": req.name, "name_lower": req.name.lower(),
                "phone": req.phone or "",
                "party_type": "staff", "status": "active",
                "created_by": user["id"],
                "created_at": _now(), "updated_at": _now(),
            }
            await db.parties.insert_one(party_doc)

    staff = {
        "id": str(uuid.uuid4()), "company_id": cid, "record_type": "staff_master",
        "masters_party_id": masters_party_id,
        "name": req.name, "phone": req.phone, "designation": req.designation,
        "joining_date": req.joining_date, "salary_type": req.salary_type,
        "base_salary": req.base_salary,
        "site_allocations": allocs,
        "bank_details": req.bank_details,
        "pf_enabled": req.pf_enabled, "esi_enabled": req.esi_enabled,
        "status": req.status,
        "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
    }
    await db.salary_staff.insert_one(staff)
    staff.pop("_id", None)
    await create_audit_log(cid, "salary_staff", staff["id"], "create", user["id"], user["name"], after_data={"name": req.name, "masters_party_id": masters_party_id})
    return {"message": "Staff created", "staff": staff}


@router.get("/staff/{staff_id}")
async def get_staff(staff_id: str, user: dict = Depends(get_current_user)):
    s = await db.salary_staff.find_one({"id": staff_id, "company_id": user["company_id"]}, {"_id": 0})
    if not s:
        raise HTTPException(404, "Staff not found")
    return {"staff": s}


@router.put("/staff/{staff_id}")
async def update_staff(staff_id: str, req: StaffUpdate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    update = {k: v for k, v in req.model_dump().items() if v is not None}
    if "site_allocations" in update:
        total_pct = sum(a.get("allocation_pct", 0) for a in update["site_allocations"])
        if update["site_allocations"] and abs(total_pct - 100) > 0.5:
            raise HTTPException(400, f"Allocations must total 100%. Got {total_pct}%")
    update["updated_at"] = _now()
    r = await db.salary_staff.update_one({"id": staff_id, "company_id": cid}, {"$set": update})
    if r.matched_count == 0:
        raise HTTPException(404, "Staff not found")
    await create_audit_log(cid, "salary_staff", staff_id, "update", user["id"], user["name"], after_data=update)
    return {"message": "Staff updated"}


@router.delete("/staff/{staff_id}")
async def delete_staff(staff_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    await db.salary_staff.delete_one({"id": staff_id, "company_id": cid})
    return {"message": "Staff deleted"}


# ═══════════════════════════════════════════
# 2) SALARY TEMPLATES
# ═══════════════════════════════════════════

@router.get("/templates")
async def list_templates(user: dict = Depends(get_current_user)):
    templates = await db.salary_templates.find({"company_id": user["company_id"]}, {"_id": 0}).sort("name", 1).to_list(100)
    return {"templates": templates, "total": len(templates)}


@router.post("/templates")
async def create_template(req: TemplateCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    tmpl = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "name": req.name, "designation": req.designation,
        "earnings": req.earnings, "deductions": req.deductions,
        "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
    }
    await db.salary_templates.insert_one(tmpl)
    tmpl.pop("_id", None)
    return {"message": "Template created", "template": tmpl}


@router.put("/templates/{template_id}")
async def update_template(template_id: str, req: TemplateUpdate, user: dict = Depends(get_current_user)):
    update = {k: v for k, v in req.model_dump().items() if v is not None}
    update["updated_at"] = _now()
    r = await db.salary_templates.update_one({"id": template_id, "company_id": user["company_id"]}, {"$set": update})
    if r.matched_count == 0:
        raise HTTPException(404, "Template not found")
    return {"message": "Template updated"}


@router.delete("/templates/{template_id}")
async def delete_template(template_id: str, user: dict = Depends(get_current_user)):
    await db.salary_templates.delete_one({"id": template_id, "company_id": user["company_id"]})
    return {"message": "Template deleted"}


# ═══════════════════════════════════════════
# 3) PAYROLL RUN (Generate Slips)
# ═══════════════════════════════════════════

def _calc_component(comp, base_salary):
    """Calculate a component value — fixed or % of basic."""
    if comp.get("type") == "pct_of_basic":
        return round(base_salary * comp.get("value", 0) / 100, 2)
    return round(comp.get("value", 0), 2)


@router.post("/payroll/run")
async def run_payroll(req: PayrollRunRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    # Get staff
    q = {"company_id": cid, "record_type": "staff_master", "status": "active"}
    if req.staff_ids:
        q["id"] = {"$in": req.staff_ids}
    staff_list = await db.salary_staff.find(q, {"_id": 0}).to_list(1000)
    if not staff_list:
        raise HTTPException(400, "No active staff found")

    # Get sites for name resolution
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)
    site_map = {s["id"]: s["name"] for s in sites}

    created = 0
    skipped = 0
    slips = []
    for s in staff_list:
        # Check if slip already exists
        existing = await db.salary_slips.find_one({"company_id": cid, "staff_id": s["id"], "month": req.month})
        if existing:
            skipped += 1
            continue

        base = s.get("base_salary", 0)
        # Build earnings
        earnings = [{"name": "Basic", "type": "fixed", "value": base, "amount": base}]
        # Default HRA 10%
        hra = round(base * 0.1, 2)
        earnings.append({"name": "HRA", "type": "pct_of_basic", "value": 10, "amount": hra})

        # Check overrides
        overrides = (req.override_components or {}).get(s["id"], {})
        if overrides.get("bonus"):
            earnings.append({"name": "Bonus", "type": "fixed", "value": overrides["bonus"], "amount": overrides["bonus"]})
        if overrides.get("overtime"):
            earnings.append({"name": "Overtime", "type": "fixed", "value": overrides["overtime"], "amount": overrides["overtime"]})

        # Build deductions
        deductions = []
        if s.get("pf_enabled"):
            pf = round(base * 0.12, 2)
            deductions.append({"name": "PF", "type": "pct_of_basic", "value": 12, "amount": pf})
        if s.get("esi_enabled"):
            esi = round(base * 0.0075, 2)
            deductions.append({"name": "ESI", "type": "pct_of_basic", "value": 0.75, "amount": esi})
        if overrides.get("penalty"):
            deductions.append({"name": "Penalty", "type": "fixed", "value": overrides["penalty"], "amount": overrides["penalty"]})
        if overrides.get("advance_recovery"):
            deductions.append({"name": "Advance Recovery", "type": "fixed", "value": overrides["advance_recovery"], "amount": overrides["advance_recovery"]})

        gross = round(sum(e["amount"] for e in earnings), 2)
        total_ded = round(sum(d["amount"] for d in deductions), 2)
        net = round(gross - total_ded, 2)

        # Guard: block over-deduction (net salary cannot be negative)
        if net < 0:
            raise HTTPException(400, f"Net salary for {s['name']} is negative ({net}). Deductions ({total_ded}) exceed gross ({gross}). Reduce deductions or increase base salary.")

        # Site cost allocation
        allocs = s.get("site_allocations", [])
        site_costs = []
        if allocs:
            for a in allocs:
                cost = round(net * a.get("allocation_pct", 0) / 100, 2)
                site_costs.append({
                    "site_id": a["site_id"], "site_name": site_map.get(a["site_id"], ""),
                    "allocation_pct": a["allocation_pct"], "cost": cost
                })
        else:
            # Default: 100% to first assigned site or office
            primary_site = s.get("site_allocations", [{}])[0].get("site_id") if s.get("site_allocations") else None
            if not primary_site:
                office = await db.sites.find_one({"company_id": cid, "is_office": True}, {"_id": 0})
                primary_site = office["id"] if office else (sites[0]["id"] if sites else None)
            if primary_site:
                site_costs.append({"site_id": primary_site, "site_name": site_map.get(primary_site, ""), "allocation_pct": 100, "cost": net})

        slip = {
            "id": str(uuid.uuid4()), "company_id": cid,
            "staff_id": s["id"], "staff_name": s["name"],
            "designation": s.get("designation", ""),
            "month": req.month, "salary_type": s.get("salary_type", "monthly"),
            "base_salary": base,
            "earnings": earnings, "deductions": deductions,
            "gross": gross, "total_deductions": total_ded, "net_salary": net,
            "site_costs": site_costs,
            "paid_amount": 0, "balance": net,
            "payment_status": "unpaid",  # unpaid | partial | paid
            "is_locked": False,
            "remarks": "",
            "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
        }
        await db.salary_slips.insert_one(slip)
        slip.pop("_id", None)
        slips.append(slip)
        created += 1

    return {"message": f"Payroll run complete: {created} slips generated, {skipped} skipped (already exist)", "created": created, "skipped": skipped, "slips": slips}


# ═══════════════════════════════════════════
# 4) SALARY SLIPS (View + Edit)
# ═══════════════════════════════════════════

@router.get("/slips")
async def list_slips(month: Optional[str] = None, staff_id: Optional[str] = None, site_id: Optional[str] = None,
                     payment_status: Optional[str] = None, designation: Optional[str] = None,
                     page: int = 1, limit: int = 50, user: dict = Depends(get_current_user)):
    q = {"company_id": user["company_id"]}
    if month:
        q["month"] = month
    if staff_id:
        q["staff_id"] = staff_id
    if payment_status:
        q["payment_status"] = payment_status
    if designation:
        q["designation"] = designation
    if site_id:
        q["site_costs.site_id"] = site_id
    total = await db.salary_slips.count_documents(q)
    slips = await db.salary_slips.find(q, {"_id": 0}).sort([("month", -1), ("staff_name", 1)]).skip((page - 1) * limit).limit(limit).to_list(limit)
    return {"slips": slips, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.get("/slips/{slip_id}")
async def get_slip(slip_id: str, user: dict = Depends(get_current_user)):
    s = await db.salary_slips.find_one({"id": slip_id, "company_id": user["company_id"]}, {"_id": 0})
    if not s:
        raise HTTPException(404, "Slip not found")
    # Get payments
    payments = await db.salary_payments.find({"company_id": user["company_id"], "slip_id": slip_id}, {"_id": 0}).sort("payment_date", -1).to_list(100)
    return {"slip": s, "payments": payments}


@router.put("/slips/{slip_id}")
async def update_slip(slip_id: str, req: SlipUpdate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    slip = await db.salary_slips.find_one({"id": slip_id, "company_id": cid}, {"_id": 0})
    if not slip:
        raise HTTPException(404, "Slip not found")
    if slip.get("is_locked"):
        raise HTTPException(400, "Slip is locked. Unlock before editing.")
    update = {}
    if req.earnings is not None:
        update["earnings"] = req.earnings
        gross = round(sum(e.get("amount", 0) for e in req.earnings), 2)
        update["gross"] = gross
    else:
        gross = slip.get("gross", 0)
    if req.deductions is not None:
        update["deductions"] = req.deductions
        total_ded = round(sum(d.get("amount", 0) for d in req.deductions), 2)
        update["total_deductions"] = total_ded
    else:
        total_ded = slip.get("total_deductions", 0)
    if req.earnings is not None or req.deductions is not None:
        net = round(gross - total_ded, 2)
        update["net_salary"] = net
        update["balance"] = round(net - slip.get("paid_amount", 0), 2)
        # Recalculate site costs
        staff = await db.salary_staff.find_one({"id": slip["staff_id"], "company_id": cid}, {"_id": 0})
        sites_list = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)
        site_map = {s["id"]: s["name"] for s in sites_list}
        allocs = staff.get("site_allocations", []) if staff else []
        site_costs = []
        for a in allocs:
            cost = round(net * a.get("allocation_pct", 0) / 100, 2)
            site_costs.append({"site_id": a["site_id"], "site_name": site_map.get(a["site_id"], ""), "allocation_pct": a["allocation_pct"], "cost": cost})
        if site_costs:
            update["site_costs"] = site_costs
    if req.remarks is not None:
        update["remarks"] = req.remarks
    update["updated_at"] = _now()
    await db.salary_slips.update_one({"id": slip_id}, {"$set": update})
    await create_audit_log(cid, "salary_slip", slip_id, "update", user["id"], user["name"], after_data=update)
    return {"message": "Slip updated"}


@router.post("/slips/{slip_id}/lock")
async def lock_slip(slip_id: str, user: dict = Depends(get_current_user)):
    await db.salary_slips.update_one({"id": slip_id, "company_id": user["company_id"]}, {"$set": {"is_locked": True, "updated_at": _now()}})
    return {"message": "Slip locked"}


@router.post("/slips/{slip_id}/unlock")
async def unlock_slip(slip_id: str, user: dict = Depends(get_current_user)):
    await db.salary_slips.update_one({"id": slip_id, "company_id": user["company_id"]}, {"$set": {"is_locked": False, "updated_at": _now()}})
    return {"message": "Slip unlocked"}


# ═══════════════════════════════════════════
# 5) SALARY PAYMENTS (Partial allowed)
# ═══════════════════════════════════════════

@router.post("/payments")
async def create_salary_payment(req: SalaryPaymentRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    slip = await db.salary_slips.find_one({"id": req.slip_id, "company_id": cid}, {"_id": 0})
    if not slip:
        raise HTTPException(404, "Salary slip not found")
    if req.amount <= 0:
        raise HTTPException(400, "Amount must be > 0")
    if req.amount > slip.get("balance", 0) + 0.01:
        raise HTTPException(400, f"Amount {req.amount} exceeds balance {slip.get('balance', 0)}")

    # Duplicate payment prevention: check if same slip+amount was paid in last 2 minutes
    from datetime import timedelta
    two_min_ago = (datetime.now(timezone.utc) - timedelta(minutes=2)).isoformat()
    recent_dup = await db.salary_payments.find_one({
        "company_id": cid, "slip_id": req.slip_id, "amount": req.amount,
        "created_at": {"$gte": two_min_ago},
    }, {"_id": 0, "id": 1, "pay_no": 1})
    if recent_dup:
        raise HTTPException(409, f"Duplicate payment detected. Payment {recent_dup.get('pay_no')} for same amount was created <2 min ago.")

    pay_no = await get_next_number(cid, "salary_payment", "SPAY")
    now_ts = _now()
    payment = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "pay_no": pay_no, "slip_id": req.slip_id,
        "staff_id": slip["staff_id"], "staff_name": slip["staff_name"],
        "month": slip["month"],
        "amount": req.amount,
        "payment_date": req.payment_date,
        "payment_mode": req.payment_mode,
        "bank_account_id": req.bank_account_id,
        "remarks": req.remarks,
        "created_by": user["id"], "created_at": now_ts, "updated_at": now_ts,
    }
    await db.salary_payments.insert_one(payment)

    # Update slip paid_amount + balance + status
    new_paid = round(slip.get("paid_amount", 0) + req.amount, 2)
    new_balance = round(slip.get("net_salary", 0) - new_paid, 2)
    new_status = "paid" if new_balance <= 0.01 else "partial"
    await db.salary_slips.update_one({"id": req.slip_id}, {"$set": {
        "paid_amount": new_paid, "balance": max(0, new_balance),
        "payment_status": new_status, "updated_at": now_ts
    }})

    # ── DUAL WRITE: Also create record in main payments collection ────────────
    # This ensures salary payments show in Payment ledger, profit engine, reports
    staff = await db.salary_staff.find_one({"id": slip["staff_id"], "company_id": cid}, {"_id": 0})
    masters_party_id = staff.get("masters_party_id") if staff else None

    # Determine primary site from slip's site_costs
    primary_site_id = None
    site_costs = slip.get("site_costs", [])
    if site_costs:
        primary_sc = max(site_costs, key=lambda x: x.get("allocation_pct", 0))
        primary_site_id = primary_sc.get("site_id")
    if not primary_site_id:
        office = await db.sites.find_one({"company_id": cid, "is_office": True}, {"_id": 0})
        primary_site_id = office["id"] if office else None

    if primary_site_id and masters_party_id:
        site_doc = await db.sites.find_one({"id": primary_site_id}, {"_id": 0})
        main_pay_no = await get_next_number(cid, "payment", "PAY")
        main_payment = {
            "id": str(uuid.uuid4()), "company_id": cid,
            "payment_no": main_pay_no, "payment_date": req.payment_date,
            "payment_type": "staff_salary",
            "site_id": primary_site_id,
            "project_id": site_doc.get("project_id") if site_doc else None,
            "party_id": masters_party_id,
            "party_type": "staff",
            "bank_account_id": req.bank_account_id,
            "is_cash": req.payment_mode == "cash",
            "is_audit": req.payment_mode != "cash",
            "amount": req.amount,
            "reference_no": pay_no,
            "remarks": f"Salary {slip.get('month', '')} - {slip.get('staff_name', '')}",
            "source_module": "salary",
            "source_salary_slip_id": req.slip_id,
            "source_salary_payment_id": payment["id"],
            "checked_status": "unchecked",
            "created_by": user["id"],
            "created_at": now_ts, "updated_at": now_ts,
        }
        await db.payments.insert_one(main_payment)

    # Create expense entries for site costs
    for sc in site_costs:
        site_cost_share = round(req.amount * sc.get("allocation_pct", 0) / 100, 2)
        if site_cost_share > 0:
            expense_no = await get_next_number(cid, "expense", "EXP")
            await db.expenses.insert_one({
                "id": str(uuid.uuid4()), "company_id": cid,
                "expense_no": expense_no,
                "expense_type": "salary", "category": "Salaries",
                "site_id": sc["site_id"], "site_name": sc.get("site_name", ""),
                "amount": site_cost_share,
                "expense_date": req.payment_date,
                "description": f"Salary {slip['month']} - {slip['staff_name']} ({sc.get('allocation_pct')}%)",
                "salary_payment_id": payment["id"], "salary_slip_id": req.slip_id,
                "created_by": user["id"], "created_at": now_ts, "updated_at": now_ts,
            })

    payment.pop("_id", None)
    await create_audit_log(cid, "salary_payment", payment["id"], "create", user["id"], user["name"],
                           after_data={"staff": slip["staff_name"], "month": slip["month"], "amount": req.amount})
    return {"message": "Payment recorded", "payment": payment, "new_balance": max(0, new_balance), "status": new_status}


@router.get("/payments")
async def list_payments(month: Optional[str] = None, staff_id: Optional[str] = None,
                        date_from: Optional[str] = None, date_to: Optional[str] = None,
                        page: int = 1, limit: int = 50, user: dict = Depends(get_current_user)):
    q = {"company_id": user["company_id"]}
    if month:
        q["month"] = month
    if staff_id:
        q["staff_id"] = staff_id
    if date_from:
        q["payment_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("payment_date", {})["$lte"] = date_to
    total = await db.salary_payments.count_documents(q)
    payments = await db.salary_payments.find(q, {"_id": 0}).sort("payment_date", -1).skip((page - 1) * limit).limit(limit).to_list(limit)
    return {"payments": payments, "total": total, "page": page}


@router.get("/pending-slips-by-party/{party_id}")
async def get_pending_slips_by_party(party_id: str, user: dict = Depends(get_current_user)):
    """Get unpaid/partial salary slips for a staff member (by masters_party_id) — used by Payment module."""
    cid = user["company_id"]
    staff = await db.salary_staff.find_one(
        {"company_id": cid, "masters_party_id": party_id}, {"_id": 0, "id": 1, "name": 1})
    if not staff:
        return {"slips": []}
    slips = await db.salary_slips.find(
        {"company_id": cid, "staff_id": staff["id"], "payment_status": {"$in": ["unpaid", "partial"]}},
        {"_id": 0, "id": 1, "month": 1, "net_salary": 1, "paid_amount": 1, "balance": 1, "staff_name": 1}
    ).sort("month", -1).to_list(50)
    return {"slips": slips, "staff_id": staff["id"], "staff_name": staff.get("name", "")}


# ═══════════════════════════════════════════
# 6) STAFF SALARY LEDGER
# ═══════════════════════════════════════════

@router.get("/ledger/{staff_id}")
async def staff_salary_ledger(staff_id: str, date_from: Optional[str] = None, date_to: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    staff = await db.salary_staff.find_one({"id": staff_id, "company_id": cid}, {"_id": 0})
    if not staff:
        raise HTTPException(404, "Staff not found")
    slips = await db.salary_slips.find({"company_id": cid, "staff_id": staff_id}, {"_id": 0}).sort("month", 1).to_list(500)
    payments = await db.salary_payments.find({"company_id": cid, "staff_id": staff_id}, {"_id": 0}).sort("payment_date", 1).to_list(1000)

    entries = []
    running_balance = 0
    for slip in slips:
        running_balance += slip.get("net_salary", 0)
        entries.append({
            "date": f"{slip.get('month', '2026-01')}-28", "type": "salary_due", "month": slip.get("month", ""),
            "description": f"Salary {slip['month']} (Gross: {slip.get('gross', 0)}, Ded: {slip.get('total_deductions', 0)})",
            "debit": slip.get("net_salary", 0), "credit": 0, "balance": round(running_balance, 2),
        })
        # Add payments for this slip
        slip_payments = [p for p in payments if p.get("slip_id") == slip["id"]]
        for p in slip_payments:
            running_balance -= p.get("amount", 0)
            entries.append({
                "date": p["payment_date"], "type": "payment", "month": slip["month"],
                "description": f"Payment via {p.get('payment_mode', 'bank')} ({p.get('pay_no', '')})",
                "debit": 0, "credit": p.get("amount", 0), "balance": round(running_balance, 2),
            })

    total_due = sum(s.get("net_salary", 0) for s in slips)
    total_paid = sum(p.get("amount", 0) for p in payments)
    return {
        "staff": {"id": staff["id"], "name": staff["name"], "designation": staff.get("designation", "")},
        "entries": entries,
        "summary": {"total_salary_due": round(total_due, 2), "total_paid": round(total_paid, 2), "outstanding": round(total_due - total_paid, 2)},
    }


# ═══════════════════════════════════════════
# EXPORT: Salary Register CSV
# ═══════════════════════════════════════════

@router.get("/export/salary-register")
async def export_salary_register(month: Optional[str] = None, site_id: Optional[str] = None,
                                  designation: Optional[str] = None, payment_status: Optional[str] = None,
                                  user: dict = Depends(get_current_user)):
    """Export salary register as CSV download."""
    from fastapi.responses import StreamingResponse
    import io, csv

    cid = user["company_id"]
    q = {"company_id": cid}
    if month:
        q["month"] = month
    if payment_status:
        q["payment_status"] = payment_status
    if designation:
        q["designation"] = designation
    if site_id:
        q["site_costs.site_id"] = site_id
    slips = await db.salary_slips.find(q, {"_id": 0}).sort([("month", -1), ("staff_name", 1)]).to_list(10000)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Month", "Staff Name", "Designation", "Base Salary", "Gross", "Deductions", "Net Salary", "Paid", "Balance", "Status"])
    total_gross = 0
    total_net = 0
    total_paid = 0
    for s in slips:
        gross = s.get("gross", 0)
        net = s.get("net_salary", 0)
        paid = s.get("paid_amount", 0)
        total_gross += gross
        total_net += net
        total_paid += paid
        writer.writerow([
            s["month"], s["staff_name"], s.get("designation", ""),
            s.get("base_salary", 0), gross, s.get("total_deductions", 0),
            net, paid, s.get("balance", 0), s.get("payment_status", "unpaid"),
        ])
    writer.writerow([])
    writer.writerow(["TOTALS", "", "", "", round(total_gross, 2), "", round(total_net, 2), round(total_paid, 2), round(total_net - total_paid, 2), ""])

    output.seek(0)
    filename = f"salary_register_{month or 'all'}.csv"
    await create_audit_log(cid, "salary_export", filename, "export", user["id"], user["name"],
                           after_data={"month": month, "slips_count": len(slips)})
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


# ═══════════════════════════════════════════
# 7) REPORTS (6 with advanced filters)
# ═══════════════════════════════════════════

@router.get("/reports/salary-register")
async def report_salary_register(month: Optional[str] = None, site_id: Optional[str] = None,
                                  designation: Optional[str] = None, payment_status: Optional[str] = None,
                                  search: Optional[str] = None,
                                  user: dict = Depends(get_current_user)):
    """Report 1: Salary Register — all slips for a month with gross/net/status."""
    cid = user["company_id"]
    q = {"company_id": cid}
    if month:
        q["month"] = month
    if payment_status:
        q["payment_status"] = payment_status
    if designation:
        q["designation"] = designation
    if site_id:
        q["site_costs.site_id"] = site_id
    slips = await db.salary_slips.find(q, {"_id": 0}).sort([("month", -1), ("staff_name", 1)]).to_list(5000)
    if search:
        slips = [s for s in slips if search.lower() in s.get("staff_name", "").lower()]
    data = []
    for s in slips:
        data.append({
            "month": s["month"], "staff_name": s["staff_name"], "designation": s.get("designation", ""),
            "base_salary": s.get("base_salary", 0), "gross": s["gross"],
            "deductions": s["total_deductions"], "net_salary": s["net_salary"],
            "paid": s.get("paid_amount", 0), "balance": s.get("balance", 0),
            "status": s["payment_status"], "slip_id": s["id"],
        })
    total_gross = sum(d["gross"] for d in data)
    total_net = sum(d["net_salary"] for d in data)
    total_paid = sum(d["paid"] for d in data)
    return {
        "report_name": "Salary Register",
        "tiles": {"total_staff": len(data), "total_gross": round(total_gross, 2), "total_net": round(total_net, 2), "total_paid": round(total_paid, 2), "total_balance": round(total_net - total_paid, 2)},
        "data": data,
    }


@router.get("/reports/site-cost-summary")
async def report_site_cost_summary(month: Optional[str] = None, site_id: Optional[str] = None,
                                    date_from: Optional[str] = None, date_to: Optional[str] = None,
                                    user: dict = Depends(get_current_user)):
    """Report 2: Site-wise Salary Cost Summary."""
    cid = user["company_id"]
    q = {"company_id": cid}
    if month:
        q["month"] = month
    slips = await db.salary_slips.find(q, {"_id": 0}).to_list(5000)
    site_costs = defaultdict(lambda: {"staff_count": 0, "total_cost": 0, "paid": 0})
    for s in slips:
        for sc in s.get("site_costs", []):
            if site_id and sc["site_id"] != site_id:
                continue
            key = sc.get("site_name", sc["site_id"])
            site_costs[key]["staff_count"] += 1
            site_costs[key]["total_cost"] += sc.get("cost", 0)
        paid_per_site = {}
        for sc in s.get("site_costs", []):
            paid_per_site[sc.get("site_name", "")] = round(s.get("paid_amount", 0) * sc.get("allocation_pct", 0) / 100, 2)
        for sn, paid in paid_per_site.items():
            if sn in site_costs:
                site_costs[sn]["paid"] += paid
    data = [{"site": k, "staff_count": v["staff_count"], "total_cost": round(v["total_cost"], 2), "paid": round(v["paid"], 2), "pending": round(v["total_cost"] - v["paid"], 2)} for k, v in site_costs.items()]
    data.sort(key=lambda x: x["total_cost"], reverse=True)
    return {"report_name": "Site-wise Salary Cost Summary", "tiles": {"total_sites": len(data), "total_cost": round(sum(d["total_cost"] for d in data), 2)}, "data": data}


@router.get("/reports/staff-ledger-summary")
async def report_staff_ledger_summary(site_id: Optional[str] = None, designation: Optional[str] = None,
                                       search: Optional[str] = None,
                                       user: dict = Depends(get_current_user)):
    """Report 3: Staff Salary Ledger Summary — dues/advance per staff."""
    cid = user["company_id"]
    q = {"company_id": cid, "record_type": "staff_master", "status": "active"}
    if designation:
        q["designation"] = designation
    staff_list = await db.salary_staff.find(q, {"_id": 0}).to_list(1000)
    if site_id:
        staff_list = [s for s in staff_list if any(a.get("site_id") == site_id for a in s.get("site_allocations", []))]
    if search:
        staff_list = [s for s in staff_list if search.lower() in s.get("name", "").lower()]
    data = []
    for s in staff_list:
        slips = await db.salary_slips.find({"company_id": cid, "staff_id": s["id"]}, {"_id": 0, "net_salary": 1, "paid_amount": 1}).to_list(500)
        total_due = sum(sl.get("net_salary", 0) for sl in slips)
        total_paid = sum(sl.get("paid_amount", 0) for sl in slips)
        data.append({
            "staff_name": s["name"], "designation": s.get("designation", ""),
            "base_salary": s.get("base_salary", 0),
            "total_salary_due": round(total_due, 2), "total_paid": round(total_paid, 2),
            "outstanding": round(total_due - total_paid, 2), "staff_id": s["id"],
        })
    data.sort(key=lambda x: x["outstanding"], reverse=True)
    return {"report_name": "Staff Salary Ledger Summary", "tiles": {"total_staff": len(data), "total_outstanding": round(sum(d["outstanding"] for d in data), 2)}, "data": data}


@router.get("/reports/payment-status")
async def report_payment_status(month: Optional[str] = None, site_id: Optional[str] = None,
                                 payment_status: Optional[str] = None,
                                 user: dict = Depends(get_current_user)):
    """Report 4: Salary Payment Status — paid/partial/unpaid."""
    cid = user["company_id"]
    q = {"company_id": cid}
    if month:
        q["month"] = month
    if payment_status:
        q["payment_status"] = payment_status
    if site_id:
        q["site_costs.site_id"] = site_id
    slips = await db.salary_slips.find(q, {"_id": 0}).sort([("month", -1), ("staff_name", 1)]).to_list(5000)
    data = [{"month": s["month"], "staff_name": s["staff_name"], "net_salary": s["net_salary"], "paid": s.get("paid_amount", 0), "balance": s.get("balance", 0), "status": s["payment_status"]} for s in slips]
    by_status = defaultdict(lambda: {"count": 0, "amount": 0})
    for s in slips:
        by_status[s["payment_status"]]["count"] += 1
        by_status[s["payment_status"]]["amount"] += s.get("net_salary", 0)
    return {
        "report_name": "Salary Payment Status",
        "tiles": {"total_slips": len(data), "paid": by_status["paid"]["count"], "partial": by_status["partial"]["count"], "unpaid": by_status["unpaid"]["count"]},
        "by_status": [{"status": k, **v} for k, v in by_status.items()],
        "data": data,
    }


@router.get("/reports/components-breakdown")
async def report_components_breakdown(month: Optional[str] = None, site_id: Optional[str] = None,
                                       designation: Optional[str] = None,
                                       user: dict = Depends(get_current_user)):
    """Report 5: Bonus/Allowances/Deductions Breakdown."""
    cid = user["company_id"]
    q = {"company_id": cid}
    if month:
        q["month"] = month
    if designation:
        q["designation"] = designation
    if site_id:
        q["site_costs.site_id"] = site_id
    slips = await db.salary_slips.find(q, {"_id": 0}).to_list(5000)
    earnings_agg = defaultdict(float)
    deductions_agg = defaultdict(float)
    for s in slips:
        for e in s.get("earnings", []):
            earnings_agg[e["name"]] += e.get("amount", 0)
        for d in s.get("deductions", []):
            deductions_agg[d["name"]] += d.get("amount", 0)
    earn_data = sorted([{"component": k, "type": "Earning", "total_amount": round(v, 2)} for k, v in earnings_agg.items()], key=lambda x: x["total_amount"], reverse=True)
    ded_data = sorted([{"component": k, "type": "Deduction", "total_amount": round(v, 2)} for k, v in deductions_agg.items()], key=lambda x: x["total_amount"], reverse=True)
    return {
        "report_name": "Salary Components Breakdown",
        "tiles": {"total_earnings": round(sum(earnings_agg.values()), 2), "total_deductions": round(sum(deductions_agg.values()), 2)},
        "earnings": earn_data, "deductions": ded_data,
    }


@router.get("/reports/designation-summary")
async def report_designation_summary(month: Optional[str] = None, site_id: Optional[str] = None,
                                      user: dict = Depends(get_current_user)):
    """Report 6: Designation-wise Salary Summary."""
    cid = user["company_id"]
    q = {"company_id": cid}
    if month:
        q["month"] = month
    if site_id:
        q["site_costs.site_id"] = site_id
    slips = await db.salary_slips.find(q, {"_id": 0}).to_list(5000)
    by_desig = defaultdict(lambda: {"count": 0, "total_gross": 0, "total_net": 0, "total_paid": 0})
    for s in slips:
        d = s.get("designation", "Unassigned")
        by_desig[d]["count"] += 1
        by_desig[d]["total_gross"] += s.get("gross", 0)
        by_desig[d]["total_net"] += s.get("net_salary", 0)
        by_desig[d]["total_paid"] += s.get("paid_amount", 0)
    data = [{"designation": k, **{kk: round(vv, 2) if isinstance(vv, float) else vv for kk, vv in v.items()}} for k, v in sorted(by_desig.items())]
    return {"report_name": "Designation-wise Salary Summary", "tiles": {"total_designations": len(data)}, "data": data}


@router.get("/reports/total-report")
async def report_total(site_id: Optional[str] = None, staff_id: Optional[str] = None,
                        date_from: Optional[str] = None, date_to: Optional[str] = None,
                        user: dict = Depends(get_current_user)):
    """Report 7: Total Report — Staff-wise salary due, payments, status, CTC."""
    cid = user["company_id"]
    EMPLOYER_PF_PCT = 12.0
    EMPLOYER_ESI_PCT = 3.25

    # Get staff (filtered by site)
    sq = {"company_id": cid, "record_type": "staff_master", "status": "active"}
    all_staff = await db.salary_staff.find(sq, {"_id": 0}).to_list(1000)
    
    # Filter by site
    s_ids = [s.strip() for s in site_id.split(",") if s.strip()] if site_id else []
    if s_ids:
        all_staff = [s for s in all_staff if any(a.get("site_id") in s_ids for a in s.get("site_allocations", []))]
    
    # Filter by staff
    st_ids = [s.strip() for s in staff_id.split(",") if s.strip()] if staff_id else []
    if st_ids:
        all_staff = [s for s in all_staff if s["id"] in st_ids]

    # Get sites for name resolution
    sites = await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(100)
    site_map = {s["id"]: s["name"] for s in sites}

    data = []
    total_due = 0; total_paid = 0; total_ctc = 0

    for staff in all_staff:
        sid = staff["id"]
        # Get slips for this staff
        slip_q = {"company_id": cid, "staff_id": sid}
        slips = await db.salary_slips.find(slip_q, {"_id": 0}).to_list(500)
        # Date filter on month
        if date_from:
            slips = [s for s in slips if s.get("month", "") >= date_from[:7]]
        if date_to:
            slips = [s for s in slips if s.get("month", "") <= date_to[:7]]

        staff_due = sum(s.get("net_salary", 0) for s in slips)
        staff_paid = sum(s.get("paid_amount", 0) for s in slips)
        balance = round(staff_due - staff_paid, 2)
        
        # CTC per slip
        staff_ctc = 0
        for s in slips:
            base = s.get("base_salary", 0)
            gross = s.get("gross", 0)
            emp_pf = base * EMPLOYER_PF_PCT / 100 if staff.get("pf_enabled") else 0
            emp_esi = base * EMPLOYER_ESI_PCT / 100 if staff.get("esi_enabled") else 0
            staff_ctc += gross + emp_pf + emp_esi

        # Status
        if balance > 0:
            status = "Dues"
            status_color = "red"
        elif balance < 0:
            status = "Advanced"
            status_color = "amber"
        else:
            status = "Settled"
            status_color = "green"

        # Sites
        alloc_sites = ", ".join(f"{site_map.get(a['site_id'], '?')} ({a['allocation_pct']}%)" for a in staff.get("site_allocations", []))

        total_due += staff_due
        total_paid += staff_paid
        total_ctc += staff_ctc

        data.append({
            "staff_name": staff["name"],
            "designation": staff.get("designation", ""),
            "sites": alloc_sites,
            "months": len(slips),
            "total_salary_due": round(staff_due, 2),
            "total_salary_paid": round(staff_paid, 2),
            "balance": balance,
            "status": status,
            "status_color": status_color,
            "remarks": f"₹{abs(balance):,.0f} {'due' if balance > 0 else 'advanced' if balance < 0 else 'clear'}",
            "ctc": round(staff_ctc, 2),
            "staff_id": sid,
        })

    data.sort(key=lambda x: abs(x["balance"]), reverse=True)
    total_balance = round(total_due - total_paid, 2)

    return {
        "report_name": "Total Salary Report",
        "tiles": {
            "total_staff": len(data),
            "total_salary_due": round(total_due, 2),
            "total_salary_paid": round(total_paid, 2),
            "total_balance": total_balance,
            "balance_status": "Dues" if total_balance > 0 else "Advanced" if total_balance < 0 else "Settled",
            "total_ctc": round(total_ctc, 2),
        },
        "data": data,
    }


# ═══════════════════════════════════════════
# REPORT CATALOG
# ═══════════════════════════════════════════

@router.get("/reports/catalog")
async def reports_catalog(user: dict = Depends(get_current_user)):
    return {
        "total": 7,
        "reports": [
            {"id": 1, "name": "Salary Register", "endpoint": "/salary-register", "description": "Month-wise salary slips with gross/net/status"},
            {"id": 2, "name": "Site-wise Salary Cost", "endpoint": "/site-cost-summary", "description": "Salary cost allocated per site"},
            {"id": 3, "name": "Staff Salary Ledger", "endpoint": "/staff-ledger-summary", "description": "Staff-wise dues and payments summary"},
            {"id": 4, "name": "Payment Status", "endpoint": "/payment-status", "description": "Paid/partial/unpaid salary breakdown"},
            {"id": 5, "name": "Components Breakdown", "endpoint": "/components-breakdown", "description": "Earnings vs deductions breakdown"},
            {"id": 6, "name": "Designation Summary", "endpoint": "/designation-summary", "description": "Salary grouped by designation"},
            {"id": 7, "name": "Total Report", "endpoint": "/total-report", "description": "Staff-wise salary due, payments, status, CTC for site"},
        ],
    }


# ═══════════════════════════════════════════
# DROPDOWN HELPERS
# ═══════════════════════════════════════════

@router.get("/dropdown/staff")
async def staff_dropdown(site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Get staff list. If site_id provided, only staff connected to those sites."""
    q = {"company_id": user["company_id"], "record_type": "staff_master", "status": "active"}
    staff = await db.salary_staff.find(q, {"_id": 0, "id": 1, "name": 1, "designation": 1, "site_allocations": 1}).to_list(1000)
    if site_id:
        s_ids = [s.strip() for s in site_id.split(",") if s.strip()]
        staff = [s for s in staff if any(a.get("site_id") in s_ids for a in s.get("site_allocations", []))]
    # Remove site_allocations from response to keep it clean
    for s in staff:
        s.pop("site_allocations", None)
    return {"staff": staff}


@router.get("/dropdown/months")
async def months_dropdown(user: dict = Depends(get_current_user)):
    slips = await db.salary_slips.find({"company_id": user["company_id"]}, {"_id": 0, "month": 1}).to_list(50000)
    months = sorted(set(s["month"] for s in slips), reverse=True)
    return {"months": months}
