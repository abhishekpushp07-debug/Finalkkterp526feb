"""One screen, native settlement commands; no separate competing money ledger."""
from datetime import date, datetime
from zoneinfo import ZoneInfo
from typing import Literal
from fastapi import HTTPException
from pydantic import BaseModel, Field
from deps import db
from opening_adapters import supplier_document
from opening_sources import resolve


class OpeningSettlementRequest(BaseModel):
    action: Literal["release", "pay", "remit", "refund"]
    date: date
    amount: float = Field(gt=0, allow_inf_nan=False)
    bank_account_id: str | None = None
    reference: str = Field(min_length=3, max_length=150)
    reason: str = Field(min_length=5, max_length=500)


def require_action(user, permission):
    if not (user.get("is_super_admin") or user.get("is_owner") or permission in user.get("permission_keys", [])):
        raise HTTPException(403, f"Original source permission required: {permission}")


async def position(entry, user, cutoff=None):
    when = cutoff or datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()   # 1F.1 India date
    if entry["status"] != "posted" or when < entry["effective_date"] or entry.get("checked_status") == "rejected":
        return {"effective": False, "remaining": 0}
    if entry["kind"].startswith("supplier_"):
        from bill_settlement_core import positions
        return (await positions(user["company_id"], [supplier_document(entry)], when))[entry["id"]]
    if entry["kind"] == "salary_arrears":
        from financial_report_common import complete
        from rejected_rule import counting
        payments = await complete("salary_payments", counting({"company_id": user["company_id"], "slip_id": entry["id"], "payment_date": {"$lte": when}}))
        return {"remaining": round(entry["amount"] - sum(p["amount"] for p in payments), 2), "cash_paid": round(sum(p["amount"] for p in payments), 2), "new_salary_cost": 0}
    if entry["kind"].startswith("loan_interest_"):
        from loan_positions import loan_position
        loan, _ = await resolve(user, entry)
        return (await loan_position(loan, when))["stats"]
    return {"remaining": entry["amount"]}


async def settle(entry, req, user):
    from opening_rejects import refuse_rejected
    refuse_rejected(entry)
    kind, when = entry["kind"], req.date.isoformat()
    if entry["status"] != "posted" or when < entry["effective_date"]:
        raise HTTPException(409, "Settlement requires a posted opening effective on that date")
    if round(req.amount, 2) != req.amount:
        raise HTTPException(422, "Use at most two decimal places")
    if req.action != "release" and not req.bank_account_id:
        raise HTTPException(400, "Choose the bank account for this real cash movement")
    if req.bank_account_id and not await db.bank_accounts.find_one({"company_id": user["company_id"], "id": req.bank_account_id, "status": "active"}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "Choose an active bank account in this company")
    if kind == "supplier_retention" and req.action == "release":
        require_action(user, "operations.supplier_settlements.create")
        from bill_settlement_events import SettlementEvent, record_release
        return await record_release(user, entry["id"], SettlementEvent(amount=req.amount, effective_date=when, reason=req.reason))
    if kind == "supplier_tax" and req.action == "remit":
        require_action(user, "operations.supplier_settlements.create")
        from bill_settlement_events import RemittanceEvent, record_remittance
        return await record_remittance(user, entry["id"], RemittanceEvent(amount=req.amount, effective_date=when,
            bank_account_id=req.bank_account_id, reference=req.reference, reason=req.reason))
    if kind == "supplier_retention" and req.action == "pay":
        require_action(user, "finance.payment.create")
        from routers.transactions import PaymentRequest, create_payment
        from supplier_settlement import PaymentAllocation
        from opening_payment_type import trade_payment_type
        source, _ = await resolve(user, entry)
        payment_type = await trade_payment_type(user["company_id"], source["party_type"])
        return await create_payment(PaymentRequest(payment_date=when, payment_type=payment_type, site_id=entry["site_id"],
            party_id=entry["entity_id"], party_type=source["party_type"], amount=req.amount, bank_account_id=req.bank_account_id,
            reference_no=req.reference, remarks=req.reason, allocations=[PaymentAllocation(bill_id=entry["id"], amount=req.amount, allocation_date=when)]), user)
    if kind == "salary_arrears" and req.action == "pay":
        require_action(user, "finance.salary.create")
        from routers.salary_v2 import SalaryPaymentRequest, create_salary_payment
        return await create_salary_payment(SalaryPaymentRequest(slip_id=entry["id"], amount=req.amount, payment_date=when,
            bank_account_id=req.bank_account_id, remarks=req.reference + " · " + req.reason), user)
    if kind.startswith("loan_interest_"):
        require_action(user, "finance.loan.create")
        loan, _ = await resolve(user, entry)
        from loan_commands import pay_loan, refund_interest
        from loan_models import PayReq, RefundReq
        if kind == "loan_interest_due" and req.action == "pay":
            return await pay_loan(loan, PayReq(date=when, amount_total=req.amount, allocation_principal=0, allocation_interest=req.amount,
                linked_schedule_id=entry["id"], bank_account_id=req.bank_account_id, remarks=req.reference + " · " + req.reason), user)
        if kind == "loan_interest_credit" and req.action == "refund":
            return await refund_interest(loan, RefundReq(date=when, amount=req.amount, reason=req.reason, bank_account_id=req.bank_account_id), user)
    raise HTTPException(400, "This action does not match the opening balance")