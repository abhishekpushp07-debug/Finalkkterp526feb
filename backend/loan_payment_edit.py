"""Edit of a loan repayment (owner 2026-12: "Har ek mein Edit button jodo"), new loan contract only.
The repayment and its payment line change together, the dated timeline is checked again (principal never negative, no rewrite before a
settled refund / rate change), its cash wallet line follows, and the payment goes back to Checking."""
from datetime import datetime, timezone

from fastapi import HTTPException

from corrections import correction_reason
from deps import create_audit_log, db
from loan_commands import scope, touch, writable
from loan_positions import calculate_position, validate_timeline
from materialized_changes import on_source_change

UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


async def edit_loan_payment(loan, payment_id, req, user):
    cid = user["company_id"]
    original = await db.loan_payments_v2.find_one({**scope(loan), "id": payment_id}, {"_id": 0})
    if not original or original.get("event_type") != "payment":
        raise HTTPException(409, "Only an original loan repayment is edited (a reversal or refund is not)")
    from rejected_rule import counting, counts
    live = counts(original)   # a Rejected repayment is already out of the loan's totals
    if await db.loan_payments_v2.find_one(counting({**scope(loan), "reverses_payment_id": payment_id}), {"_id": 0, "id": 1}):
        raise HTTPException(409, "This repayment is already reversed; record a new repayment instead")
    main = await db.payments.find_one({"company_id": cid, "id": original.get("source_payment_id")}, {"_id": 0})
    if not main:
        raise HTTPException(409, "This repayment has no payment line; it needs a reviewed reconciliation")
    if original.get("bank_account_id") and not req.bank_account_id:
        raise HTTPException(409, "A bank repayment does not become cash; reverse it and record a cash repayment")
    reason = correction_reason(main, req)
    sources = await writable(loan, min(original["date"], req.date), req.bank_account_id)
    opening_ids = {e["source_id"] for e in loan.get("interest_openings", []) if e["kind"] == "loan_interest_due"}
    if req.linked_schedule_id and req.linked_schedule_id not in opening_ids and not any(s["id"] == req.linked_schedule_id for s in sources["schedules"]):
        raise HTTPException(400, "Linked schedule not found for this loan")
    now = datetime.now(timezone.utc).isoformat()
    change = {"date": req.date, "amount_total": req.amount_total, "allocation_interest": req.allocation_interest,
              "allocation_principal": req.allocation_principal, "linked_schedule_id": req.linked_schedule_id,
              "bank_account_id": req.bank_account_id, "remarks": req.remarks, "correction_reason": reason,
              "revision": int(original.get("revision") or 1) + 1, "updated_by": user["id"], "updated_at": now}
    if loan.get("interest_openings"):   # whole rows: swap the edited one
        sources["payments"] = [{**p, **change} if p.get("id") == payment_id else p for p in sources["payments"]] + ([] if live else [{**original, **change}])
    else:                               # day totals: take the old repayment out of its day, put the new one in
        sources["payments"] += ([{"date": original["date"], "linked_schedule_id": original.get("linked_schedule_id") or "",
                                  **{k: -original.get(k, 0) for k in ("allocation_interest", "allocation_principal", "amount_total")}}] if live else []) + [
                                {"date": req.date, "linked_schedule_id": req.linked_schedule_id or "", "allocation_interest": req.allocation_interest,
                                 "allocation_principal": req.allocation_principal, "amount_total": req.amount_total}]
    validate_timeline(loan, sources)
    if loan.get("interest_openings"):
        calculate_position(loan, sources, req.date)
    after_main = {**{k: v for k, v in main.items() if k not in UNCHECK}, "payment_date": req.date, "amount": req.amount_total,
                  "allocation_principal": req.allocation_principal, "allocation_interest": req.allocation_interest,
                  "bank_account_id": req.bank_account_id, "is_cash": not bool(req.bank_account_id), "is_audit": bool(req.bank_account_id),
                  "remarks": req.remarks or main.get("remarks", ""), "correction_reason": reason, "checked_status": "unchecked",
                  "updated_by": user["id"], "updated_at": now}
    from factory_cash import resync_cash
    after_main.update(await resync_cash(user, main, after_main))
    await db.loan_payments_v2.update_one({**scope(loan), "id": payment_id}, {"$set": {**change, "checked_status": "unchecked"}, "$unset": UNCHECK})
    await db.payments.update_one({"company_id": cid, "id": main["id"]}, {"$set": {k: v for k, v in after_main.items() if k != "id"}, "$unset": UNCHECK})
    await on_source_change(cid, "payments", main, after_main)
    await create_audit_log(cid, "payment", main["id"], "update", user["id"], user.get("name", ""), main, after_main)
    await touch(loan, user, "payment_edit", {**original, **change})
    return {"message": "Loan repayment updated; it goes back to Checking", "payment": {**original, **change}}
