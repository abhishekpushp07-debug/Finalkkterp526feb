"""Iteration122: loan contract v2 public story (PHAUD122) + isolated command-journal guards."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path

import pytest
import requests
from dotenv import dotenv_values
from fastapi import HTTPException

from auth_session_helper import login_session
from business_commands.context import request_context
from business_commands.service import command_handler
from deps import raw_db
from loan_interest_cost import accrued_loan_cost
from loan_models import PayReq
from routers.loans import add_payment


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST = Path("/app/test_reports/phaud122_manifest.json")
WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"


def _req(sess: requests.Session, method: str, path: str, expected=200, **kwargs) -> requests.Response:
    res = sess.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert res.status_code in allowed, f"{method} {path} -> {res.status_code}, expected={allowed}, body={res.text[:800]}"
    return res


def _save_manifest(payload: dict) -> None:
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def _load_manifest() -> dict:
    assert MANIFEST.exists(), "Missing /app/test_reports/phaud122_manifest.json"
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _company_id_xx0000() -> str:
    cfg = dotenv_values("/app/backend/.env")
    import pymongo

    db = pymongo.MongoClient(cfg["MONGO_URL"])[cfg["DB_NAME"]]
    row = db.companies.find_one({"code": "XX0000"}, {"_id": 0, "id": 1})
    assert row and row.get("id"), "XX0000 company missing"
    return row["id"]


def _setup_public_story_once() -> dict:
    owner = login_session("XX0000", "1")

    sites = _req(owner, "GET", "/api/sites", 200, params={"limit": 200}).json().get("sites", [])
    active_sites = [s for s in sites if (s.get("status") or "active") == "active"]
    assert active_sites, "No active site available in XX0000"
    site_id = active_sites[0]["id"]

    # Module: lender/bank master discovery with deterministic story identity.
    parties = _req(owner, "GET", "/api/parties", 200).json().get("parties", [])
    lender = next((p for p in parties if p.get("name") == "PHAUD122 Lender" and p.get("party_type") == "lender"), None)
    if not lender:
        lender = _req(owner, "POST", "/api/parties", (200, 201), json={
            "party_type": "lender",
            "name": "PHAUD122 Lender",
            "code": "PHAUD122L",
            "phone": "9000001221",
            "opening_balance": 0,
            "opening_balance_type": "cr",
        }).json()["party"]

    banks = _req(owner, "GET", "/api/bank-accounts", 200).json().get("accounts", [])
    bank = next((b for b in banks if b.get("bank_name") == "PHAUD122 Bank"), None)
    if not bank:
        bank = _req(owner, "POST", "/api/bank-accounts", (200, 201), json={
            "bank_name": "PHAUD122 Bank",
            "account_name": "PHAUD122 Ops",
            "account_no": "1220000001",
            "ifsc_code": "SBIN0001220",
            "branch": "HQ",
            "opening_balance": 10000,
            "opening_balance_date": "2029-01-01",
        }).json()["account"]

    # Module: deterministic contract create (drawdown basis; sanctioned limit only).
    created = _req(owner, "POST", "/api/loans-v2", (200, 201), json={
        "lender_type": "PARTY",
        "lender_party_id": lender["id"],
        "loan_name": "PHAUD122 Loan",
        "start_date": "2029-01-01",
        "principal_amount": 1000,
        "principal_basis": "drawdowns",
        "interest_rate": 36.5,
        "interest_frequency": "MONTHLY",
        "repayment_type": "INTEREST_ONLY",
        "day_count_convention": "ACTUAL/365",
        "tenure_months": 2,
        "site_id": site_id,
        "notes": "Iteration122 public contract story",
    }).json()["loan"]
    loan_id = created["id"]

    # Module: Jan/Feb source journey up to pre-close state.
    _req(owner, "POST", f"/api/loans-v2/{loan_id}/disbursements", (200, 201), json={
        "date": "2029-01-01",
        "amount": 1000,
        "bank_account_id": bank["id"],
        "remarks": "PHAUD122 drawdown",
    })

    jan10 = _req(owner, "POST", f"/api/loans-v2/{loan_id}/payments", (200, 201), json={
        "date": "2029-01-10",
        "amount_total": 100,
        "allocation_principal": 0,
        "allocation_interest": 100,
        "bank_account_id": bank["id"],
        "remarks": "PHAUD122 prepay jan10",
    }).json()["payment"]

    _req(owner, "POST", f"/api/loans-v2/{loan_id}/payments/{jan10['id']}/reverse", (200, 201), json={
        "date": "2029-01-11",
        "reason": "Reverse jan10 by contract",
    })

    # Replacement payment through generic Payments endpoint (same native writer path).
    loan_row = _req(owner, "GET", f"/api/loans-v2/{loan_id}", 200).json()
    jan12_main = _req(owner, "POST", "/api/payments", (200, 201), json={
        "payment_date": "2029-01-12",
        "payment_type": "loan_repayment",
        "site_id": loan_row["site_id"],
        "party_id": lender["id"],
        "party_type": "lender",
        "bank_account_id": bank["id"],
        "is_cash": False,
        "amount": 100,
        "reference_no": "PHAUD122-PAY-REPLACE",
        "remarks": "replacement prepay jan12",
        "source_loan_id": loan_id,
        "loan_allocation_principal": 0,
        "loan_allocation_interest": 100,
    }).json()["payment"]

    # Module: required negative contracts before close (no source/counter/bank mutation).
    bank_before = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": bank["id"], "from_date": "2029-01-01", "to_date": "2029-02-28"
    }).json()["banks"][0]["closing_balance"]
    pay_count_before = len(_req(owner, "GET", f"/api/loans-v2/{loan_id}/payments", 200).json().get("payments", []))
    disb_count_before = len(_req(owner, "GET", f"/api/loans-v2/{loan_id}/disbursements", 200).json().get("disbursements", []))

    _req(owner, "POST", f"/api/loans-v2/{loan_id}/disbursements", 409, json={"date": "2029-02-05", "amount": 1, "bank_account_id": bank["id"], "remarks": "must reject overdraw"})
    _req(owner, "POST", f"/api/loans-v2/{loan_id}/disbursements", 400, json={"date": "2029-02-05", "amount": 1, "bank_account_id": "wrong-bank", "remarks": "wrong bank"})
    _req(owner, "POST", f"/api/loans-v2/{loan_id}/payments", 422, json={"date": "2029-01-13", "amount_total": 10, "allocation_principal": 0, "allocation_interest": 9.999, "bank_account_id": bank["id"]})
    _req(owner, "POST", f"/api/loans-v2/{loan_id}/payments", 400, json={"date": "2029-01-13", "amount_total": 10, "allocation_principal": 0, "allocation_interest": 10, "linked_schedule_id": "missing-schedule", "bank_account_id": bank["id"]})
    _req(owner, "POST", f"/api/loans-v2/{loan_id}/payments/{jan10['id']}/reverse", 409, json={"date": "2029-01-12", "reason": "duplicate reverse"})

    # Reverse-before-source on Jan12 replacement payment.
    source_loan_payment_id = jan12_main.get("source_loan_payment_id")
    assert source_loan_payment_id, "Linked payment did not return source_loan_payment_id"
    _req(owner, "POST", f"/api/loans-v2/{loan_id}/payments/{source_loan_payment_id}/reverse", 409, json={"date": "2029-01-11", "reason": "backdated reversal must fail"})

    _req(owner, "POST", f"/api/loans-v2/{loan_id}/close", 409, json={"date": "2029-01-31", "reason": "premature close must fail"})
    _req(owner, "PUT", f"/api/loans-v2/{loan_id}", 409, json={"interest_rate": 30})
    _req(owner, "PUT", f"/api/loans-v2/{loan_id}", 409, json={"status": "closed"})
    _req(owner, "PUT", f"/api/loans-v2/{loan_id}", 409, json={"interest_frequency": "QUARTERLY"})

    _req(owner, "POST", f"/api/loans-v2/{loan_id}/rate-changes", (200, 201), json={"date": "2029-02-01", "interest_rate": 18.25, "reason": "Contract dated rate cut"})
    _req(owner, "POST", f"/api/loans-v2/{loan_id}/payments", (200, 201), json={
        "date": "2029-02-16",
        "amount_total": 1000,
        "allocation_principal": 1000,
        "allocation_interest": 0,
        "bank_account_id": bank["id"],
        "remarks": "Principal repayment",
    })

    # Refund-over-credit negative before real UI refund.
    _req(owner, "POST", f"/api/loans-v2/{loan_id}/interest-refunds", 409, json={
        "date": "2029-02-17", "reason": "too large", "amount": 70.0, "bank_account_id": bank["id"]
    })

    bank_after = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": bank["id"], "from_date": "2029-01-01", "to_date": "2029-02-28"
    }).json()["banks"][0]["closing_balance"]
    pay_count_after = len(_req(owner, "GET", f"/api/loans-v2/{loan_id}/payments", 200).json().get("payments", []))
    disb_count_after = len(_req(owner, "GET", f"/api/loans-v2/{loan_id}/disbursements", 200).json().get("disbursements", []))
    assert pay_count_after == pay_count_before + 1  # principal payment only
    assert disb_count_after == disb_count_before
    assert round(float(bank_after), 2) != round(float(bank_before), 2)  # principal payment legitimately changed bank

    # Snapshot checkpoints before UI refund/close actions.
    jan = _req(owner, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2029-01-31"}).json()
    feb = _req(owner, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2029-02-16"}).json()
    assert round(float(jan["stats"]["interest_accrued_total"]), 2) == 31.0
    assert round(float(jan["stats"]["prepaid_interest"]), 2) == 69.0
    assert round(float(jan["stats"]["principal_outstanding"]), 2) == 1000.0
    assert round(float(feb["stats"]["interest_accrued_total"]), 2) == 38.5
    assert round(float(feb["stats"]["prepaid_interest"]), 2) == 61.5
    assert round(float(feb["stats"]["principal_outstanding"]), 2) == 0.0

    data = {
        "story": "PHAUD122-loan-interest-v2",
        "company_code": "XX0000",
        "state": "pre_ui_refund_close",
        "ids": {
            "loan_id": loan_id,
            "bank_id": bank["id"],
            "lender_party_id": lender["id"],
            "loan_site_id": loan_row["site_id"],
            "jan10_payment_id": jan10["id"],
            "jan12_payment_id": source_loan_payment_id,
        },
        "expected": {
            "jan31": {"earned": 31.0, "prepaid": 69.0, "principal": 1000.0, "bank": 10900.0},
            "feb16": {"accrued": 38.5, "prepaid": 61.5, "principal": 0.0},
            "target_post_close": {"bank": 9961.5, "interest_cost": 38.5},
        },
    }
    _save_manifest(data)
    return data


@pytest.fixture(scope="module")
def loan122_ctx():
    # Module: public story setup/read-only loading contract.
    owner = login_session("XX0000", "1")
    if MANIFEST.exists():
        payload = _load_manifest()
        payload["owner"] = owner
        return payload
    if not WRITE_SETUP:
        pytest.skip("PHAUD122 manifest missing. Run once with WRITE_SETUP=1 to initialize the public story.")
    payload = _setup_public_story_once()
    payload["owner"] = owner
    return payload


def test_01_public_story_preclose_positions_and_bank_sources(loan122_ctx):
    # Module: public PHAUD122 dated accrual/prepaid/principal identity before UI close.
    owner = loan122_ctx["owner"]
    ids = loan122_ctx["ids"]
    loan_id = ids["loan_id"]
    bank_id = ids["bank_id"]

    jan = _req(owner, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2029-01-31"}).json()
    feb = _req(owner, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2029-02-16"}).json()

    assert round(float(jan["stats"]["interest_accrued_total"]), 2) == 31.0
    assert round(float(jan["stats"]["prepaid_interest"]), 2) == 69.0
    assert round(float(jan["stats"]["principal_outstanding"]), 2) == 1000.0
    assert round(float(feb["stats"]["interest_accrued_total"]), 2) == 38.5
    assert round(float(feb["stats"]["prepaid_interest"]), 2) == 61.5
    assert round(float(feb["stats"]["principal_outstanding"]), 2) == 0.0

    bank = _req(owner, "GET", "/api/reports/bank-book", 200, params={
        "bank_account_id": bank_id,
        "from_date": "2029-01-01",
        "to_date": "2029-02-16",
    }).json()["banks"][0]
    assert round(float(bank["closing_balance"]), 2) == 9900.0  # opening10000 + draw1000 - net debit1100
    assert round(float((bank.get("source_totals", {}).get("loan_disbursements_v2", {}) or {}).get("credit", 0)), 2) == 1000.0


def test_02_get_endpoints_do_not_write_and_history_cursor_is_nonoverlap(loan122_ctx):
    # Module: GET read-only + source history cursor contract.
    owner = loan122_ctx["owner"]
    loan_id = loan122_ctx["ids"]["loan_id"]
    before = requests.get(f"{BASE_URL}/api/loans-v2/{loan_id}", headers=owner.headers, params={"as_of": "2029-02-16"}, timeout=120)
    assert before.status_code == 200
    loan_row = before.json()
    rev_before = loan_row.get("revision")
    pay_before = _req(owner, "GET", f"/api/loans-v2/{loan_id}/payments", 200).json().get("payments", [])

    _req(owner, "GET", f"/api/loans-v2/{loan_id}", 200, params={"as_of": "2029-02-16"})
    _req(owner, "GET", f"/api/loans-v2/{loan_id}/position", 200, params={"as_of": "2029-02-16"})
    _req(owner, "GET", f"/api/loans-v2/{loan_id}/schedule", 200, params={"as_of": "2029-02-16"})
    _req(owner, "GET", f"/api/loans-v2/{loan_id}/history", 200, params={"kind": "payments", "limit": 2})

    after_row = _req(owner, "GET", f"/api/loans-v2/{loan_id}", 200).json()
    pay_after = _req(owner, "GET", f"/api/loans-v2/{loan_id}/payments", 200).json().get("payments", [])
    assert after_row.get("revision") == rev_before
    assert len(pay_after) == len(pay_before)

    page1 = _req(owner, "GET", f"/api/loans-v2/{loan_id}/history", 200, params={"kind": "payments", "limit": 2}).json()
    assert page1["entries"]
    if page1.get("next_cursor"):
        page2 = _req(owner, "GET", f"/api/loans-v2/{loan_id}/history", 200, params={"kind": "payments", "limit": 2, **page1["next_cursor"]}).json()
        ids1 = {e["id"] for e in page1["entries"]}
        ids2 = {e["id"] for e in page2["entries"]}
        assert ids1.isdisjoint(ids2)

    # Lender lookup/list/detail consistency as-of today.
    lenders = _req(owner, "GET", "/api/loans-v2/lenders", 200).json()
    assert any(p["id"] == loan122_ctx["ids"]["lender_party_id"] for p in lenders.get("parties", []))
    by_party = _req(owner, "GET", f"/api/loans-v2/by-party/{loan122_ctx['ids']['lender_party_id']}", 200).json().get("loans", [])
    target = next((r for r in by_party if r["id"] == loan_id), None)
    if after_row.get("status") == "active":
        assert target is not None
        assert round(float(target.get("outstanding_amount", 0)), 2) == round(float(after_row["stats"]["principal_outstanding"]), 2)
    else:
        assert target is None  # endpoint intentionally returns only active loans

    # Canonical accrued cost check is validated in async test_03.


@pytest.mark.asyncio(loop_scope="session")
async def test_03_canonical_interest_preclose_and_isolated_command_rollback_idempotency(monkeypatch):
    # Module: canonical_interest pre-close + command_handler rollback/idempotency (isolated company, MOCKED failure).
    if not MANIFEST.exists():
        pytest.skip("PHAUD122 manifest missing")
    m = _load_manifest()
    cid_xx = _company_id_xx0000()

    cost, _definition = await accrued_loan_cost(cid_xx, "2029-01-01", "2029-02-16", None)
    assert round(float(cost), 2) >= 38.5

    # ---- isolated rollback + idempotency ----
    cid = f"T122-ISO-{uuid.uuid4().hex[:8]}"
    site_id = f"site-{uuid.uuid4().hex[:8]}"
    bank_id = f"bank-{uuid.uuid4().hex[:8]}"
    lender_id = f"lender-{uuid.uuid4().hex[:8]}"
    loan_id = f"loan-{uuid.uuid4().hex[:8]}"
    user = {"id": f"u-{uuid.uuid4().hex[:8]}", "company_id": cid, "name": "iter122", "is_owner": True, "is_admin": True, "assigned_site_ids": []}

    await raw_db.sites.insert_one({"id": site_id, "company_id": cid, "name": "Iter122 Site", "status": "active", "is_office": True})
    await raw_db.bank_accounts.insert_one({"id": bank_id, "company_id": cid, "bank_name": "Iter122 Bank", "account_name": "Ops", "account_no": "12200001", "status": "active"})
    await raw_db.parties.insert_one({"id": lender_id, "company_id": cid, "name": "Iter122 Lender", "party_type": "lender", "status": "active", "opening_balance": 0, "opening_balance_type": "cr"})
    await raw_db.number_series.insert_one({"company_id": cid, "series_type": "payment", "financial_year": "2025-26", "current_number": 50})
    await raw_db.loans_v2.insert_one({
        "id": loan_id,
        "company_id": cid,
        "loan_no": "LOAN-ISO-122",
        "loan_name": "Iter122 isolated",
        "lender_type": "PARTY",
        "lender_party_id": lender_id,
        "lender_name": "Iter122 Lender",
        "start_date": "2026-01-01",
        "principal_amount": 500,
        "principal_basis": "opening_balance",
        "interest_contract_version": 2,
        "interest_rate": 12.0,
        "interest_frequency": "MONTHLY",
        "repayment_type": "INTEREST_ONLY",
        "day_count_convention": "ACTUAL/365",
        "tenure_months": 2,
        "site_id": site_id,
        "status": "active",
        "revision": 1,
        "created_at": "2026-01-01T00:00:00+00:00",
        "updated_at": "2026-01-01T00:00:00+00:00",
    })

    async def _invoke(handler, *, key: str, request: PayReq):
        token = request_context.set({"method": "POST", "path": f"/api/loans-v2/{loan_id}/payments", "key": key})
        try:
            return await handler(user=user, req=request)
        finally:
            request_context.reset(token)

    try:
        # Idempotency replay: same key/body returns same persisted response.
        handler = command_handler(lambda user, req: add_payment(loan_id, req, user), raw_db)
        req1 = PayReq(date="2026-01-10", amount_total=10, allocation_principal=0, allocation_interest=10, bank_account_id=bank_id, remarks="idem")
        r1 = await _invoke(handler, key=f"{cid}-idem", request=req1)
        r2 = await _invoke(handler, key=f"{cid}-idem", request=req1)
        assert r1["payment"]["id"] == r2["payment"]["id"]
        with pytest.raises(HTTPException) as conflict:
            await _invoke(handler, key=f"{cid}-idem", request=PayReq(date="2026-01-10", amount_total=11, allocation_principal=0, allocation_interest=11, bank_account_id=bank_id, remarks="idem-change"))
        assert conflict.value.status_code == 409

        # MOCKED failure after native/main payment insertion must rollback all writes.
        import loan_commands

        async def mocked_touch(*_args, **_kwargs):
            raise HTTPException(503, "MOCKED post-insert failure")

        monkeypatch.setattr(loan_commands, "touch", mocked_touch)
        with pytest.raises(HTTPException) as err:
            await _invoke(
                handler,
                key=f"{cid}-rollback",
                request=PayReq(date="2026-01-11", amount_total=7, allocation_principal=0, allocation_interest=7, bank_account_id=bank_id, remarks="rollback"),
            )
        assert err.value.status_code == 503
        assert "MOCKED" in str(err.value.detail)

        # Rollback proofs: no residual native/main rows for failed command, lock released.
        assert await raw_db.business_locks.find_one({"_id": cid}) is None
        failed_rows = await raw_db.loan_payments_v2.find({"company_id": cid, "remarks": "rollback"}, {"_id": 0, "id": 1}).to_list(10)
        assert failed_rows == []
        assert await raw_db.payments.count_documents({"company_id": cid, "remarks": "rollback"}) == 0
    finally:
        for coll in [
            "loan_interest_overrides",
            "loan_rate_events",
            "loan_schedule_v2",
            "loan_disbursements_v2",
            "loan_payments_v2",
            "loans_v2",
            "payments",
            "audit_logs",
            "business_commands",
            "business_journal",
            "business_read_versions",
            "business_locks",
            "number_series",
            "parties",
            "bank_accounts",
            "sites",
            "companies",
        ]:
            key = {"_id": cid} if coll in {"business_locks", "business_read_versions"} else {"company_id": cid}
            await raw_db[coll].delete_many(key)