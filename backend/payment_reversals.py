"""Auditable, idempotent reversal for an unallocated manual payment."""
from datetime import date as Date, datetime, timezone
import uuid

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator
from pymongo.errors import DuplicateKeyError

from deps import db, get_next_number, create_audit_log
from transaction_queries import assert_site_access
from payment_rejects import guard_reverse


class PaymentReversalRequest(BaseModel):
    reversal_date: str
    reason: str = Field(min_length=5)

    @field_validator("reversal_date")
    @classmethod
    def valid_date(cls, value):
        return Date.fromisoformat(value).isoformat()


async def finalize_reversal(original, reversal, user, reason):
    if reversal.get("reversal_finalized"):
        return reversal
    await db.payments.update_one({"id": original["id"], "company_id": user["company_id"]},
        {"$set": {"status": "reversed", "reversal_id": reversal["id"], "updated_at": reversal["updated_at"]}})
    # Rebuild from sources rather than applying an increment twice after a retry.
    from materialization import rebuild_day
    await rebuild_day(user["company_id"], reversal["payment_date"])
    audit = await db.audit_logs.find_one({"company_id": user["company_id"], "module": "payment",
                                          "entity_id": original["id"], "action": "reverse"}, {"_id": 0, "id": 1})
    if not audit:
        await create_audit_log(user["company_id"], "payment", original["id"], "reverse", user["id"], user["name"],
                               original, {"reversal_id": reversal["id"], "amount": reversal["amount"], "reason": reason})
    await db.payments.update_one({"id": reversal["id"], "company_id": user["company_id"]}, {"$set": {"reversal_finalized": True}})
    return {**reversal, "reversal_finalized": True}


async def reverse_payment(payment_id, request, user):
    key = {"company_id": user["company_id"], "source_module": "payment_reversal", "source_payment_id": payment_id}
    original = await db.payments.find_one({"id": payment_id, "company_id": user["company_id"]}, {"_id": 0})
    if not original:
        raise HTTPException(404, "Payment not found")
    assert_site_access(user, original["site_id"])
    existing = await db.payments.find_one(key, {"_id": 0})
    guard_reverse(original, existing)
    if existing:
        existing = await finalize_reversal(original, existing, user, request.reason)
        return {"message": "Payment already reversed", "reversal": existing}
    if original.get("source_module") or original.get("salary_slip_id"):
        raise HTTPException(400, "Linked/module payments must be corrected in their originating workflow")
    if original.get("amount", 0) <= 0 or request.reversal_date < original["payment_date"]:
        raise HTTPException(400, "Invalid reversal amount/date")
    from deposit_refunds import guard_refunds
    await guard_refunds(user["company_id"], original["id"])
    now = datetime.now(timezone.utc).isoformat()
    reversal = {**original, **key, "id": str(uuid.uuid4()),
                "payment_no": await get_next_number(user["company_id"], "payment", "REV"),
                "payment_date": request.reversal_date, "amount": -original["amount"],
                "payment_type": original["payment_type"], "checked_status": "unchecked",
                "remarks": f"Reversal of {original['payment_no']}: {request.reason}",
                "created_by": user["id"], "updated_by": user["id"], "created_at": now, "updated_at": now}
    reversal["allocations"] = []
    reversal["bill_references"] = []
    from payment_tds import contra_fields
    reversal.update(contra_fields(original))   # Payment + TDS: both parts turn round
    for field in ("first_opened_at", "opened_by", "checked_by", "checked_at", "status", "reversal_id"):
        reversal.pop(field, None)
    from factory_cash import prepare_cash, commit_cash
    cash_leg = await prepare_cash(user, reversal)
    try:
        await db.payments.insert_one(dict(reversal))
    except DuplicateKeyError:
        existing = await db.payments.find_one(key, {"_id": 0})
        if not existing:
            raise
        existing = await finalize_reversal(original, existing, user, request.reason)
        return {"message": "Payment already reversed", "reversal": existing}
    await commit_cash(user, cash_leg)
    reversal = await finalize_reversal(original, reversal, user, request.reason)
    return {"message": "Payment reversed with an auditable contra entry", "reversal": reversal}