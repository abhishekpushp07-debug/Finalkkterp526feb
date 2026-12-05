"""Dated settlement contras restore payroll payable/advance asset without duplicate cost."""
import uuid
from fastapi import HTTPException
from deps import db, get_next_number
from financial_access import check
from access_control.salary_scope import assert_salary_record
from staff_advance_service import stamp
from supplier_settlement import money
from source_corrections import recheck_update, dated
from materialized_changes import on_source_change


async def reverse_settlement(advance, request, user):
    cid = user["company_id"]
    if advance.get("financial_contract_version") != 2:
        raise HTTPException(409, "Legacy advance source unresolved; no inferred reversal")
    scope = {"company_id": cid, "advance_id": advance["id"]}
    original = await db.staff_advance_settlements.find_one({**scope, "id": request.target_id}, {"_id": 0})
    if not original or original.get("reverses_settlement_id"):
        raise HTTPException(409, "Select an original advance settlement")
    from advance_rejects import refuse, refuse_reverse
    from rejected_rule import counting
    refuse(advance)
    refuse_reverse(original)
    if await db.staff_advance_settlements.find_one(counting({**scope, "reverses_settlement_id": original["id"]}), {"_id": 0, "id": 1}):
        raise HTTPException(409, "Settlement already reversed")
    latest = await db.staff_advance_settlements.find_one(scope, {"_id": 0, "settlement_date": 1}, sort=[("settlement_date", -1)])
    when = dated(request, latest["settlement_date"])
    amount = money(original["amount"])
    if amount > money(advance["settled_amount"]):
        raise HTTPException(409, "Settlement totals inconsistent; source review required")
    now, sid = stamp(), str(uuid.uuid4())
    row = {**original, "id": sid, "amount": -amount, "settlement_date": when,
        "settlement_type": original["settlement_type"] + "_reversal", "reverses_settlement_id": original["id"],
        "remarks": request.reason, "created_at": now, "created_by": user["id"], "checked_status": "unchecked"}
    for key in ("checked_at", "checked_by", "opened_by", "first_opened_at"):
        row.pop(key, None)
    if original["settlement_type"] == "salary_recovery":
        from source_action_service import can_edit
        if not can_edit(user, "finance.salary"):
            raise HTTPException(403, "Salary edit permission required for recovery reversal")
        slip = await db.salary_slips.find_one({"company_id": cid, "id": original["salary_slip_id"]}, {"_id": 0})
        if not slip or slip.get("financial_contract_version") != 2:
            raise HTTPException(409, "Original supported payroll source required")
        assert_salary_record(user, slip)
        if slip.get("is_locked"):
            raise HTTPException(409, "Unlock payroll before correcting recovery")
        recovery = money(slip.get("advance_recovery_amount", 0) - amount)
        if recovery < 0:
            raise HTTPException(409, "Salary recovery balance inconsistent")
        from payroll_recoveries import recovery_total, component_total
        deductions = [r for r in slip["deductions"] if not recovery_total([r])]
        if recovery:
            deductions.append({"name": "Advance Recovery", "code": "advance_recovery", "amount": recovery, "type": "fixed", "value": recovery})
        net = money(slip["net_salary"] + amount)
        update = {"deductions": deductions, "total_deductions": component_total(deductions),
            "net_salary": net, "advance_recovery_amount": recovery, "balance": money(net - slip.get("paid_amount", 0)),
            "payment_status": "partial" if slip.get("paid_amount") else "unpaid", "last_recovery_correction_date": when,
            "revision": slip.get("revision", 1) + 1, "correction_reason": request.reason}
        await db.salary_slips.update_one({"company_id": cid, "id": slip["id"]}, recheck_update(update))
    elif original["settlement_type"] in ("cash_refund", "bank_refund"):
        source = await db.payments.find_one({"company_id": cid, "id": original.get("source_payment_id"),
            "source_advance_settlement_id": original["id"]}, {"_id": 0})
        if not source or money(source["amount"]) != -amount:
            raise HTTPException(409, "Original refund cash posting missing/inconsistent")
        pay = {**source, "id": str(uuid.uuid4()), "payment_no": await get_next_number(cid, "payment", "REV"),
            "payment_date": when, "amount": amount, "source_module": "staff_advance_refund_reversal",
            "source_advance_settlement_id": sid, "reverses_payment_id": source["id"], "remarks": request.reason,
            "checked_status": "unchecked", "created_at": now, "created_by": user["id"], "updated_at": now}
        for key in ("checked_at", "checked_by", "opened_by", "first_opened_at", "cash_wallet_id", "cash_wallet_entry_id"):
            pay.pop(key, None)
        row["source_payment_id"] = pay["id"]
        await db.payments.insert_one(dict(pay))
        await on_source_change(cid, "payments", None, pay)
    else:
        raise HTTPException(409, "Unsupported legacy settlement; original source needs review")
    await db.staff_advance_settlements.insert_one(dict(row))
    settled = money(advance["settled_amount"] - amount)
    await db.staff_advances.update_one({"company_id": cid, "id": advance["id"]}, recheck_update({
        "settled_amount": settled, "remaining_amount": money(advance["amount"] - settled),
        "status": "partially_settled" if settled else "outstanding"}))
    return {"message": "Settlement reversed with dated linked sources; checking required", "settlement": row}