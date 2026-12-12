"""Dated payroll recovery changes an advance asset, never cash or salary cost again."""
import calendar
from datetime import date
from decimal import Decimal

from fastapi import HTTPException

from deps import db, create_audit_log
from material_movements import valid_site
from payment_sources import allocate_salary_cost
from staff_advance_service import record_settlement, stamp
from supplier_settlement import money
from transaction_queries import assert_site_access


def period_end(month):
    try:
        first = date.fromisoformat(month + "-01")
        return first.replace(day=calendar.monthrange(first.year, first.month)[1]).isoformat()
    except (TypeError, ValueError):
        raise HTTPException(400, "Salary month must be YYYY-MM") from None


def component_total(rows):
    if len(rows) > 50:
        raise HTTPException(400, "Up to 50 salary components are supported per slip")
    total = Decimal(0)
    for row in rows:
        try:
            value = Decimal(str(row.get("amount", 0)))
        except Exception:
            raise HTTPException(400, "Invalid salary component") from None
        if not value.is_finite() or value < 0 or value != value.quantize(Decimal("0.01")):
            raise HTTPException(400, "Salary components must be non-negative amounts in paise")
        total += value
    return float(total)


def recovery_total(deductions):
    return money(sum(row.get("amount", 0) for row in deductions
        if row.get("code") == "advance_recovery" or str(row.get("name", "")).lower().replace("_", " ").strip() == "advance recovery"))


async def prepare_recoveries(user, staff, amount, effective_date):
    amount = money(amount)
    if not amount:
        return []
    from rejected_rule import counting
    rows = await db.staff_advances.find(counting({"company_id": user["company_id"],
        "staff_party_id": staff.get("masters_party_id"), "financial_contract_version": 2,
        "advance_date": {"$lte": effective_date}, "remaining_amount": {"$gt": 0}}), {"_id": 0}).sort([("advance_date", 1), ("id", 1)]).limit(201).to_list(201)
    if len(rows) > 200:
        raise HTTPException(409, "Recover advances in explicit smaller batches")
    planned, remaining = [], amount
    for row in rows:
        assert_site_access(user, row["site_id"])
        value = money(min(remaining, row["remaining_amount"]))
        if value > 0:
            planned.append((row, value))
            remaining = money(remaining - value)
        if not remaining:
            break
    if remaining:
        raise HTTPException(409, "Advance recovery exceeds source-linked outstanding advances for this salary period")
    return planned


async def recovery_day(cid, slip):
    """Phase 2 (R-BUG-355): a slip made again after a cancel books its recovery on the day the cancelled slip's recovery was given back, when
    that is after the month end, so no month ever shows the old and the new recovery together (each month-end balance stays true)."""
    day = slip["salary_date"]
    if not slip.get("made_again_from"):
        return day
    from rejected_rule import counting
    rows = db.staff_advance_settlements
    old = [r["id"] for r in await rows.find({"company_id": cid, "salary_slip_id": slip["made_again_from"], "settlement_type": "salary_recovery"},
                                            {"_id": 0, "id": 1}).to_list(200)]
    back = await rows.find_one(counting({"company_id": cid, "reverses_settlement_id": {"$in": old}}), {"_id": 0, "settlement_date": 1},
                               sort=[("settlement_date", -1)]) if old else None
    return max(day, back["settlement_date"]) if back else day


async def apply_recoveries(user, slip, planned):
    day = await recovery_day(user["company_id"], slip) if planned else slip["salary_date"]
    for advance, amount in planned:
        await record_settlement(user, advance, amount, day, "salary_recovery",
            slip_id=slip["id"], remarks=f"Payroll recovery {slip['month']}")


async def give_back(user, slip, reason):
    """Plan 12 Dec A3: before a slip is cancelled, each live advance recovery on it is reversed (dated, nothing deleted), so the
    advance is pending again; returns the slip as it is after that."""
    if not money(slip.get("advance_recovery_amount") or 0):
        return slip
    from types import SimpleNamespace
    from advance_reversals import reverse_settlement
    from control_sources import today_ist
    from rejected_rule import counting
    cid, rows = user["company_id"], db.staff_advance_settlements
    for row in await rows.find(counting({"company_id": cid, "salary_slip_id": slip["id"], "settlement_type": "salary_recovery",
                                         "reverses_settlement_id": {"$in": [None, ""]}}), {"_id": 0}).to_list(200):
        if await rows.find_one(counting({"company_id": cid, "reverses_settlement_id": row["id"]}), {"_id": 1}):
            continue
        advance = await db.staff_advances.find_one({"company_id": cid, "id": row["advance_id"]}, {"_id": 0})
        latest = await rows.find_one({"company_id": cid, "advance_id": advance["id"]}, {"_id": 0, "settlement_date": 1}, sort=[("settlement_date", -1)])
        when = max(today_ist(), latest["settlement_date"])
        await reverse_settlement(advance, SimpleNamespace(target_id=row["id"], reason=reason, date=date.fromisoformat(when)), user)
    return await db.salary_slips.find_one({"company_id": cid, "id": slip["id"]}, {"_id": 0})


async def add_recovery_to_slip(user, advance, request):
    slip = await db.salary_slips.find_one({"id": request.salary_slip_id, "company_id": user["company_id"]}, {"_id": 0})
    if not slip:
        raise HTTPException(404, "Select a salary slip")
    from slip_rejects import refuse
    refuse(slip)
    if slip.get("is_locked"):
        raise HTTPException(409, "Unlock the salary slip before a recovery correction")
    staff = await db.salary_staff.find_one({"id": slip["staff_id"], "company_id": user["company_id"]}, {"_id": 0})
    if not staff or staff.get("masters_party_id") != advance["staff_party_id"]:
        raise HTTPException(409, "Advance and salary slip must belong to the same staff member")
    effective_date = slip.get("salary_date") or period_end(slip["month"])
    if request.settlement_date != effective_date:
        raise HTTPException(400, f"Salary recovery date must match the salary period end {effective_date}")
    if slip.get("financial_contract_version") != 2:
        raise HTTPException(409, "Legacy salary slip needs reviewed reconciliation before linked recovery")
    if slip.get("last_recovery_correction_date") and effective_date < slip["last_recovery_correction_date"]:
        raise HTTPException(409, "A later recovery correction exists; use the next supported payroll period")
    for cost in slip.get("site_costs", []):
        assert_site_access(user, cost["site_id"])
    from rejected_rule import counting
    paid = await db.salary_payments.aggregate([
        {"$match": counting({"company_id": user["company_id"], "slip_id": slip["id"]})},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}, {"$project": {"_id": 0, "total": 1}},
    ], maxTimeMS=10000).to_list(1)
    already_paid = money(paid[0]["total"] if paid else 0)
    net = money(slip["net_salary"] - request.amount)
    if net < already_paid:
        raise HTTPException(409, "Recovery exceeds unpaid salary; existing payouts cannot be rewritten")
    recovery = money(slip.get("advance_recovery_amount", 0) + request.amount)
    deductions = [row for row in slip["deductions"] if not recovery_total([row])]
    deductions.append({"name": "Advance Recovery", "code": "advance_recovery", "type": "fixed", "value": recovery, "amount": recovery})
    settlement = await record_settlement(user, advance, request.amount, effective_date, "salary_recovery",
        slip_id=slip["id"], remarks=request.remarks)
    update = {"deductions": deductions, "total_deductions": component_total(deductions),
        "advance_recovery_amount": recovery, "net_salary": net, "paid_amount": already_paid,
        "balance": money(net - already_paid), "payment_status": "paid" if net == already_paid else "partial" if already_paid else "unpaid",
        "checked_status": "unchecked", "correction_reason": request.remarks,
        "revision": slip.get("revision", 1) + 1, "updated_at": stamp()}
    await db.salary_slips.update_one({"id": slip["id"], "company_id": user["company_id"]},
        {"$set": update, "$unset": {"checked_by": "", "checked_at": "", "opened_by": "", "first_opened_at": ""}})
    await create_audit_log(user["company_id"], "salary_slip", slip["id"], "advance_recovery", user["id"], user["name"], before_data=slip, after_data=update)
    return {"message": "Advance recovered against salary; checking required again", "settlement": settlement, "slip": {**slip, **update}}


async def payroll_sites(user, staff, gross):
    allocations = staff.get("site_allocations", [])
    if not allocations:
        raise HTTPException(409, "Staff must have site allocation before payroll")
    if len({row.get("site_id") for row in allocations}) != len(allocations):
        raise HTTPException(400, "Duplicate salary allocation site")
    costs = []
    for allocation, amount in allocate_salary_cost(gross, allocations):
        site = await valid_site(user, allocation["site_id"])
        costs.append({"site_id": site["id"], "site_name": site["name"], "allocation_pct": allocation["allocation_pct"], "cost": amount})
    return costs