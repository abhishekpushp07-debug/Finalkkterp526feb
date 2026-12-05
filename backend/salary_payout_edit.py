"""Edit of a salary payout (owner 2026-12: "Har ek mein Edit button jodo"), new salary contract only.
The payout and its payment line change together, the slip's paid / balance is counted again, the cash wallet line follows, and both
go back to Checking. A bank payout does not become cash (reverse it and pay in cash); a reversed payout is not edited."""
from datetime import datetime, timezone
from typing import Literal, Optional

from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import create_audit_log, db
from financial_access import check
from ledger_periods import validate_period
from materialized_changes import on_source_change
from payment_sources import payment_bank, salary_source
from supplier_settlement import money
from rejected_rule import counting, counts

UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


class SalaryPayoutEdit(BaseModel):
    amount: float = Field(gt=0, allow_inf_nan=False)
    payment_date: str
    payment_mode: Literal["bank", "cash", "upi", "cheque"] = "bank"
    bank_account_id: Optional[str] = None
    remarks: Optional[str] = Field(None, max_length=1000)
    correction_reason: str = Field(default="", max_length=500)


async def edit_salary_payout(payment_id, req, user):
    check(user, "salary_edit")
    cid = user["company_id"]
    original = await db.salary_payments.find_one({"company_id": cid, "id": payment_id}, {"_id": 0})
    if not original or money(original.get("amount", 0)) <= 0 or original.get("reverses_salary_payment_id"):
        raise HTTPException(409, "Select an original salary payout")
    if original.get("financial_contract_version") != 2:
        raise HTTPException(409, "Legacy salary payout created cash-basis expenses; reconcile it before editing")
    if original.get("status") == "reversed" or original.get("reversal_id"):
        raise HTTPException(409, "This payout is already reversed; record a new payout instead")
    main = await db.payments.find_one({"company_id": cid, "id": original.get("source_payment_id")}, {"_id": 0})
    if not main or money(main["amount"]) != money(original["amount"]):
        raise HTTPException(409, "Original salary cash posting is missing or inconsistent; source review required")
    reason = req.correction_reason.strip()
    if "checked" in (original.get("checked_status"), main.get("checked_status")) and len(reason) < 3:
        raise HTTPException(400, "A correction reason is required for a checked entry")
    if original.get("payment_mode") != "cash" and req.payment_mode == "cash":
        raise HTTPException(409, "A bank payout does not become cash; reverse it and record a cash payout")
    slip, _, _ = await salary_source(user, original["slip_id"])
    validate_period(None, req.payment_date)
    if req.payment_date < slip["salary_date"]:
        raise HTTPException(400, "Salary payout cannot predate its payroll period")
    if money(req.amount) != req.amount:
        raise HTTPException(400, "Salary payment must use at most two decimal places")
    own = original["amount"] if counts(original) else 0   # a Rejected payout is already out of the slip's paid
    if money(req.amount) > money(slip.get("balance", 0) + own):
        raise HTTPException(400, f"Amount {req.amount} exceeds balance {money(slip.get('balance', 0) + own)}")
    bank_id = await payment_bank(user, req.payment_mode == "cash", req.bank_account_id)
    now = datetime.now(timezone.utc).isoformat()
    after_main = {**{k: v for k, v in main.items() if k not in UNCHECK}, "payment_date": req.payment_date, "amount": req.amount,
                  "bank_account_id": bank_id, "is_cash": req.payment_mode == "cash", "is_audit": req.payment_mode != "cash",
                  "checked_status": "unchecked", "correction_reason": reason or None, "updated_by": user["id"], "updated_at": now}
    from factory_cash import resync_cash
    after_main.update(await resync_cash(user, main, after_main))
    change = {"amount": req.amount, "payment_date": req.payment_date, "payment_mode": req.payment_mode, "bank_account_id": bank_id,
              "remarks": req.remarks, "checked_status": "unchecked", "correction_reason": reason or None,
              "revision": int(original.get("revision") or 1) + 1, "updated_by": user["id"], "updated_at": now}
    await db.salary_payments.update_one({"company_id": cid, "id": payment_id}, {"$set": change, "$unset": UNCHECK})
    await db.payments.update_one({"company_id": cid, "id": main["id"]}, {"$set": {k: v for k, v in after_main.items() if k != "id"}, "$unset": UNCHECK})
    paid = await db.salary_payments.aggregate([{"$match": counting({"company_id": cid, "slip_id": slip["id"]})},
        {"$group": {"_id": None, "amount": {"$sum": "$amount"}}}], maxTimeMS=10000).to_list(1)
    paid = money(paid[0]["amount"] if paid else 0)
    balance = money(slip["net_salary"] - paid)
    source = db.opening_balances if slip.get("source_opening_balance_id") else db.salary_slips
    await source.update_one({"company_id": cid, "id": slip["id"]}, {"$set": {"paid_amount": paid, "balance": balance,
        "payment_status": "paid" if balance == 0 else "partial" if paid else "unpaid", "updated_at": now}})
    await on_source_change(cid, "payments", main, after_main)
    await create_audit_log(cid, "salary_payment", payment_id, "update", user["id"], user.get("name", ""), original, {**original, **change})
    await create_audit_log(cid, "payment", main["id"], "update", user["id"], user.get("name", ""), main, after_main)
    return {"message": "Salary payout updated; it goes back to Checking", "payment": {**original, **change}, "new_balance": balance}
