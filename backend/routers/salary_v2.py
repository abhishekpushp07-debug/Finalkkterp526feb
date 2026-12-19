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
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Literal
from datetime import datetime, timezone
from contextvars import ContextVar
import uuid
import re

from deps import db, get_current_user, get_next_number, create_audit_log
import salary_tds
from financial_access import salary_access
from materialized_changes import on_source_change
from payment_sources import salary_source, payment_bank, allocate_salary_cost
from party_banks import PARTY_FIELDS, snapshot
from control_sources import today_ist
from ledger_periods import validate_period
from payroll_recoveries import period_end, component_total, recovery_total, prepare_recoveries, apply_recoveries, payroll_sites
from supplier_settlement import money
from salary_payout_reversals import SalaryPayoutReversal, reverse_salary_payout
from salary_payout_edit import SalaryPayoutEdit, edit_salary_payout
from corrections import correction_reason
from access_control.salary_scope import (salary_scope, assert_salary_record,
    validate_staff_allocations, salary_payment_pipeline, bounded_salary_rows)
from salary_options import (SalaryOptions, FIELDS as OPTION_FIELDS, checked_options, option_rows, slip_option_amounts,
    SlipOptionCorrection, corrected_lines)
from staff_pan import clean_pan, set_party_pan, with_pans
from salary_slip_edit import SlipEdit, SlipReason, daily_basic, month_days, edited_lines, editable, net_floor, employer_after, cancel_fields, CANCELLED

router = APIRouter(prefix="/api/salary-v2", tags=["Salary V2"], dependencies=[Depends(salary_access)])

def _now():
    return datetime.now(timezone.utc).isoformat()


# ═══════════════════════════════════════════
# PYDANTIC MODELS
# ═══════════════════════════════════════════

class StaffBank(BaseModel):
    """Staff's UPI id (optional); bank accounts themselves live on the linked Individual in Parties Master."""
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    upi: str = Field("", max_length=100, pattern=r"^$|^[A-Za-z0-9._-]{2,256}@[A-Za-z0-9]{2,64}$")


class StaffCreate(SalaryOptions):
    name: str
    phone: Optional[str] = ""
    designation: str = ""
    joining_date: Optional[str] = Field(None, pattern=r"^$|^\d{4}-\d{2}-\d{2}$")
    advance_recovery_monthly: Optional[float] = Field(None, ge=0, le=10_000_000, allow_inf_nan=False)   # plan 12 Dec A3: cut on each automatic slip while an advance is pending
    salary_type: str = "monthly"  # monthly | daily | contract
    base_salary: float = 0
    site_allocations: List[dict] = []  # [{site_id, allocation_pct, effective_from}]
    bank_details: Optional[StaffBank] = None
    pf_enabled: bool = False
    esi_enabled: bool = False
    status: str = "active"
    masters_party_id: Optional[str] = None  # Link to db.parties (party_type=staff)
    pan: Optional[str] = Field(default=None, max_length=12)  # saved on the linked Individual, not on the staff record

class StaffUpdate(SalaryOptions):
    name: Optional[str] = None
    phone: Optional[str] = None
    designation: Optional[str] = None
    joining_date: Optional[str] = Field(None, pattern=r"^$|^\d{4}-\d{2}-\d{2}$")
    advance_recovery_monthly: Optional[float] = Field(None, ge=0, le=10_000_000, allow_inf_nan=False)   # plan 12 Dec A3: cut on each automatic slip while an advance is pending
    salary_type: Optional[str] = None
    base_salary: Optional[float] = None
    site_allocations: Optional[List[dict]] = None
    bank_details: Optional[StaffBank] = None
    pf_enabled: Optional[bool] = None
    esi_enabled: Optional[bool] = None
    status: Optional[str] = None
    pan: Optional[str] = Field(default=None, max_length=12)

class TemplateCreate(BaseModel):
    name: str
    designation: str = ""
    earnings: List[dict] = []   # [{name, type: "fixed"|"pct_of_basic", value}]
    deductions: List[dict] = [] # [{name, type: "fixed"|"pct_of_basic", value}]

class PayrollRunRequest(BaseModel):
    month: str  # "2026-02"
    staff_ids: List[str] = []  # empty = all active staff
    override_components: Optional[dict] = None  # {staff_id: {bonus: X, penalty: Y}}

class SlipUpdate(BaseModel):
    earnings: Optional[List[dict]] = None
    deductions: Optional[List[dict]] = None
    remarks: Optional[str] = None
    correction_reason: Optional[str] = Field(default=None, max_length=500)

class SalaryPaymentRequest(BaseModel):
    slip_id: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    payment_date: str
    payment_mode: Literal["bank", "cash", "upi", "cheque"] = "bank"
    bank_account_id: Optional[str] = None
    pay_from_wallet_id: Optional[str] = None   # cash salary from this wallet; empty = Factory Cash
    remarks: Optional[str] = None
    party_bank_account_id: Optional[str] = Field(default=None, max_length=64)   # the staff's own account (Parties Master) it went to


# ═══════════════════════════════════════════
# 1) STAFF MASTER
# ═══════════════════════════════════════════

@router.get("/home-kpis")
async def salary_home_kpis(site_id: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None, staff_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    from payroll_summary import payroll_summary
    return await payroll_summary(user, site_id, date_from, date_to, staff_id)


@router.get("/staff")
async def list_staff(status: Optional[str] = "active", site_id: Optional[str] = None, search: Optional[str] = None, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    q = {"company_id": cid, "record_type": "staff_master", **salary_scope(user, site_id, "site_allocations")}
    if status:
        q["status"] = status
    if search:
        q["name"] = {"$regex": re.escape(search), "$options": "i"}
    staff = await db.salary_staff.find(q, {"_id": 0}).sort("name", 1).to_list(1000)
    return {"staff": await with_pans(cid, staff), "total": len(staff)}


@router.post("/staff")
async def create_staff(req: StaffCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    # Validate allocations sum to 100
    allocs = req.site_allocations or []
    await validate_staff_allocations(user, allocs)
    if allocs:
        total_pct = sum(a.get("allocation_pct", 0) for a in allocs)
        if abs(total_pct - 100) > 0.5:
            raise HTTPException(400, f"Site allocations must total 100%. Got {total_pct}%")
    options = checked_options(req.model_dump())
    pan = clean_pan(req.pan)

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
        # Auto-create party in Masters with party_type=staff, unless the same person (same name, and same phone when given) is already there.
        # NC-19: never by phone alone - two staff who share a phone are two people (one party would add up both salaries).
        existing = await db.parties.find_one({"company_id": cid, "party_type": "staff", "status": "active", "name": req.name, **({"phone": req.phone} if req.phone else {})}, {"_id": 0})
        if existing:
            masters_party_id = existing["id"]
        else:
            masters_party_id = str(uuid.uuid4())
            party_doc = {
                "id": masters_party_id, "company_id": cid,
                "name": req.name, "name_lower": req.name.lower(),
                "phone": req.phone or "",
                "party_type": "staff", "status": "active",
                **({"pan": pan} if pan else {}),
                "created_by": user["id"],
                "created_at": _now(), "updated_at": _now(),
            }
            await db.parties.insert_one(party_doc)

    staff = {
        "id": str(uuid.uuid4()), "company_id": cid, "record_type": "staff_master",
        "masters_party_id": masters_party_id,
        "name": req.name, "phone": req.phone, "designation": req.designation,
        "joining_date": req.joining_date or None, "salary_type": req.salary_type,
        "base_salary": req.base_salary, "advance_recovery_monthly": money(req.advance_recovery_monthly or 0),
        "site_allocations": allocs,
        "bank_details": req.bank_details.model_dump() if req.bank_details else None,
        "pf_enabled": req.pf_enabled, "esi_enabled": req.esi_enabled, **options,
        "status": req.status,
        "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
    }
    await db.salary_staff.insert_one(staff)
    staff.pop("_id", None)
    if existing:
        await set_party_pan(cid, masters_party_id, pan, user)
    await create_audit_log(cid, "salary_staff", staff["id"], "create", user["id"], user["name"], after_data={"name": req.name, "masters_party_id": masters_party_id})
    return {"message": "Staff created", "staff": {**staff, "pan": pan or ""}}


@router.get("/staff/{staff_id}")
async def get_staff(staff_id: str, user: dict = Depends(get_current_user)):
    s = await db.salary_staff.find_one({"id": staff_id, "company_id": user["company_id"]}, {"_id": 0})
    if not s:
        raise HTTPException(404, "Staff not found")
    assert_salary_record(user, s, "site_allocations")
    return {"staff": (await with_pans(user["company_id"], [s]))[0]}


@router.put("/staff/{staff_id}")
async def update_staff(staff_id: str, req: StaffUpdate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    current = await db.salary_staff.find_one({"id": staff_id, "company_id": cid}, {"_id": 0})
    if not current:
        raise HTTPException(404, "Staff not found")
    assert_salary_record(user, current, "site_allocations")
    if req.site_allocations is not None:
        await validate_staff_allocations(user, req.site_allocations)
    update = {k: v for k, v in req.model_dump().items() if v is not None}
    pan = clean_pan(update.pop("pan", None))
    if "site_allocations" in update:
        total_pct = sum(a.get("allocation_pct", 0) for a in update["site_allocations"])
        if update["site_allocations"] and abs(total_pct - 100) > 0.5:
            raise HTTPException(400, f"Allocations must total 100%. Got {total_pct}%")
    if any(key in update for key in OPTION_FIELDS):
        update.update(checked_options({**current, **update}))
    if "advance_recovery_monthly" in update:
        update["advance_recovery_monthly"] = money(update["advance_recovery_monthly"])
    if update.get("joining_date") == "":
        update.pop("joining_date")
    update["updated_at"] = _now()
    r = await db.salary_staff.update_one({"id": staff_id, "company_id": cid}, {"$set": update})
    if r.matched_count == 0:
        raise HTTPException(404, "Staff not found")
    await set_party_pan(cid, current.get("masters_party_id"), pan, user, clear=True)
    await create_audit_log(cid, "salary_staff", staff_id, "update", user["id"], user["name"], after_data=update)
    return {"message": "Staff updated"}


@router.delete("/staff/{staff_id}")
async def delete_staff(staff_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    current = await db.salary_staff.find_one({"id": staff_id, "company_id": cid}, {"_id": 0})
    if not current:
        raise HTTPException(404, "Staff not found")
    assert_salary_record(user, current, "site_allocations")
    if await db.salary_slips.find_one({"company_id": cid, "staff_id": staff_id}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "Staff has payroll history; mark inactive instead of deleting")
    await db.salary_staff.delete_one({"id": staff_id, "company_id": cid})
    # Audit item (Phase 2): an unused staff member's delete leaves its own history line
    await create_audit_log(cid, "salary_staff", staff_id, "delete", user["id"], user["name"],
                           before_data={k: current.get(k) for k in ("name", "phone", "designation", "joining_date", "salary_type", "base_salary", "status", "masters_party_id")})
    return {"message": "Staff deleted"}


# ═══════════════════════════════════════════
# ═══════════════════════════════════════════
# 3) PAYROLL RUN (Generate Slips)
# ═══════════════════════════════════════════

def slip_lines(s: dict, month: str, overrides: dict, haazri: dict | None = None, carry: dict | None = None) -> tuple[list, list]:
    """Earnings and deductions of one payroll slip: Basic, the ticked options, PF / ESI and the Payroll Run extras.
    A Daily staff member's Basic = (P + 0.5 x Aadha) x daily rate from that month's haazri (plan 12 Dec B1).
    carry = the old slip's own adjustments on Make again (salary_slip_edit.carried_lines); it replaces a fresh line of the same name
    (an Others option edited on the slip keeps the slip's amount)."""
    rate = s.get("base_salary", 0)
    if s.get("salary_type") == "daily":
        basic = daily_basic(rate, haazri["days"] if haazri else month_days(month))
        if haazri:
            basic["working"] = f"Haazri {haazri['p']} P + {haazri['h']} Aadha = {basic['working']}"
        earnings = [basic]
    else:
        earnings = [{"name": "Basic", "type": "fixed", "value": rate, "amount": rate}]
    base = earnings[0]["amount"]
    option_earnings, option_deductions = option_rows(s, base)
    earnings += option_earnings
    for key, name in (("bonus", "Bonus"), ("overtime", "Overtime")):
        if overrides.get(key):
            earnings.append({"name": name, "type": "fixed", "value": overrides[key], "amount": overrides[key]})
    deductions = []
    if s.get("pf_enabled"):
        deductions.append({"name": "PF", "type": "pct_of_basic", "value": 12, "amount": round(base * 0.12, 2)})
    if s.get("esi_enabled"):
        deductions.append({"name": "ESI", "type": "pct_of_basic", "value": 0.75, "amount": round(base * 0.0075, 2)})
    deductions += option_deductions
    if overrides.get("penalty"):
        deductions.append({"name": "Penalty", "type": "fixed", "value": overrides["penalty"], "amount": overrides["penalty"]})
    if carry:
        name = lambda r: str(r.get("name", "")).strip().lower()  # noqa: E731
        kept = {name(r) for r in carry["earnings"] + carry["deductions"]}
        earnings = [r for r in earnings if r is earnings[0] or name(r) not in kept] + carry["earnings"]
        deductions = [r for r in deductions if name(r) not in kept] + carry["deductions"]
    if overrides.get("advance_recovery"):
        deductions.append({"name": "Advance Recovery", "code": "advance_recovery", "type": "fixed", "value": overrides["advance_recovery"], "amount": overrides["advance_recovery"]})
    return earnings, deductions


async def make_slip(user: dict, s: dict, month: str, overrides: dict, extra: dict | None = None, carry: dict | None = None) -> dict:
    """One staff member's slip of one month, saved unchecked (Payroll Run, Make again and the monthly night run share it).
    A Daily staff member's slip is made from that month's haazri; with no box marked there is no slip ("haazri missing")."""
    cid, salary_date = user["company_id"], period_end(month)
    haazri = None
    if s.get("salary_type") == "daily":
        from salary_haazri import for_slip
        haazri = await for_slip(cid, s["id"], month)
        if not haazri:
            raise HTTPException(409, f"{s['name']}: {month} ki haazri nahi bhari (haazri missing). Pehle Salary → Haazri bhariye.")
    earnings, deductions = slip_lines(s, month, overrides, haazri, carry)
    base = earnings[0]["amount"]
    gross = component_total(earnings)
    total_ded = component_total(deductions)
    net = round(gross - total_ded, 2)
    if net < 0:   # net salary cannot be negative
        if carry:
            raise HTTPException(400, f"{s['name']}: nayi slip me kataui ({total_ded:g}) kamai ({gross:g}) se zyada ho jaati. Pehle purani slip ki Penalty / cut line "
                                     "Edit slip se kam kijiye, phir Make again.")
        raise HTTPException(400, f"Net salary for {s['name']} is negative ({net}). Deductions ({total_ded}) exceed gross ({gross}). Reduce deductions or increase base salary.")
    site_costs = await payroll_sites(user, s, gross)
    from salary_report_ctc import employer_snapshot
    recovery = recovery_total(deductions)
    planned_recoveries = await prepare_recoveries(user, s, recovery, salary_date)
    slip = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "staff_id": s["id"], "staff_name": s["name"],
        "designation": s.get("designation", ""),
        "month": month, "salary_type": s.get("salary_type", "monthly"),
        "salary_date": salary_date, "financial_contract_version": 2,
        "party_id": s.get("masters_party_id"), "party_type": "staff",
        "site_id": max(site_costs, key=lambda row: row["allocation_pct"])["site_id"],
        "salary_cost": gross, "salary_entitlement": money(net + recovery),
        "advance_recovery_amount": recovery, "revision": 1, "checked_status": "unchecked",
        "base_salary": s.get("base_salary", 0),
        "employer_contributions": employer_snapshot(s, base),
        "earnings": earnings, "deductions": deductions,
        "gross": gross, "total_deductions": total_ded, "net_salary": net,
        "site_costs": site_costs,
        "paid_amount": 0, "balance": net,
        "payment_status": "paid" if net == 0 else "unpaid",
        "is_locked": False,
        "remarks": "",
        "created_by": user["id"], "created_at": _now(), "updated_at": _now(),
        **({"haazri": haazri} if haazri else {}),
        **(extra or {}),
    }
    await db.salary_slips.insert_one(slip)
    slip.pop("_id", None)
    await apply_recoveries(user, slip, planned_recoveries)
    await create_audit_log(cid, "salary_slip", slip["id"], "create", user["id"], user["name"], after_data=slip)
    return slip


class AutoMonth(BaseModel):
    model_config = ConfigDict(extra="forbid")
    month: Optional[str] = Field(None, max_length=7)


@router.get("/auto/missing")
async def missing_slips(month: Optional[str] = None, user: dict = Depends(get_current_user)) -> dict:
    """Salary home banner: active staff (in your sites) with no slip yet for last month, or the asked past month."""
    from salary_auto import checked_month, missing_staff, label
    month = checked_month(month)
    scope = salary_scope(user, field="site_allocations")
    from salary_haazri import split_missing
    rows, no_haazri = await split_missing(user["company_id"], month, await missing_staff(user["company_id"], month, scope))
    no_date = await db.salary_staff.find({"company_id": user["company_id"], "record_type": "staff_master", "status": "active",
                                          "joining_date": {"$in": [None, ""]}, **scope}, {"_id": 0, "name": 1}).sort("name", 1).to_list(1000)
    return {"month": month, "label": label(month), "missing": len(rows), "names": [s["name"] for s in rows[:5]],
            "no_joining": len(no_date), "no_joining_names": [s["name"] for s in no_date],   # R-BUG-357: every name (the banner shows 3, then all on a tap)
            "no_haazri": len(no_haazri), "no_haazri_names": [s["name"] for s in no_haazri]}   # plan 12 Dec B1: Daily staff with no haazri get no slip


@router.post("/auto/make")
async def make_missing_slips(req: AutoMonth, user: dict = Depends(get_current_user)) -> dict:
    """'Abhi banaiye': only the missing slips of that month (unchecked); pressing twice never makes a second slip."""
    from salary_auto import checked_month, make_missing
    result = await make_missing(user, checked_month(req.month), salary_scope(user, field="site_allocations"))
    more = f" {result['left']} aur baaki hain: dobara dabaiye." if result["left"] else ""
    failed = f" {len(result['failed'])} nahi ban saki." if result["failed"] else ""
    failed += f" {len(result['no_haazri'])} Daily staff ki haazri missing: unki slip haazri bharne ke baad banegi." if result["no_haazri"] else ""
    done = f"{result['label']} ki {result['made']} slips bani." if result["made"] or failed else f"{result['label']} ki sab slips pehle se bani hain."
    return {**result, "message": f"{done}{more}{failed}"}


@router.post("/payroll/run")
async def run_payroll(req: PayrollRunRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    period_end(req.month)   # a wrong month format stops here, before any read
    # Get staff
    q = {"company_id": cid, "record_type": "staff_master", "status": "active", **salary_scope(user, field="site_allocations")}
    if req.staff_ids:
        q["id"] = {"$in": req.staff_ids}
    staff_list = await db.salary_staff.find(q, {"_id": 0}).limit(101).to_list(101)
    if len(staff_list) > 100 or len(req.staff_ids) > 100:
        raise HTTPException(400, "Select up to100 staff per payroll batch; no partial batch was saved")
    if not staff_list:
        raise HTTPException(400, "No active staff found")
    if req.staff_ids and {s["id"] for s in staff_list} != set(req.staff_ids):
        raise HTTPException(403, "Payroll selection includes unavailable staff; no batch saved")
    for staff in staff_list:
        await validate_staff_allocations(user, staff.get("site_allocations", []))

    from salary_haazri import split_missing
    no_haazri = {s["id"]: s["name"] for s in (await split_missing(cid, req.month, staff_list))[1]}
    created = 0
    skipped = 0
    slips = []
    for s in staff_list:
        if s["id"] in no_haazri:
            continue    # a Daily staff member with no haazri marked gets no slip
        if await db.salary_slips.find_one({"company_id": cid, "staff_id": s["id"], "month": req.month}, {"_id": 0, "id": 1}):
            skipped += 1   # a slip of this month already exists (a cancelled one too: it is made again only by "Make again")
            continue
        slips.append(await make_slip(user, s, req.month, (req.override_components or {}).get(s["id"], {})))
        created += 1

    missing = f"; {len(no_haazri)} Daily staff ki haazri missing ({', '.join(list(no_haazri.values())[:5])}), unki slip nahi bani" if no_haazri else ""
    return {"message": f"Payroll run complete: {created} slips generated, {skipped} skipped (already exist){missing}", "created": created, "skipped": skipped,
            "slips": slips, "haazri_missing": list(no_haazri.values())}


# ═══════════════════════════════════════════
# 4) SALARY SLIPS (View + Edit)
# ═══════════════════════════════════════════

@router.get("/slips")
async def list_slips(month: Optional[str] = None, staff_id: Optional[str] = None, site_id: Optional[str] = None,
                     payment_status: Optional[str] = None, designation: Optional[str] = None,
                     page: int = Query(1, ge=1, le=200), limit: int = Query(50, ge=1, le=200), oldest_first: bool = False, auto: bool = False,
                     user: dict = Depends(get_current_user)):
    q = {"company_id": user["company_id"], **salary_scope(user, site_id)}
    if month:
        q["month"] = month
    if auto:   # slips the system made by itself (the 1st-night run or "Abhi banaiye"), and their Make again
        q.setdefault("$and", []).append({"$or": [{"auto_month": {"$exists": True}}, {"auto_from_month": {"$exists": True}}]})
    if staff_id:
        q["staff_id"] = staff_id
    if payment_status:
        q["payment_status"] = payment_status
    if designation:
        q["designation"] = designation
    total = await db.salary_slips.count_documents(q)
    slips = await db.salary_slips.find(q, {"_id": 0}).sort([("month", 1 if oldest_first else -1), ("staff_name", 1)]).skip((page - 1) * limit).limit(limit).to_list(limit)
    await salary_tds.mark_slips(user["company_id"], slips)
    from salary_haazri import mark_changed
    await mark_changed(user["company_id"], slips)
    from salary_bank_files import mark_waiting
    await mark_waiting(user["company_id"], slips)
    return {"slips": slips, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.get("/slips/{slip_id}")
async def get_slip(slip_id: str, user: dict = Depends(get_current_user)):
    s = await db.salary_slips.find_one({"id": slip_id, "company_id": user["company_id"]}, {"_id": 0})
    if not s:
        raise HTTPException(404, "Slip not found")
    assert_salary_record(user, s)
    # Get payments
    payments = await db.salary_payments.find({"company_id": user["company_id"], "slip_id": slip_id}, {"_id": 0}).sort("payment_date", -1).to_list(100)
    await salary_tds.mark_slips(user["company_id"], [s])
    from salary_haazri import mark_changed
    await mark_changed(user["company_id"], [s])
    from salary_bank_files import mark_waiting
    await mark_waiting(user["company_id"], [s])
    return {"slip": s, "payments": payments}


@router.get("/slips/{slip_id}/pdf")
async def slip_pdf(slip_id: str, payments: bool = False, user: dict = Depends(get_current_user)):
    """Salary Slip PDF (made fresh, never stored). payments=true adds each payment, Paid so far and Balance."""
    from salary_slip_pdf import slip_response
    return await slip_response(user, slip_id, payments)


@router.put("/slips/{slip_id}")
async def update_slip(slip_id: str, req: SlipUpdate, user: dict = Depends(get_current_user)):
    return await save_slip(slip_id, req, user)


async def save_slip(slip_id: str, req: SlipUpdate, user: dict, extra: dict | None = None) -> dict:
    """Saves changed lines of a slip; it goes to Checking again. extra = more fields of the same change (Edit slip's employer snapshot)."""
    cid = user["company_id"]
    slip = await db.salary_slips.find_one({"id": slip_id, "company_id": cid}, {"_id": 0})
    if not slip:
        raise HTTPException(404, "Slip not found")
    assert_salary_record(user, slip)
    if slip.get("cancelled"):
        raise HTTPException(409, CANCELLED)
    if slip.get("is_locked"):
        raise HTTPException(400, "Slip is locked. Unlock before editing.")
    from salary_bank_files import assert_free
    await assert_free(cid, slip_id)
    reason = correction_reason(slip, req)
    update = {}
    if req.earnings is not None:
        update["earnings"] = req.earnings
        gross = component_total(req.earnings)
        update["gross"] = gross
    else:
        gross = slip.get("gross", 0)
    if req.deductions is not None:
        update["deductions"] = req.deductions
        total_ded = component_total(req.deductions)
        if recovery_total(req.deductions) != recovery_total(slip.get("deductions", [])):
            raise HTTPException(409, "Change advance recovery through the source-linked advance settlement")
        if slip_option_amounts({"deductions": req.deductions})["salary_tds"] != slip_option_amounts(slip)["salary_tds"]:
            from salary_tds_deposits import live_deposit
            held = await live_deposit(cid, slip_id)
            if held:  # deposited with the Govt: that line is closed until the deposit is cancelled
                raise HTTPException(409, f"Salary TDS of this slip is deposited ({held.get('deposit_no')}), so that line is not changed. Cancel the deposit first.")
        update["total_deductions"] = total_ded
    else:
        total_ded = slip.get("total_deductions", 0)
    if req.earnings is not None or req.deductions is not None:
        net = round(gross - total_ded, 2)
        from rejected_rule import counting
        paid_rows = await db.salary_payments.aggregate([
            {"$match": counting({"company_id": cid, "slip_id": slip_id})},
            {"$group": {"_id": None, "amount": {"$sum": "$amount"}}}, {"$project": {"_id": 0, "amount": 1}},
        ], maxTimeMS=10000).to_list(1)
        paid = money(paid_rows[0]["amount"] if paid_rows else 0)
        if net < paid or net < 0:
            raise HTTPException(409, "Revised net salary cannot be less than existing payments")
        update["net_salary"] = net
        update.update({"paid_amount": paid, "balance": money(net - paid),
            "payment_status": "paid" if net == paid else "partial" if paid else "unpaid"})
        if slip.get("financial_contract_version") == 2:
            update.update({"salary_cost": gross, "salary_entitlement": money(net + slip.get("advance_recovery_amount", 0))})
            update["site_costs"] = [{**row, "cost": value} for row, value in allocate_salary_cost(gross, slip["site_costs"])]
    if req.remarks is not None:
        update["remarks"] = req.remarks
    update.update({"updated_at": _now(), "revision": slip.get("revision", 1) + 1, "updated_by": user["id"], "updated_by_name": user.get("name", ""),
        "checked_status": "unchecked", "correction_reason": reason, **(extra or {})})   # maker-checker: the editor never checks his own edit
    tds_was, tds_now = slip_option_amounts(slip)["salary_tds"], slip_option_amounts({**slip, **update})["salary_tds"]
    change = {"$push": {"tds_changes": {"at": update["updated_at"], "day": today_ist(), "old": tds_was, "new": tds_now}}} if tds_was != tds_now else {}
    await db.salary_slips.update_one({"id": slip_id, "company_id": cid}, {"$set": update,   # Pocket 3: CA/Tally books a TDS change on its own day
        "$unset": {"checked_by": "", "checked_at": "", "first_opened_at": "", "opened_by": ""}, **change})
    await create_audit_log(cid, "salary_slip", slip_id, "update", user["id"], user["name"], before_data=slip, after_data={**slip, **update})
    return {"message": "Slip updated"}


@router.post("/slips/{slip_id}/correct-options")
async def correct_slip_options(slip_id: str, req: SlipOptionCorrection, user: dict = Depends(get_current_user)):
    """Hand correction of the HRA / Salary TDS / Others lines of a slip that is not fully paid; it goes to Checking again."""
    cid = user["company_id"]
    slip = await db.salary_slips.find_one({"id": slip_id, "company_id": cid}, {"_id": 0})
    if not slip:
        raise HTTPException(404, "Slip not found")
    assert_salary_record(user, slip)
    if slip.get("is_locked"):
        raise HTTPException(409, "Slip is locked. Unlock before correcting.")
    if slip.get("payment_status") == "paid":
        raise HTTPException(409, "This slip is fully paid, so its lines are not changed. Settle any extra amount through a staff advance or recovery.")
    earnings, deductions = corrected_lines(slip, req)
    await save_slip(slip_id, SlipUpdate(earnings=earnings, deductions=deductions, correction_reason=req.reason.strip()), user)
    saved = await db.salary_slips.find_one({"id": slip_id, "company_id": cid}, {"_id": 0})
    return {"message": "Slip corrected. It is in Checking again.", "slip": saved}


async def own_slip(user: dict, slip_id: str) -> dict:
    slip = await db.salary_slips.find_one({"id": slip_id, "company_id": user["company_id"]}, {"_id": 0})
    if not slip:
        raise HTTPException(404, "Slip not found")
    assert_salary_record(user, slip)
    return slip


@router.post("/slips/{slip_id}/edit")
async def edit_slip(slip_id: str, req: SlipEdit, user: dict = Depends(get_current_user)) -> dict:
    """Edit slip (plan 11 Dec): monthly amount / leave / days, bonus, penalty, HRA, Salary TDS and named lines; reason always; Checking again."""
    slip = await own_slip(user, slip_id)
    editable(slip)
    earnings, deductions, basic = edited_lines(slip, req)
    net_floor(slip, earnings, deductions)
    await save_slip(slip_id, SlipUpdate(earnings=earnings, deductions=deductions, correction_reason=req.reason.strip()), user, employer_after(slip, basic))
    saved = await db.salary_slips.find_one({"id": slip_id, "company_id": user["company_id"]}, {"_id": 0})
    return {"message": "Slip badal gayi. Ab yeh Checking me dobara jayegi.", "slip": saved}


@router.post("/slips/{slip_id}/cancel")
async def cancel_slip(slip_id: str, req: SlipReason, user: dict = Depends(get_current_user)) -> dict:
    """Cancel (never delete) a slip with nothing paid: it stays in history, counts nowhere and is not made again by itself."""
    slip = await own_slip(user, slip_id)
    cancel_fields(slip, user, req.reason.strip(), _now())   # a paid, locked or cancelled slip is refused before anything changes
    from salary_bank_files import assert_free
    await assert_free(user["company_id"], slip_id)
    from payroll_recoveries import give_back
    slip = await give_back(user, slip, req.reason.strip())   # plan 12 Dec A3: its advance recovery goes back to the pending advance
    fields = cancel_fields(slip, user, req.reason.strip(), _now())
    from slip_rejects import guard
    await guard(user, slip, "rejected")   # a live payout, advance recovery or Govt TDS deposit keeps the slip
    await db.salary_slips.update_one({"id": slip_id, "company_id": user["company_id"], "cancelled": {"$ne": True}},
                                     {"$set": fields, "$unset": {"first_opened_at": "", "opened_by": ""}})
    await create_audit_log(user["company_id"], "salary_slip", slip_id, "cancel", user["id"], user["name"], before_data=slip, after_data={**slip, **fields})
    return {"message": "Slip cancel ho gayi. Yeh history me rahegi, kisi total me nahi.", "slip": {**slip, **fields}}


@router.post("/slips/{slip_id}/make-again")
async def make_slip_again(slip_id: str, req: SlipReason, user: dict = Depends(get_current_user)) -> dict:
    """A cancelled month made again from the staff's saved salary, as a new unchecked slip; the cancelled one stays in history."""
    slip = await own_slip(user, slip_id)
    if not slip.get("cancelled"):
        raise HTTPException(409, "Sirf cancel hui slip dobara banti hai")
    cid = user["company_id"]
    if await db.salary_slips.find_one({"company_id": cid, "staff_id": slip["staff_id"], "month": slip["month"], "cancelled": {"$ne": True}}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "Is staff ki is mahine ki slip pehle se bani hui hai")
    staff = await db.salary_staff.find_one({"id": slip["staff_id"], "company_id": cid, "record_type": "staff_master"}, {"_id": 0})
    if not staff or staff.get("status") != "active":
        raise HTTPException(409, "Yeh staff ab active nahi hai, isliye slip dobara nahi banti")
    await validate_staff_allocations(user, staff.get("site_allocations", []))
    from salary_auto import auto_recovery
    from salary_slip_edit import carried_lines, carried_words
    carry = carried_lines(slip, staff)
    made = await make_slip(user, staff, slip["month"], await auto_recovery(cid, staff, slip["month"], carry),
                           {"made_again_from": slip_id, "remarks": req.reason.strip(),
                            **({"auto_from_month": slip.get("auto_month") or slip["auto_from_month"]} if slip.get("auto_month") or slip.get("auto_from_month") else {})}, carry)
    kept = [r for r in carry["earnings"] + carry["deductions"] if r in made["earnings"] + made["deductions"]]
    said = f" Purani slip se saath aaye: {carried_words(kept)}." if kept else ""
    return {"message": f"Slip dobara ban gayi.{said} Yeh Checking me jayegi.", "slip": made, "carried": kept}


@router.post("/slips/{slip_id}/haazri-again")
async def haazri_again(slip_id: str, user: dict = Depends(get_current_user)) -> dict:
    """Plan 12 Dec B1 "haazri badli — Make again": an unpaid slip whose haazri changed is cancelled (kept in history) and made again from
    today's haazri, in one save."""
    slip = await own_slip(user, slip_id)
    from salary_haazri import mark_changed
    if not slip.get("haazri") or slip.get("cancelled") or not (await mark_changed(user["company_id"], [slip]))[0].get("haazri_changed"):
        raise HTTPException(409, "Is slip ki haazri nahi badli, isliye dobara banane ki zarurat nahi")
    reason = SlipReason(reason="Haazri badli")
    await cancel_slip(slip_id, reason, user)
    again = await make_slip_again(slip_id, reason, user)
    made = again["slip"]
    from salary_slip_edit import carried_words
    said = f" Purani slip se saath aaye: {carried_words(again['carried'])}." if again["carried"] else ""
    return {"message": f"Nayi haazri se slip dobara ban gayi ({made['earnings'][0].get('days', 0):g} din).{said} Yeh Checking me jayegi.", "slip": made,
            "carried": again["carried"]}


@router.post("/slips/{slip_id}/lock")
async def lock_slip(slip_id: str, user: dict = Depends(get_current_user)):
    from access_control.salary_scope import assert_salary_record
    slip = await db.salary_slips.find_one({"id": slip_id, "company_id": user["company_id"]}, {"_id": 0})
    if not slip:
        raise HTTPException(404, "Salary slip not found")
    assert_salary_record(user, slip)
    await db.salary_slips.update_one({"id": slip_id, "company_id": user["company_id"]}, {"$set": {"is_locked": True, "updated_at": _now()}})
    return {"message": "Slip locked"}


@router.post("/slips/{slip_id}/unlock")
async def unlock_slip(slip_id: str, user: dict = Depends(get_current_user)):
    from access_control.salary_scope import assert_salary_record
    slip = await db.salary_slips.find_one({"id": slip_id, "company_id": user["company_id"]}, {"_id": 0})
    if not slip:
        raise HTTPException(404, "Salary slip not found")
    assert_salary_record(user, slip)
    await db.salary_slips.update_one({"id": slip_id, "company_id": user["company_id"]}, {"$set": {"is_locked": False, "updated_at": _now()}})
    return {"message": "Slip unlocked"}


# ═══════════════════════════════════════════
# 5) SALARY PAYMENTS (Partial allowed)
# ═══════════════════════════════════════════

FILE_PAYEE: ContextVar[dict | None] = ContextVar("salary_file_payee", default=None)   # a bank file pays the account copied in the file


async def payee_bank(cid: str, staff: dict, req: SalaryPaymentRequest) -> dict | None:
    """A copy of the staff's chosen own account (Parties Master), like a party payment keeps; cash goes to no account."""
    if not req.party_bank_account_id or req.payment_mode == "cash":
        return None
    party = await db.parties.find_one({"id": staff.get("masters_party_id"), "company_id": cid}, PARTY_FIELDS)
    return snapshot(party or {}, req.party_bank_account_id, kept=FILE_PAYEE.get())


@router.post("/payments")
async def create_salary_payment(req: SalaryPaymentRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    slip, staff, payment_site = await salary_source(user, req.slip_id)
    from salary_bank_files import assert_free
    await assert_free(cid, req.slip_id)   # plan 12 Dec B2: a slip in an open bank file is paid only through that file
    from salary_haazri import assert_same
    await assert_same(cid, slip)
    validate_period(None, req.payment_date)
    if slip.get("financial_contract_version") == 2 and req.payment_date < slip["salary_date"]:
        raise HTTPException(400, "Salary payout cannot predate its payroll period; use a linked staff advance instead")
    req.bank_account_id = await payment_bank(user, req.payment_mode == "cash", req.bank_account_id)
    from factory_cash import cash_precheck, prepare_cash, commit_cash
    await cash_precheck(user, req.payment_mode == "cash", req.amount, req.payment_date, req.pay_from_wallet_id)
    if round(req.amount, 2) != req.amount:
        raise HTTPException(400, "Salary payment must use at most two decimal places")
    if req.amount > slip["balance"]:
        raise HTTPException(400, f"Amount {req.amount} exceeds balance {slip.get('balance', 0)}")
    payee = await payee_bank(cid, staff, req)
    # Intent-key replay protection is shared by both payment entry points.
    # Two genuinely distinct equal instalments must remain valid payments.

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
        **({"party_bank": payee} if payee else {}),
        "created_by": user["id"], "created_at": now_ts, "updated_at": now_ts,
    }
    if slip.get("financial_contract_version") == 2:
        payment.update({"financial_contract_version": 2, "site_id": slip.get("site_id"),
            "staff_party_id": staff["masters_party_id"], "site_costs": slip["site_costs"]})
    if slip.get("source_opening_balance_id"):
        payment["source_opening_balance_id"] = slip["source_opening_balance_id"]
    await db.salary_payments.insert_one(payment)

    # Update slip paid_amount + balance + status
    new_paid = round(slip.get("paid_amount", 0) + req.amount, 2)
    new_balance = round(slip.get("net_salary", 0) - new_paid, 2)
    new_status = "paid" if new_balance == 0 else "partial"
    source_collection = db.opening_balances if slip.get("source_opening_balance_id") else db.salary_slips
    await source_collection.update_one({"id": req.slip_id, "company_id": cid}, {"$set": {
        "paid_amount": new_paid, "balance": max(0, new_balance),
        "payment_status": new_status, "updated_at": now_ts
    }})

    # ── DUAL WRITE: Also create record in main payments collection ────────────
    # This ensures salary payments show in Payment ledger, profit engine, reports
    masters_party_id = staff["masters_party_id"]
    primary_site_id = payment_site["id"]
    site_costs = slip.get("site_costs", [])

    if primary_site_id and masters_party_id:
        site_doc = await db.sites.find_one({"id": primary_site_id, "company_id": cid}, {"_id": 0})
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
            **({"party_bank": payee} if payee else {}),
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
        if slip.get("source_opening_balance_id"):
            main_payment["source_opening_balance_id"] = slip["source_opening_balance_id"]
            main_payment["cost_basis"] = "opening_liability_settlement"
        cash_leg = await prepare_cash(user, main_payment, wallet_id=req.pay_from_wallet_id)
        await db.payments.insert_one(main_payment)
        await commit_cash(user, cash_leg)
        await db.salary_payments.update_one({"id": payment["id"], "company_id": cid},
            {"$set": {"source_payment_id": main_payment["id"]}})
        payment["source_payment_id"] = main_payment["id"]
        await create_audit_log(cid, "payment", main_payment["id"], "create", user["id"], user["name"], after_data=main_payment)
        await on_source_change(cid, "payments", None, main_payment)

    # Create expense entries for site costs
    for sc, site_cost_share in (allocate_salary_cost(req.amount, site_costs) if slip.get("financial_contract_version") != 2 else []):
        if site_cost_share > 0:
            expense_no = await get_next_number(cid, "expense", "EXP")
            expense_doc = {
                "id": str(uuid.uuid4()), "company_id": cid,
                "expense_no": expense_no,
                "expense_type": "salary", "category": "Salaries",
                "site_id": sc["site_id"], "site_name": sc.get("site_name", ""),
                "amount": site_cost_share,
                "expense_date": req.payment_date,
                "description": f"Salary {slip['month']} - {slip['staff_name']} ({sc.get('allocation_pct')}%)",
                "salary_payment_id": payment["id"], "salary_slip_id": req.slip_id,
                "created_by": user["id"], "created_at": now_ts, "updated_at": now_ts,
            }
            await db.expenses.insert_one(expense_doc)
            await on_source_change(cid, "expenses", None, expense_doc)

    payment.pop("_id", None)
    await create_audit_log(cid, "salary_payment", payment["id"], "create", user["id"], user["name"],
                           after_data={"staff": slip["staff_name"], "month": slip["month"], "amount": req.amount})
    return {"message": "Payment recorded", "payment": payment, "new_balance": max(0, new_balance), "status": new_status}


@router.post("/payments/{payment_id}/reverse")
async def reverse_salary_payment(payment_id: str, req: SalaryPayoutReversal, user: dict = Depends(get_current_user)):
    return await reverse_salary_payout(payment_id, req, user)


@router.put("/payments/{payment_id}")
async def edit_salary_payment(payment_id: str, req: SalaryPayoutEdit, user: dict = Depends(get_current_user)):
    return await edit_salary_payout(payment_id, req, user)


@router.get("/payments")
async def list_payments(month: Optional[str] = None, staff_id: Optional[str] = None,
                        date_from: Optional[str] = None, date_to: Optional[str] = None,
                        site_id: Optional[str] = None,
                        page: int = Query(1, ge=1, le=200), limit: int = Query(50, ge=1, le=200), user: dict = Depends(get_current_user)):
    q = {"company_id": user["company_id"]}
    if month:
        q["month"] = month
    if staff_id:
        q["staff_id"] = staff_id
    if date_from:
        q["payment_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("payment_date", {})["$lte"] = date_to
    pipeline = salary_payment_pipeline(user, q, site_id) + [{"$facet": {
        "count": [{"$count": "total"}],
        "rows": [{"$sort": {"payment_date": -1, "id": -1}}, {"$skip": (page - 1) * limit},
                 {"$limit": limit}, {"$project": {"_id": 0}}]}}]
    result = (await db.salary_payments.aggregate(pipeline, maxTimeMS=10000).to_list(1))[0]
    total = result["count"][0]["total"] if result["count"] else 0
    from party_banks import masked
    payments = masked(result["rows"])
    return {"payments": payments, "total": total, "page": page}


@router.get("/pending-slips-by-party/{party_id}")
async def get_pending_slips_by_party(party_id: str, user: dict = Depends(get_current_user)):
    """Get unpaid/partial salary slips for a staff member (by masters_party_id) — used by Payment module."""
    cid = user["company_id"]
    staff = await db.salary_staff.find_one(
        {"company_id": cid, "masters_party_id": party_id, **salary_scope(user, field="site_allocations")}, {"_id": 0, "id": 1, "name": 1})
    if not staff:
        return {"slips": []}
    from rejected_rule import counting
    slips = await db.salary_slips.find(
        counting({"company_id": cid, "staff_id": staff["id"], **salary_scope(user), "payment_status": {"$in": ["unpaid", "partial"]}}),
        {"_id": 0, "id": 1, "month": 1, "net_salary": 1, "paid_amount": 1, "balance": 1, "staff_name": 1, "site_costs": 1, "earnings": 1, "deductions": 1}
    ).sort("month", -1).to_list(50)
    for s in slips:  # the Payment form only needs to know that Salary TDS is already cut on the slip
        s["salary_tds"] = slip_option_amounts({"earnings": s.pop("earnings", None), "deductions": s.pop("deductions", None)})["salary_tds"]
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
    assert_salary_record(user, staff, "site_allocations")
    party = await db.parties.find_one({"company_id": cid, "id": staff.get("masters_party_id")}, {"_id": 0})
    if party:
        from staff_financials import staff_party_ledger
        result = await staff_party_ledger(user, party, date_from, date_to)
        result["staff"] = {"id": staff["id"], "name": staff["name"], "designation": staff.get("designation", "")}
        result["summary"].update({"total_salary_due": result["summary"]["salary_entitled"],
            "total_paid": result["summary"]["salary_paid_net"], "outstanding": result["summary"]["closing_balance"]})
        return result
    from rejected_rule import counting
    slips = await bounded_salary_rows(db.salary_slips.find(counting({"company_id": cid, "staff_id": staff_id, **salary_scope(user)}), {"_id": 0}).sort("month", 1))
    payments = await bounded_salary_rows(db.salary_payments.find(counting({"company_id": cid, "staff_id": staff_id, "slip_id": {"$in": [s["id"] for s in slips]}}), {"_id": 0}).sort("payment_date", 1))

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
    from access_control.salary_scope import salary_scope
    from access_control.source_checks import require_source
    require_source(user, "finance.salary.view")
    from fastapi.responses import StreamingResponse
    import io, csv

    cid = user["company_id"]
    q = {"company_id": cid, **salary_scope(user, site_id)}
    if month:
        q["month"] = month
    if payment_status:
        q["payment_status"] = payment_status
    if designation:
        q["designation"] = designation
    slips = await db.salary_slips.find(q, {"_id": 0}).sort([("month", -1), ("staff_name", 1)]).limit(5001).to_list(5001)
    if len(slips) > 5000:
        raise HTTPException(409, "Narrow the salary export period; maximum 5000 complete records")

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Month", "Staff Name", "Designation", "Base Salary", "HRA", "Others (added)", "Gross", "Salary TDS", "Others (cut)",
                     "Deductions", "Net Salary", "Paid", "Balance", "Status", "Salary TDS deposit"])
    await salary_tds.mark_slips(cid, slips)
    tds_deposited = 0
    total_gross = 0
    total_net = 0
    total_paid = 0
    option_totals = {"hra": 0, "other_add": 0, "salary_tds": 0, "other_cut": 0}
    for s in slips:
        gross = s.get("gross", 0)
        net = s.get("net_salary", 0)
        paid = s.get("paid_amount", 0)
        total_gross += gross
        total_net += net
        total_paid += paid
        parts = slip_option_amounts(s)
        for key in option_totals:
            option_totals[key] += parts[key]
        writer.writerow([
            s["month"], s["staff_name"], s.get("designation", ""),
            s.get("base_salary", 0), parts["hra"], parts["other_add"], gross, parts["salary_tds"], parts["other_cut"],
            s.get("total_deductions", 0), net, paid, s.get("balance", 0), s.get("payment_status", "unpaid"),
            (s.get("salary_tds_deposit") or {}).get("text", ""),
        ])
        tds_deposited += parts["salary_tds"] if (s.get("salary_tds_deposit") or {}).get("status") == "Deposited" else 0
    writer.writerow([])
    writer.writerow(["TOTALS", "", "", "", money(option_totals["hra"]), money(option_totals["other_add"]), round(total_gross, 2),
                     money(option_totals["salary_tds"]), money(option_totals["other_cut"]), "", round(total_net, 2), round(total_paid, 2),
                     round(total_net - total_paid, 2), ""])
    if option_totals["salary_tds"]:
        writer.writerow([])
        writer.writerow(["Salary TDS cut", money(option_totals["salary_tds"])])
        writer.writerow(["Salary TDS deposited", money(tds_deposited)])
        writer.writerow(["Salary TDS to deposit", money(option_totals["salary_tds"] - tds_deposited)])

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
                                  search: Optional[str] = None, date_from: Optional[str] = None, date_to: Optional[str] = None,
                                  staff_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """S01 Salary Register — payslip facts with dated recovery and cash through the cutoff."""
    validate_period(date_from, date_to)
    from salary_register_reports import register_report
    return await register_report(user, month, site_id, designation, payment_status, search, date_from, date_to, staff_id)


@router.get("/reports/site-cost-summary")
async def report_site_cost_summary(month: Optional[str] = None, site_id: Optional[str] = None,
                                    date_from: Optional[str] = None, date_to: Optional[str] = None,
                                    staff_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """S02 Site-wise Salary Cost — stored site split of gross, CTC, entitlement and dated cash."""
    validate_period(date_from, date_to)
    from salary_register_reports import site_cost_report
    return await site_cost_report(user, month, site_id, date_from, date_to, staff_id)


@router.get("/reports/staff-ledger-summary")
async def report_staff_ledger_summary(site_id: Optional[str] = None, designation: Optional[str] = None,
                                       search: Optional[str] = None,
                                       date_from: Optional[str] = None, date_to: Optional[str] = None,
                                       month: Optional[str] = None, staff_id: Optional[str] = None,
                                       user: dict = Depends(get_current_user)):
    """S03 Staff Salary Ledger Summary — opening, period change, payouts and closing due/advance per staff."""
    from salary_report_balances import salary_balance_report
    from salary_report_ctc import month_cutoff
    return await salary_balance_report(user, site_id=site_id, staff_id=staff_id, date_from=date_from,
                                       date_to=month_cutoff(month, date_to), designation=designation, search=search,
                                       name="Staff Salary Ledger")


@router.get("/reports/payment-status")
async def report_payment_status(month: Optional[str] = None, site_id: Optional[str] = None,
                                 payment_status: Optional[str] = None,
                                 date_to: Optional[str] = None, staff_id: Optional[str] = None,
                                 user: dict = Depends(get_current_user)):
    """S04 Salary Payment Status — paid/partial/unpaid as at the cutoff."""
    from salary_report_status import salary_status_report
    return await salary_status_report(user, month, site_id, payment_status, date_to, staff_id)


@router.get("/reports/components-breakdown")
async def report_components_breakdown(month: Optional[str] = None, site_id: Optional[str] = None,
                                       designation: Optional[str] = None,
                                       date_from: Optional[str] = None, date_to: Optional[str] = None,
                                       staff_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """S05 Components — earnings, employee deductions, recovery and employer contributions kept apart."""
    validate_period(date_from, date_to)
    from salary_register_reports import components_report
    return await components_report(user, month, site_id, designation, date_from, date_to, staff_id)


@router.get("/reports/designation-summary")
async def report_designation_summary(month: Optional[str] = None, site_id: Optional[str] = None,
                                      date_from: Optional[str] = None, date_to: Optional[str] = None,
                                      staff_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """S06 Designation Summary — slip-recorded designation, unique headcount, earned vs cash."""
    validate_period(date_from, date_to)
    from salary_register_reports import designation_report
    return await designation_report(user, month, site_id, date_from, date_to, staff_id)


@router.get("/reports/total-report")
async def report_total(site_id: Optional[str] = None, staff_id: Optional[str] = None,
                        date_from: Optional[str] = None, date_to: Optional[str] = None,
                        user: dict = Depends(get_current_user)):
    """S07 Total Salary Report — staff-wise salary due, payments, advance, combined and CTC."""
    from salary_report_balances import salary_balance_report
    return await salary_balance_report(user, site_id, staff_id, date_from, date_to)


# ═══════════════════════════════════════════
# REPORT CATALOG
# ═══════════════════════════════════════════

@router.get("/reports/catalog")
async def reports_catalog(user: dict = Depends(get_current_user)):
    ctc = "/api/salary-v2/ctc-reports/"
    common = ["month", "date_from", "date_to", "site_id", "staff_id"]
    reports = [
        {"id": 1, "code": "S01", "name": "Salary Register", "endpoint": "/salary-register", "filters": common + ["designation", "payment_status", "search"], "description": "Every payslip: earned, deductions, recovery, net payable, cash paid and due"},
        {"id": 2, "code": "S02", "name": "Site-wise Salary Cost", "endpoint": "/site-cost-summary", "filters": common, "description": "Salary cost, CTC, paid and due per site from each slip's own split"},
        {"id": 3, "code": "S03", "name": "Staff Salary Ledger", "endpoint": "/staff-ledger-summary", "filters": common + ["designation"], "description": "Opening, earned, paid and closing due with advance per staff"},
        {"id": 4, "code": "S04", "name": "Payment Status", "endpoint": "/payment-status", "filters": ["month", "date_to", "site_id", "staff_id", "payment_status"], "description": "Paid/partial/unpaid as at the end of the month"},
        {"id": 5, "code": "S05", "name": "Components Breakdown", "endpoint": "/components-breakdown", "filters": common + ["designation"], "description": "Earnings, employee deductions, recovery and employer contributions"},
        {"id": 6, "code": "S06", "name": "Designation Summary", "endpoint": "/designation-summary", "filters": common, "description": "Salary grouped by the designation on each slip"},
        {"id": 7, "code": "S07", "name": "Total Report", "endpoint": "/total-report", "description": "Staff-wise salary due, payments, advance, combined balance and CTC"},
        {"id": 8, "code": "CTC01", "name": "Site-wise CTC", "endpoint": "/ctc-site-wise", "api_path": ctc + "site-wise", "filters": common + ["designation"], "description": "Gross + employer PF/ESI per site from each slip's own split"},
        {"id": 9, "code": "CTC02", "name": "Month-wise CTC", "endpoint": "/ctc-month-wise", "api_path": ctc + "month-wise", "filters": common + ["designation"], "description": "Employer cost by earning month (not payout month)"},
        {"id": 10, "code": "CTC03", "name": "Period-wise CTC", "endpoint": "/ctc-period-wise", "api_path": ctc + "period-wise", "filters": common + ["designation"], "description": "Employer cost per staff for the chosen period"},
    ]
    return {"total": len(reports), "reports": reports}


# ═══════════════════════════════════════════
# DROPDOWN HELPERS
# ═══════════════════════════════════════════

@router.get("/dropdown/staff")
async def staff_dropdown(site_id: Optional[str] = None, user: dict = Depends(get_current_user)):
    """Get staff list. If site_id provided, only staff connected to those sites."""
    q = {"company_id": user["company_id"], "record_type": "staff_master", "status": "active", **salary_scope(user, site_id, "site_allocations")}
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
    rows = await db.salary_slips.aggregate([
        {"$match": {"company_id": user["company_id"], **salary_scope(user)}},
        {"$group": {"_id": "$month"}}, {"$sort": {"_id": -1}}, {"$limit": 1200},
        {"$project": {"_id": 0, "month": "$_id"}}
    ], maxTimeMS=10000).to_list(1200)
    months = [row["month"] for row in rows if row.get("month")]
    return {"months": months}
