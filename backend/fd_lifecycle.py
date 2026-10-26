"""FD principal is an asset; closure posts principal+actual interest to bank once."""
from datetime import datetime, timezone
import uuid

from fastapi import HTTPException

from deps import db, create_audit_log
from ledger_periods import validate_period
from payment_sources import payment_bank
from supplier_settlement import money
from transaction_queries import assert_site_access


async def close_deposit(fd_id, request, user):
    cid = user["company_id"]
    fd = await db.fd_master.find_one({"id": fd_id, "company_id": cid}, {"_id": 0})
    if not fd:
        raise HTTPException(404, "FD not found")
    assert_site_access(user, fd["site_id"])
    validate_period(fd["start_date"], request.close_date)
    await payment_bank(user, False, fd["bank_account_id"])
    if fd["status"] != "ACTIVE":
        raise HTTPException(409, "Only an active FD can be closed")
    if money(request.interest_earned) != request.interest_earned or money(request.amount_received) != request.amount_received:
        raise HTTPException(400, "Actual interest must use at most two decimal places")
    if await db.bg_master.find_one({"company_id": cid, "linked_fd_id": fd_id, "status": "ACTIVE"}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "Release active linked guarantees before closing this FD")
    now, cash_id = datetime.now(timezone.utc).isoformat(), str(uuid.uuid4())
    total = money(fd["principal_amount"] + request.interest_earned)
    if total != request.amount_received:
        raise HTTPException(409, "Amount received must equal principal plus actual interest; reconcile any principal loss before closing")
    income_site = fd["site_id"]
    if not request.interest_to_site:
        office = await db.sites.find_one({"company_id": cid, "is_office": True}, {"_id": 0, "id": 1})
        if not office:
            raise HTTPException(409, "Create the company office site before allocating interest to office")
        income_site = office["id"]
        assert_site_access(user, income_site)
    cash = {"id": cash_id, "company_id": cid, "fd_id": fd_id, "fd_number": fd["fd_number"],
        "site_id": fd["site_id"], "bank_account_id": fd["bank_account_id"], "movement_date": request.close_date,
        "movement_type": "closure", "principal_returned": fd["principal_amount"],
        "interest_received": request.interest_earned, "amount": total, "checked_status": "unchecked",
        "created_by": user["id"], "created_at": now}
    await db.fd_cash_movements.insert_one(dict(cash))
    update = {"status": "MATURED" if request.close_date >= fd["maturity_date"] else "BROKEN",
        "close_date": request.close_date, "interest_earned": request.interest_earned, "amount_received": total,
        "closed_by": user["id"], "updated_at": now, "closure_cash_id": cash_id, "maturity_received": total,
        "checked_status": "unchecked"}
    await db.fd_master.update_one({"id": fd_id, "company_id": cid}, {"$set": update,
        "$unset": {"checked_by": "", "checked_at": "", "opened_by": "", "first_opened_at": ""}})
    if request.interest_earned:
        await db.fd_income.insert_one({"id": str(uuid.uuid4()), "company_id": cid, "source": "fd_interest",
            "fd_id": fd_id, "fd_number": fd["fd_number"], "source_cash_movement_id": cash_id,
            "income_date": request.close_date, "site_id": income_site,
            "bank_account_id": fd["bank_account_id"], "amount": request.interest_earned,
            "category": "FD Interest", "purpose": f"FD {fd['fd_number']} closure interest",
            "checked_status": "unchecked", "created_by": user["id"], "created_at": now})
    await create_audit_log(cid, "fd", fd_id, "close", user["id"], user["name"], before_data=fd, after_data=update)
    return {"message": "FD closed and bank receipt recorded", "status": update["status"], "interest_received": request.interest_earned,
        "principal_returned": fd["principal_amount"], "cash_movement": cash}