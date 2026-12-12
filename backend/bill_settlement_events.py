"""Append-only release/contra and withholding cash events, with scoped source validation."""
from datetime import datetime, timezone
import uuid

from fastapi import HTTPException
from pydantic import BaseModel, Field, field_validator

from deps import db, create_audit_log
from bill_settlement_core import get_invoice, positions, allocation_timeline, retention_timeline
from ledger_periods import validate_period
from payment_sources import payment_bank
from supplier_settlement import money


class SettlementEvent(BaseModel):
    effective_date: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    reason: str = Field(min_length=5, max_length=500)

    @field_validator("amount")
    @classmethod
    def precise(cls, value):
        if money(value) != value:
            raise ValueError("Use at most two decimal places")
        return value

    @field_validator("effective_date")
    @classmethod
    def dated(cls, value):
        validate_period(None, value)
        return value


class RemittanceEvent(SettlementEvent):
    bank_account_id: str = Field(min_length=1)
    reference: str = Field(min_length=3, max_length=150)


async def reset_check(user, before, event, action):
    update = {"checked_status": "unchecked", "updated_by": user["id"], "updated_at": event["created_at"],
        "correction_reason": event["reason"], "revision": before.get("revision", 1) + 1}
    collection = db.opening_balances if before.get("source_opening_balance_id") else db.bills
    await collection.update_one({"company_id": user["company_id"], "id": before["id"]},
        {"$set": update, "$unset": {"checked_by": "", "checked_at": "", "first_opened_at": "", "opened_by": ""}})
    await create_audit_log(user["company_id"], "bill", before["id"], action, user["id"], user["name"],
        before_data=before, after_data={**update, "source_event_id": event["id"], "effective_date": event.get("effective_date", event.get("remittance_date")), "amount": event["amount"]})


async def record_release(user, bill_id, request, reversal_id=None):
    bill = await get_invoice(user, bill_id)
    if bill.get("settlement_contract_version") != 2:
        raise HTTPException(409, "Review and save the legacy invoice with its retention/withholding before releasing it")
    validate_period(bill["bill_date"], request.effective_date)
    position = (await positions(user["company_id"], [bill]))[bill_id]
    amount = request.amount
    if reversal_id:
        source = await db.bill_retention_events.find_one({"company_id": user["company_id"], "bill_id": bill_id, "id": reversal_id, "amount": {"$gt": 0}}, {"_id": 0})
        if not source:
            raise HTTPException(404, "Original retention release not found")
        if await db.bill_retention_events.find_one({"company_id": user["company_id"], "reverses_event_id": reversal_id}, {"_id": 0, "id": 1}):
            raise HTTPException(409, "Release already reversed")
        if amount != source["amount"]:
            raise HTTPException(409, "Reverse the original release amount; partial corrections need a new release afterwards")
        validate_period(source["effective_date"], request.effective_date)
        amount = -amount
    else:
        if bill.get("checked_status") != "checked":
            raise HTTPException(409, "Check the invoice before authorising retention release")
        if amount > position["retention_held"]:
            raise HTTPException(409, "Release exceeds the retained balance")
    await retention_timeline(user, bill, request.effective_date, amount)
    await allocation_timeline(user, [bill_id], [{"bill_id": bill_id, "date": request.effective_date, "delta": amount}])
    row = {**request.model_dump(), "id": str(uuid.uuid4()), "company_id": user["company_id"],
        "bill_id": bill_id, "bill_no": bill["bill_no"], "site_id": bill["site_id"], "party_id": bill["party_id"],
        "amount": amount, "event_type": "release_reversal" if reversal_id else "release",
        "reverses_event_id": reversal_id, "checked_status": "unchecked", "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat()}
    await db.bill_retention_events.insert_one(dict(row))
    await reset_check(user, bill, row, row["event_type"])
    return {"message": "Retention updated; invoice requires rechecking", "event": row}


def not_ahead(day):
    """Owner rule (plan 12 Dec, Phase 2): an Individual TDS deposit is money already paid to the Govt, so never dated after today (IST)."""
    from control_sources import today_ist
    if day > today_ist():
        raise HTTPException(400, "Individual TDS deposit ki tareekh aaj ke baad ki nahi ho sakti")


async def record_remittance(user, bill_id, request):
    bill = await get_invoice(user, bill_id)
    validate_period(None, request.effective_date)
    not_ahead(request.effective_date)
    if request.effective_date < bill["bill_date"]:
        raise HTTPException(400, "Individual TDS deposit date cannot be before the bill date")
    bank_id = await payment_bank(user, False, request.bank_account_id)
    position = (await positions(user["company_id"], [bill]))[bill_id]
    if request.amount > position["withholding_due"]:
        raise HTTPException(409, "Individual TDS deposit is more than the Individual TDS still to deposit on this bill")
    if bill.get("checked_status") != "checked":
        raise HTTPException(409, "This bill is waiting in Checking. Get it checked, then deposit its Individual TDS")
    if await db.bill_withholding_remittances.find_one({"company_id": user["company_id"],
        "bank_account_id": bank_id, "reference": request.reference.strip()}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This reference is already used for an Individual TDS deposit from this bank account")
    row = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "bill_id": bill_id,
        "bill_no": bill["bill_no"], "site_id": bill["site_id"], "party_id": bill["party_id"],
        "remittance_date": request.effective_date, "amount": request.amount, "bank_account_id": bank_id,
        "reference": request.reference.strip(), "reason": request.reason, "checked_status": "unchecked",
        "created_by": user["id"], "created_at": datetime.now(timezone.utc).isoformat()}
    await db.bill_withholding_remittances.insert_one(dict(row))
    # Owner rule 2026-12: the deposit is its own Checking entry (never dated after today); the checked bill stays checked.
    await create_audit_log(user["company_id"], "bill_withholding_remittances", row["id"], "create", user["id"], user["name"], after_data=row)
    await create_audit_log(user["company_id"], "bill", bill_id, "withholding_remittance", user["id"], user["name"],
        after_data={"source_event_id": row["id"], "effective_date": row["remittance_date"], "amount": row["amount"]})
    return {"message": "Individual TDS deposit saved; it goes to Checking on its own", "remittance": row}


CLEAR_CHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "open_count": "",
               "flagged_by": "", "flagged_by_name": "", "flagged_at": "", "flag_reason": "", "flag_kind": ""}


async def update_remittance(user, bill_id, remittance_id, request):
    """Edit of one Individual TDS deposit (date, amount, bank, reference): it goes back to Checking; the change is in its history."""
    from rejected_rule import counts
    bill = await get_invoice(user, bill_id)
    before = await db.bill_withholding_remittances.find_one({"company_id": user["company_id"], "bill_id": bill_id, "id": remittance_id}, {"_id": 0})
    if not before:
        raise HTTPException(404, "Individual TDS deposit not found")
    if before.get("status") == "cancelled":
        raise HTTPException(409, "Cancel hua Individual TDS deposit badla nahi jaata")
    validate_period(None, request.effective_date)
    not_ahead(request.effective_date)
    if request.effective_date < bill["bill_date"]:
        raise HTTPException(400, "Individual TDS deposit date cannot be before the bill date")
    bank_id = await payment_bank(user, False, request.bank_account_id)
    position = (await positions(user["company_id"], [bill]))[bill_id]
    room = position["withholding_due"] + (money(before["amount"]) if counts(before) else 0)
    if request.amount > room:
        raise HTTPException(409, "Individual TDS deposit is more than the Individual TDS still to deposit on this bill")
    if await db.bill_withholding_remittances.find_one({"company_id": user["company_id"], "bank_account_id": bank_id,
        "reference": request.reference.strip(), "id": {"$ne": remittance_id}}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This reference is already used for an Individual TDS deposit from this bank account")
    now = datetime.now(timezone.utc).isoformat()
    change = {"remittance_date": request.effective_date, "amount": request.amount, "bank_account_id": bank_id,
        "reference": request.reference.strip(), "reason": request.reason, "checked_status": "unchecked",
        "updated_by": user["id"], "updated_at": now, "revision": before.get("revision", 1) + 1}
    await db.bill_withholding_remittances.update_one({"company_id": user["company_id"], "id": remittance_id}, {"$set": change, "$unset": CLEAR_CHECK})
    await create_audit_log(user["company_id"], "bill_withholding_remittances", remittance_id, "update", user["id"], user["name"],
        before_data=before, after_data={**before, **change})
    return {"message": "Individual TDS deposit changed; it goes to Checking again", "remittance": {**before, **change}}


async def cancel_remittance(user, bill_id, remittance_id, reason):
    """Owner rule (plan 12 Dec, Phase 2): a deposit is cancelled with a reason, never deleted; it then counts nowhere (Rejected rule) and leaves
    Checking. One already given to the CA in a Tally file shows on the CA's Sudhaar (correction) list by itself, as a cancelled voucher."""
    from rejected_rule import REJECTED
    await get_invoice(user, bill_id)
    cid = user["company_id"]
    before = await db.bill_withholding_remittances.find_one({"company_id": cid, "bill_id": bill_id, "id": remittance_id}, {"_id": 0})
    if not before:
        raise HTTPException(404, "Individual TDS deposit not found")
    if before.get("status") == "cancelled":
        raise HTTPException(409, "Yeh Individual TDS deposit pehle hi cancel hai")
    now = datetime.now(timezone.utc).isoformat()
    change = {"status": "cancelled", "checked_status": REJECTED, "cancel_reason": reason, "cancelled_at": now, "cancelled_by": user["id"],
              "cancelled_by_name": user.get("name", ""), "updated_by": user["id"], "updated_at": now, "revision": before.get("revision", 1) + 1}
    done = await db.bill_withholding_remittances.update_one({"company_id": cid, "id": remittance_id, "status": {"$ne": "cancelled"}},
                                                            {"$set": change, "$unset": {"first_opened_at": "", "opened_by": "", "open_count": ""}})
    if not done.modified_count:
        raise HTTPException(409, "Yeh Individual TDS deposit pehle hi cancel hai")
    await create_audit_log(cid, "bill_withholding_remittances", remittance_id, "cancel", user["id"], user["name"], before_data=before, after_data={**before, **change})
    sent = await db.ca_tally_register.find_one({"company_id": cid, "entry_id": remittance_id, "state": {"$in": ["in_tally", "in_file"]}}, {"_id": 1})
    return {"message": "Individual TDS deposit cancel ho gaya; ab kisi total me nahi." + (" CA ko ja chuka tha: CA ki Sudhaar list me dikhega." if sent else ""),
            "remittance": {**before, **change}, "sent_to_ca": bool(sent)}
