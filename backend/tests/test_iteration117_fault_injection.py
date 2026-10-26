"""Iteration117: fault-injection rollback and idempotency checks for staff advance + FD closure."""

from __future__ import annotations

import uuid

import pytest
from fastapi import HTTPException

from business_commands.context import request_context
from business_commands.service import command_handler
from deps import raw_db
from fd_lifecycle import close_deposit
from routers.fd_bg import FDClose
from staff_advance_models import AdvanceCreate
from staff_advance_service import create_advance


pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _invoke(handler, *, user: dict, method: str, path: str, key: str, **kwargs):
    token = request_context.set({"method": method, "path": path, "key": key})
    try:
        return await handler(user=user, **kwargs)
    finally:
        request_context.reset(token)


async def _seed_core_docs(company_id: str, marker: str):
    site_id = f"site-{uuid.uuid4().hex[:8]}"
    bank_id = f"bank-{uuid.uuid4().hex[:8]}"
    party_id = f"party-{uuid.uuid4().hex[:8]}"
    user_id = f"user-{uuid.uuid4().hex[:8]}"
    await raw_db.sites.insert_one({
        "id": site_id,
        "company_id": company_id,
        "name": f"{marker}-Site",
        "status": "active",
        "is_office": False,
    })
    await raw_db.bank_accounts.insert_one({
        "id": bank_id,
        "company_id": company_id,
        "bank_name": f"{marker}-Bank",
        "account_name": "Ops",
        "account_no": "117000001",
    })
    await raw_db.parties.insert_one({
        "id": party_id,
        "company_id": company_id,
        "name": f"{marker}-Staff",
        "party_type": "staff",
        "opening_balance": 0,
        "opening_balance_type": "cr",
    })
    # In-process request actor only. No authentication account or user DB write.
    return {"site_id": site_id, "bank_id": bank_id, "party_id": party_id, "user_id": user_id}


async def _cleanup_company(company_id: str, marker: str):
    await raw_db.staff_advances.delete_many({"company_id": company_id})
    await raw_db.staff_advance_settlements.delete_many({"company_id": company_id})
    await raw_db.payments.delete_many({"company_id": company_id})
    await raw_db.audit_logs.delete_many({"company_id": company_id})
    await raw_db.fd_master.delete_many({"company_id": company_id})
    await raw_db.fd_cash_movements.delete_many({"company_id": company_id})
    await raw_db.fd_income.delete_many({"company_id": company_id})
    await raw_db.bg_master.delete_many({"company_id": company_id})
    await raw_db.number_series.delete_many({"company_id": company_id})
    await raw_db.business_commands.delete_many({"company_id": company_id})
    await raw_db.business_locks.delete_many({"_id": company_id})
    await raw_db.business_read_versions.delete_many({"_id": company_id})
    await raw_db.sites.delete_many({"company_id": company_id, "name": {"$regex": marker}})
    await raw_db.bank_accounts.delete_many({"company_id": company_id, "bank_name": {"$regex": marker}})
    await raw_db.parties.delete_many({"company_id": company_id, "name": {"$regex": marker}})


async def test_staff_advance_fault_rolls_back_partial_writes(monkeypatch):
    company_id = f"T117-SA-{uuid.uuid4().hex[:8]}"
    marker = f"iter117-sa-{uuid.uuid4().hex[:6]}"
    core = await _seed_core_docs(company_id, marker)
    user = {"id": core["user_id"], "company_id": company_id, "name": "Iter117", "is_owner": True, "is_admin": True}

    await raw_db.number_series.insert_many([
        {"company_id": company_id, "series_type": "advance", "financial_year": "2025-26", "current_number": 7},
        {"company_id": company_id, "series_type": "payment", "financial_year": "2025-26", "current_number": 11},
    ])

    async def mocked_source_change(*_args, **_kwargs):
        raise HTTPException(409, "MOCKED fault after advance/payment insert")

    monkeypatch.setattr("staff_advance_service.on_source_change", mocked_source_change)

    req = AdvanceCreate(
        advance_date="2026-03-15",
        staff_party_id=core["party_id"],
        site_id=core["site_id"],
        amount=40,
        is_cash=False,
        bank_account_id=core["bank_id"],
        remarks=f"{marker}-advance",
    )

    handler = command_handler(lambda user, request: create_advance(request, user), raw_db)
    with pytest.raises(HTTPException) as err:
        await _invoke(
            handler,
            user=user,
            method="POST",
            path="/api/staff-advances",
            key=f"{marker}-k1",
            request=req,
        )
    assert err.value.status_code == 409

    assert await raw_db.staff_advances.count_documents({"company_id": company_id}) == 0
    assert await raw_db.payments.count_documents({"company_id": company_id, "payment_type": "staff_advance"}) == 0
    assert await raw_db.audit_logs.count_documents({"company_id": company_id}) == 0

    series_adv = await raw_db.number_series.find_one(
        {"company_id": company_id, "series_type": "advance", "financial_year": "2025-26"},
        {"_id": 0, "current_number": 1},
    )
    series_pay = await raw_db.number_series.find_one(
        {"company_id": company_id, "series_type": "payment", "financial_year": "2025-26"},
        {"_id": 0, "current_number": 1},
    )
    assert series_adv and series_adv["current_number"] == 7
    assert series_pay and series_pay["current_number"] == 11

    command = await raw_db.business_commands.find_one({"company_id": company_id}, {"_id": 0, "state": 1})
    assert command and command["state"] == "rolled_back"
    assert await raw_db.business_locks.find_one({"_id": company_id}) is None

    await _cleanup_company(company_id, marker)


async def test_fd_close_fault_rolls_back_cash_income_and_status(monkeypatch):
    company_id = f"T117-FD-{uuid.uuid4().hex[:8]}"
    marker = f"iter117-fd-{uuid.uuid4().hex[:6]}"
    core = await _seed_core_docs(company_id, marker)
    user = {
        "id": core["user_id"],
        "company_id": company_id,
        "name": "Iter117",
        "is_owner": True,
        "is_admin": True,
        "permissions": ["fd_manage", "fd_view", "bg_manage", "bg_view"],
    }

    fd_id = f"fd-{uuid.uuid4().hex[:10]}"
    await raw_db.fd_master.insert_one({
        "id": fd_id,
        "company_id": company_id,
        "site_id": core["site_id"],
        "bank_account_id": core["bank_id"],
        "fd_number": f"{marker}-FD-1",
        "principal_amount": 200,
        "start_date": "2026-03-01",
        "maturity_date": "2026-12-31",
        "status": "ACTIVE",
    })

    async def mocked_audit(*_args, **_kwargs):
        raise HTTPException(503, "MOCKED audit sink failure")

    monkeypatch.setattr("fd_lifecycle.create_audit_log", mocked_audit)

    req = FDClose(amount_received=210, interest_earned=10, close_date="2026-04-10", interest_to_site=True)
    handler = command_handler(lambda user, request: close_deposit(fd_id, request, user), raw_db)

    with pytest.raises(HTTPException) as err:
        await _invoke(
            handler,
            user=user,
            method="POST",
            path=f"/api/fd-bg/fd/{fd_id}/close",
            key=f"{marker}-k1",
            request=req,
        )
    assert err.value.status_code == 503

    fd_after = await raw_db.fd_master.find_one({"id": fd_id, "company_id": company_id}, {"_id": 0, "status": 1})
    assert fd_after and fd_after["status"] == "ACTIVE"
    assert await raw_db.fd_cash_movements.count_documents({"company_id": company_id, "fd_id": fd_id}) == 0
    assert await raw_db.fd_income.count_documents({"company_id": company_id, "fd_id": fd_id}) == 0

    command = await raw_db.business_commands.find_one({"company_id": company_id}, {"_id": 0, "state": 1})
    assert command and command["state"] == "rolled_back"
    assert await raw_db.business_locks.find_one({"_id": company_id}) is None

    await _cleanup_company(company_id, marker)


async def test_fd_active_bg_guard_blocks_closure_without_side_effects():
    company_id = f"T117-GUARD-{uuid.uuid4().hex[:8]}"
    marker = f"iter117-guard-{uuid.uuid4().hex[:6]}"
    core = await _seed_core_docs(company_id, marker)
    user = {
        "id": core["user_id"],
        "company_id": company_id,
        "name": "Iter117",
        "is_owner": True,
        "is_admin": True,
        "permissions": ["fd_manage", "fd_view", "bg_manage", "bg_view"],
    }

    fd_id = f"fd-{uuid.uuid4().hex[:10]}"
    await raw_db.fd_master.insert_one({
        "id": fd_id,
        "company_id": company_id,
        "site_id": core["site_id"],
        "bank_account_id": core["bank_id"],
        "fd_number": f"{marker}-FD-2",
        "principal_amount": 500,
        "start_date": "2026-03-01",
        "maturity_date": "2026-12-31",
        "status": "ACTIVE",
    })
    await raw_db.bg_master.insert_one({
        "id": f"bg-{uuid.uuid4().hex[:10]}",
        "company_id": company_id,
        "site_id": core["site_id"],
        "bank_account_id": core["bank_id"],
        "bg_number": f"{marker}-BG-1",
        "linked_fd_id": fd_id,
        "status": "ACTIVE",
    })

    with pytest.raises(HTTPException) as err:
        await close_deposit(fd_id, FDClose(amount_received=525, interest_earned=25, close_date="2026-05-01", interest_to_site=True), user)
    assert err.value.status_code == 409
    assert "Release active linked guarantees" in str(err.value.detail)

    fd_after = await raw_db.fd_master.find_one({"id": fd_id, "company_id": company_id}, {"_id": 0, "status": 1})
    assert fd_after and fd_after["status"] == "ACTIVE"
    assert await raw_db.fd_cash_movements.count_documents({"company_id": company_id, "fd_id": fd_id}) == 0
    assert await raw_db.fd_income.count_documents({"company_id": company_id, "fd_id": fd_id}) == 0

    await _cleanup_company(company_id, marker)


async def test_fd_close_idempotency_replay_and_payload_conflict():
    company_id = f"T117-IDEM-{uuid.uuid4().hex[:8]}"
    marker = f"iter117-idem-{uuid.uuid4().hex[:6]}"
    core = await _seed_core_docs(company_id, marker)
    user = {
        "id": core["user_id"],
        "company_id": company_id,
        "name": "Iter117",
        "is_owner": True,
        "is_admin": True,
        "permissions": ["fd_manage", "fd_view", "bg_manage", "bg_view"],
    }

    fd_id = f"fd-{uuid.uuid4().hex[:10]}"
    await raw_db.fd_master.insert_one({
        "id": fd_id,
        "company_id": company_id,
        "site_id": core["site_id"],
        "bank_account_id": core["bank_id"],
        "fd_number": f"{marker}-FD-3",
        "principal_amount": 100,
        "start_date": "2026-03-01",
        "maturity_date": "2026-12-31",
        "status": "ACTIVE",
    })

    handler = command_handler(lambda user, request: close_deposit(fd_id, request, user), raw_db)
    key = f"{marker}-same-key"
    req_ok = FDClose(amount_received=104, interest_earned=4, close_date="2026-05-05", interest_to_site=True)
    first = await _invoke(handler, user=user, method="POST", path=f"/api/fd-bg/fd/{fd_id}/close", key=key, request=req_ok)
    second = await _invoke(handler, user=user, method="POST", path=f"/api/fd-bg/fd/{fd_id}/close", key=key, request=req_ok)
    assert first == second

    with pytest.raises(HTTPException) as err:
        await _invoke(
            handler,
            user=user,
            method="POST",
            path=f"/api/fd-bg/fd/{fd_id}/close",
            key=key,
            request=FDClose(amount_received=105, interest_earned=5, close_date="2026-05-05", interest_to_site=True),
        )
    assert err.value.status_code == 409

    assert await raw_db.fd_cash_movements.count_documents({"company_id": company_id, "fd_id": fd_id}) == 1
    assert await raw_db.fd_income.count_documents({"company_id": company_id, "fd_id": fd_id}) == 1

    await _cleanup_company(company_id, marker)
