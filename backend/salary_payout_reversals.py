"""Dated contra for a recorded salary payout: payable and cash restored once, payroll cost untouched."""
from datetime import date as Date, datetime, timezone
import uuid

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator
from pymongo.errors import DuplicateKeyError

from deps import db, create_audit_log, get_next_number
from financial_access import check
from materialized_changes import on_source_change
from payment_sources import salary_source
from supplier_settlement import money
from rejected_rule import counting
from payment_tds import contra_fields

CLEAR = ("_id", "checked_by", "checked_at", "first_opened_at", "opened_by", "status", "reversal_id", "reversal_finalized")


class SalaryPayoutReversal(BaseModel):
    reversal_date: str
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("reversal_date")
    @classmethod
    def valid_date(cls, value):
        return Date.fromisoformat(value).isoformat()


def contra(source, **fields):
    row = {k: v for k, v in source.items() if k not in CLEAR}
    row.update(fields, checked_status="unchecked")
    return row


async def reverse_salary_payout(payment_id, req, user):
    check(user, "salary_edit")
    cid = user["company_id"]
    original = await db.salary_payments.find_one({"company_id": cid, "id": payment_id}, {"_id": 0})
    if not original or money(original.get("amount", 0)) <= 0 or original.get("reverses_salary_payment_id"):
        raise HTTPException(409, "Select an original salary payout")
    if original.get("financial_contract_version") != 2:
        raise HTTPException(409, "Legacy salary payout created cash-basis expenses; reconcile it before reversal")
    slip, _, _ = await salary_source(user, original["slip_id"])
    existing = await db.salary_payments.find_one({"company_id": cid, "reverses_salary_payment_id": payment_id}, {"_id": 0})
    from salary_rejects import refuse_reverse
    refuse_reverse(original, existing)
    if existing:
        return {"message": "Salary payout already reversed", "reversal": existing}
    if req.reversal_date < original["payment_date"]:
        raise HTTPException(400, "Reversal cannot predate the original payout")
    main = await db.payments.find_one({"company_id": cid, "id": original.get("source_payment_id")}, {"_id": 0})
    if not main or money(main["amount"]) != money(original["amount"]):
        raise HTTPException(409, "Original salary cash posting is missing or inconsistent; source review required")
    now = datetime.now(timezone.utc).isoformat()
    salary_id, cash_id = str(uuid.uuid4()), str(uuid.uuid4())
    salary_row = contra(original, id=salary_id, pay_no=await get_next_number(cid, "salary_payment", "SPAY"),
        amount=-original["amount"], payment_date=req.reversal_date, reverses_salary_payment_id=payment_id,
        source_payment_id=cash_id, remarks=f"Reversal of {original.get('pay_no')}: {req.reason}",
        created_by=user["id"], created_at=now, updated_at=now)
    cash_row = contra(main, id=cash_id, payment_no=await get_next_number(cid, "payment", "REV"),
        amount=-main["amount"], payment_date=req.reversal_date, source_module="salary_payout_reversal",
        source_salary_payment_id=salary_id, source_payment_id=main["id"], reversal_of=main["id"],
        remarks=salary_row["remarks"], allocations=[], bill_references=[], attachments=[],
        created_by=user["id"], created_at=now, updated_at=now, **contra_fields(main))
    from factory_cash import prepare_cash, commit_cash
    cash_leg = await prepare_cash(user, cash_row)
    try:
        await db.salary_payments.insert_one(dict(salary_row))
    except DuplicateKeyError:
        raise HTTPException(409, "Salary payout already reversed") from None
    await db.payments.insert_one(dict(cash_row))
    await commit_cash(user, cash_leg)
    await db.salary_payments.update_one({"company_id": cid, "id": payment_id}, {"$set": {"status": "reversed", "reversal_id": salary_id, "updated_at": now}})
    await db.payments.update_one({"company_id": cid, "id": main["id"]}, {"$set": {"status": "reversed", "reversal_id": cash_id, "updated_at": now}})
    paid = await db.salary_payments.aggregate([{"$match": counting({"company_id": cid, "slip_id": slip["id"]})},
        {"$group": {"_id": None, "amount": {"$sum": "$amount"}}}], maxTimeMS=10000).to_list(1)
    paid = money(paid[0]["amount"] if paid else 0)
    balance = money(slip["net_salary"] - paid)
    source = db.opening_balances if slip.get("source_opening_balance_id") else db.salary_slips
    await source.update_one({"company_id": cid, "id": slip["id"]}, {"$set": {"paid_amount": paid, "balance": balance,
        "payment_status": "paid" if balance == 0 else "partial" if paid else "unpaid", "updated_at": now}})
    await on_source_change(cid, "payments", None, cash_row)
    for module, doc in (("salary_payment", salary_row), ("payment", cash_row)):
        await create_audit_log(cid, module, doc["id"], "reverse", user["id"], user["name"], before_data=original if module == "salary_payment" else main, after_data=doc)
    return {"message": "Salary payout reversed with dated contra entries; payable restored", "reversal": salary_row, "payment": cash_row}
