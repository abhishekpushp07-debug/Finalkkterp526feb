"""Append-only funded deposit release, loss and reversal; record-only is noncash."""
from datetime import datetime, timezone
from types import SimpleNamespace
import uuid
from fastapi import HTTPException
from deps import db, create_audit_log
from ledger_periods import validate_period
from payment_sources import payment_bank
from supplier_settlement import money
from transaction_queries import assert_site_access
from deposit_positions import deposit_position, lien_total
from source_corrections import recheck_update, dated


async def deposit_record(fd_id, user):
    fd = await db.fd_master.find_one({"id": fd_id, "company_id": user["company_id"]}, {"_id": 0})
    if not fd:
        raise HTTPException(404, "FD not found")
    assert_site_access(user, fd["site_id"])
    return fd


async def post_movement(fd, user, when, principal, interest, loss, reason, income_site=None, reverses=None):
    now, cash_id = datetime.now(timezone.utc).isoformat(), str(uuid.uuid4())
    cash = {"id": cash_id, "company_id": fd["company_id"], "fd_id": fd["id"], "fd_number": fd["fd_number"],
        "site_id": fd["site_id"], "bank_account_id": fd["bank_account_id"], "movement_date": when,
        "movement_type": "release_reversal" if reverses else "closure" if principal == fd.get("principal_remaining", fd["principal_amount"]) else "release", "principal_returned": principal,
        "interest_received": interest, "principal_loss": loss, "amount": money(principal + interest - loss),
        "reverses_movement_id": reverses, "reason": reason, "income_site_id": income_site or fd["site_id"],
        "checked_status": "unchecked", "created_by": user["id"], "created_at": now}
    await db.fd_cash_movements.insert_one(dict(cash))
    if interest:
        await db.fd_income.insert_one({"id": str(uuid.uuid4()), "company_id": fd["company_id"], "source": "fd_interest",
            "fd_id": fd["id"], "fd_number": fd["fd_number"], "source_cash_movement_id": cash_id,
            "income_date": when, "site_id": cash["income_site_id"], "bank_account_id": fd["bank_account_id"],
            "amount": interest, "category": "FD Interest", "purpose": reason, "checked_status": "unchecked",
            "created_by": user["id"], "created_at": now})
    position = await deposit_position(fd)
    remaining = position["principal_remaining"]
    update = {"principal_remaining": remaining, "amount_received": position["cash_received"],
        "interest_earned": position["interest_received"], "principal_loss": position["principal_loss"],
        "status": "ACTIVE" if remaining else "MATURED" if when >= fd["maturity_date"] else "BROKEN",
        "close_date": when if not remaining else None, "closure_cash_id": cash_id if not remaining else None,
        "maturity_received": position["cash_received"] if not remaining else 0}
    await db.fd_master.update_one({"company_id": fd["company_id"], "id": fd["id"]}, recheck_update(update))
    await create_audit_log(fd["company_id"], "fd", fd["id"], cash["movement_type"], user["id"], user["name"], before_data=fd, after_data=cash)
    return {"message": "Deposit movement recorded; checking required again", "status": update["status"],
            "interest_received": interest, "principal_returned": principal, "cash_movement": cash}


async def release_deposit(fd, request, user, *, income_site=None):
    from fdbg_rejects import refuse_rejected
    refuse_rejected(fd)
    position = await deposit_position(fd)
    when = dated(request, max([fd["start_date"], *[e["effective_date"] for e in fd.get("opening_events", [])], *[r["movement_date"] for r in position["movements"]]]))
    if fd["status"] != "ACTIVE" or fd.get("funding_basis") == "record_only":
        raise HTTPException(409, "Cash release requires an active funded deposit, not a record-only entry")
    principal = request.amount
    if not principal or principal > position["principal_remaining"] or request.principal_loss > principal:
        raise HTTPException(409, "Release/loss exceeds remaining principal")
    if money(position["principal_remaining"] - principal) < await lien_total(fd):
        raise HTTPException(409, "Release active linked guarantees / collateral before releasing this principal")
    await payment_bank(user, False, fd["bank_account_id"])
    return await post_movement(fd, user, when, principal, request.interest, request.principal_loss, request.reason, income_site)


async def reverse_release(fd, request, user):
    position = await deposit_position(fd)
    rows = position["movements"]
    when = dated(request, max([fd["start_date"], *[r["movement_date"] for r in rows]]))
    reversed_ids = {r.get("reverses_movement_id") for r in rows}
    active = [r for r in rows if not r.get("reverses_movement_id") and r["id"] not in reversed_ids]
    if not active or active[-1]["id"] != request.target_id:
        raise HTTPException(409, "Reverse the latest unreversed release first")
    original = active[-1]
    if original.get("interest_received") and not original.get("income_site_id"):
        income = await db.fd_income.find_one({"company_id": fd["company_id"], "source_cash_movement_id": original["id"]}, {"_id": 0, "site_id": 1})
        if not income:
            raise HTTPException(409, "Original interest posting missing; source reconciliation required")
        original["income_site_id"] = income["site_id"]
    assert_site_access(user, original.get("income_site_id", fd["site_id"]))
    await payment_bank(user, False, fd["bank_account_id"])
    return await post_movement(fd, user, when, -original["principal_returned"], -original["interest_received"],
        -original.get("principal_loss", 0), request.reason, original.get("income_site_id"), original["id"])


async def close_deposit(fd_id, request, user):
    fd = await deposit_record(fd_id, user)
    from fdbg_rejects import refuse_rejected
    refuse_rejected(fd)
    validate_period(fd["start_date"], request.close_date)
    if any(money(v) != v for v in (request.amount_received, request.interest_earned, request.principal_loss)):
        raise HTTPException(400, "Amounts must use at most two decimal places")
    if fd.get("funding_basis") == "record_only":
        if request.amount_received or request.interest_earned or request.principal_loss:
            raise HTTPException(409, "Record-only closure cannot create cash, interest or loss")
        if fd["status"] != "ACTIVE" or await lien_total(fd):
            raise HTTPException(409, "Release active linked guarantees before closing this record")
        await db.fd_master.update_one({"company_id": fd["company_id"], "id": fd_id}, recheck_update({"status": "CLOSED", "close_date": request.close_date, "principal_remaining": 0}))
        return {"message": "Record-only deposit closed without financial posting", "status": "CLOSED"}
    position = await deposit_position(fd)
    total = money(position["principal_remaining"] + request.interest_earned - request.principal_loss)
    if request.amount_received != total:
        raise HTTPException(409, "Amount received must equal remaining principal plus actual interest minus explicit principal loss")
    income_site = fd["site_id"]
    if not request.interest_to_site:
        office = await db.sites.find_one({"company_id": fd["company_id"], "is_office": True}, {"_id": 0, "id": 1})
        if not office:
            raise HTTPException(409, "Office site required for Office interest allocation")
        income_site = office["id"]
        assert_site_access(user, income_site)
    from datetime import date
    req = SimpleNamespace(date=date.fromisoformat(request.close_date), amount=position["principal_remaining"],
        interest=request.interest_earned, principal_loss=request.principal_loss, reason=request.reason or "FD closure")
    return await release_deposit(fd, req, user, income_site=income_site)