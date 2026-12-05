"""Advance asset + one cash source; refund/recovery are linked, not free-form settlement."""
from datetime import datetime, timezone
import uuid

from fastapi import HTTPException

from deps import db, create_audit_log, get_next_number
from financial_access import check
from material_movements import valid_site
from materialized_changes import on_source_change
from payment_sources import payment_bank
from supplier_settlement import money
from transaction_queries import assert_site_access


def stamp():
    return datetime.now(timezone.utc).isoformat()


async def advance_record(user, advance_id):
    row = await db.staff_advances.find_one({"company_id": user["company_id"], "id": advance_id}, {"_id": 0})
    if not row:
        raise HTTPException(404, "Advance not found")
    assert_site_access(user, row.get("site_id"))
    return row


async def create_advance(request, user):
    cid = user["company_id"]
    party = await db.parties.find_one({"company_id": cid, "id": request.staff_party_id, "party_type": "staff"}, {"_id": 0})
    if not party:
        raise HTTPException(400, "Select a staff party in this company")
    site_id = request.site_id or party.get("assigned_site_id")
    if not site_id:
        raise HTTPException(400, "Select the site responsible for this advance")
    site = await valid_site(user, site_id)
    bank = await payment_bank(user, request.is_cash, request.bank_account_id)
    now, advance_id, payment_id = stamp(), str(uuid.uuid4()), str(uuid.uuid4())
    advance = {**request.model_dump(), "id": advance_id, "company_id": cid,
        "site_id": site["id"], "site_name": site["name"], "bank_account_id": bank,
        "advance_no": await get_next_number(cid, "advance", "ADV"), "staff_name": party["name"],
        "financial_contract_version": 2, "source_payment_id": payment_id,
        "status": "outstanding", "settled_amount": 0, "remaining_amount": request.amount,
        "checked_status": "unchecked", "created_by": user["id"], "created_at": now, "updated_at": now}
    payment = {"id": payment_id, "company_id": cid, "payment_no": await get_next_number(cid, "payment", "PAY"),
        "payment_date": request.advance_date, "payment_type": "staff_advance", "party_type": "staff",
        "party_id": party["id"], "site_id": site["id"], "project_id": site.get("project_id"),
        "bank_account_id": bank, "is_cash": request.is_cash, "is_audit": not request.is_cash,
        "amount": request.amount, "reference_no": advance["advance_no"], "source_module": "staff_advance",
        "source_staff_advance_id": advance_id, "financial_contract_version": 2,
        "remarks": request.remarks or request.purpose, "allocations": [], "bill_references": [], "attachments": [],
        "checked_status": "unchecked", "created_by": user["id"], "created_at": now, "updated_at": now}
    from factory_cash import prepare_cash, commit_cash
    cash_leg = await prepare_cash(user, payment, wallet_id=request.pay_from_wallet_id)
    await db.staff_advances.insert_one(dict(advance))
    await db.payments.insert_one(dict(payment))
    await commit_cash(user, cash_leg)
    await on_source_change(cid, "payments", None, payment)
    for module, doc in [("staff_advance", advance), ("payment", payment)]:
        await create_audit_log(cid, module, doc["id"], "create", user["id"], user["name"], after_data=doc)
    return {"advance": advance, "payment": payment, "message": "Advance and payment recorded"}


async def record_settlement(user, advance, amount, effective_date, kind, *, slip_id=None, payment_id=None, remarks=""):
    if advance.get("financial_contract_version") != 2:
        raise HTTPException(409, "Legacy advance needs reviewed source reconciliation before settlement")
    if effective_date < advance["advance_date"]:
        raise HTTPException(400, "Settlement cannot predate the advance")
    remaining = money(advance["amount"] - advance.get("settled_amount", 0))
    if amount <= 0 or amount > remaining:
        raise HTTPException(409, f"Settlement exceeds remaining advance {remaining:.2f}")
    now = stamp()
    row = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "advance_id": advance["id"],
        "staff_party_id": advance["staff_party_id"], "site_id": advance["site_id"], "amount": amount,
        "settlement_date": effective_date, "settlement_type": kind, "salary_slip_id": slip_id,
        "source_payment_id": payment_id, "remarks": remarks, "checked_status": "unchecked",
        "created_by": user["id"], "created_at": now}
    await db.staff_advance_settlements.insert_one(dict(row))
    settled = money(advance.get("settled_amount", 0) + amount)
    update = {"settled_amount": settled, "remaining_amount": money(advance["amount"] - settled),
        "status": "settled" if settled == advance["amount"] else "partially_settled",
        "checked_status": "unchecked", "updated_at": now}
    await db.staff_advances.update_one({"company_id": user["company_id"], "id": advance["id"]},
        {"$set": update, "$unset": {"checked_at": "", "checked_by": "", "first_opened_at": "", "opened_by": ""}})
    await create_audit_log(user["company_id"], "staff_advance", advance["id"], kind, user["id"], user["name"],
        before_data=advance, after_data={**update, "settlement_id": row["id"], "salary_slip_id": slip_id, "source_payment_id": payment_id})
    return row


async def settle_advance(request, advance_id, user):
    advance = await advance_record(user, advance_id)
    from advance_rejects import refuse
    refuse(advance)
    if request.settlement_type == "salary_recovery":
        check(user, "salary_edit")
        from payroll_recoveries import add_recovery_to_slip
        return await add_recovery_to_slip(user, advance, request)
    if request.salary_slip_id:
        raise HTTPException(400, "A refund cannot also recover salary")
    cash = request.settlement_type == "cash_refund"
    bank = await payment_bank(user, cash, request.bank_account_id)
    payment_id, now = str(uuid.uuid4()), stamp()
    settlement = await record_settlement(user, advance, request.amount, request.settlement_date,
        request.settlement_type, payment_id=payment_id, remarks=request.remarks)
    source = await db.payments.find_one({"id": advance.get("source_payment_id"), "company_id": user["company_id"]}, {"_id": 0})
    if not source and advance.get("source_opening_balance_id"):
        source = {"id": None, "company_id": user["company_id"], "party_id": advance["staff_party_id"],
            "party_type": "staff", "site_id": advance["site_id"], "payment_type": "staff_advance",
            "source_staff_advance_id": advance["id"], "source_opening_balance_id": advance["source_opening_balance_id"],
            "financial_contract_version": 2, "allocations": [], "bill_references": []}
    if not source:
        raise HTTPException(409, "Original advance payment is missing; reconciliation required")
    # Signed cash contra uses the same authoritative payment collection. Not income.
    payment = {**source, "id": payment_id, "payment_no": await get_next_number(user["company_id"], "payment", "REF"),
        "payment_date": request.settlement_date, "amount": -request.amount, "bank_account_id": bank,
        "is_cash": cash, "is_audit": not cash, "source_module": "staff_advance_refund",
        "source_payment_id": source["id"], "source_advance_settlement_id": settlement["id"],
        "remarks": request.remarks, "attachments": [], "checked_status": "unchecked",
        "created_by": user["id"], "created_at": now, "updated_at": now}
    for key in ("checked_by", "checked_at", "first_opened_at", "opened_by", "status", "reversal_id", "cash_wallet_id", "cash_wallet_entry_id"):
        payment.pop(key, None)
    await db.payments.insert_one(dict(payment))
    await on_source_change(user["company_id"], "payments", None, payment)
    await create_audit_log(user["company_id"], "payment", payment_id, "create", user["id"], user["name"], after_data=payment)
    return {"message": "Advance refund recorded", "settlement": settlement, "payment": payment}