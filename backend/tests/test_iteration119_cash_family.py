"""Iteration119 cash-family verification: setup manifest, dated cash guards, ledger/pagination, p2 guardrails, rollback probe."""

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
from deps import raw_db
from routers.roznamcha import TransferRequest, create_transfer


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
MANIFEST = Path("/app/test_reports/phaud119_manifest.json")
WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"


def _req(sess: requests.Session, method: str, path: str, expected=200, **kwargs):
    res = sess.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    allowed = expected if isinstance(expected, tuple) else (expected,)
    assert res.status_code in allowed, f"{method} {path} -> {res.status_code}, expected={allowed}, body={res.text[:600]}"
    return res


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(path)


def _wallet_by_name(wallets: list[dict], name: str):
    return next((w for w in wallets if w.get("name") == name), None)


@pytest.fixture(scope="module")
def ctx():
    owner = login_session("XX0000", "1")
    admin = owner
    reviewer = login_session("GC0001", "9000000001")

    data = _read_json(MANIFEST)
    if not data:
        if not WRITE_SETUP:
            pytest.skip("/app/test_reports/phaud119_manifest.json missing. Run once with WRITE_SETUP=1")
        sites = _req(owner, "GET", "/api/sites", 200, params={"limit": 200}).json().get("sites", [])
        active_sites = [s for s in sites if (s.get("status") or "active") == "active"]
        assert active_sites, "No active site in XX0000"
        site = active_sites[0]

        parties = _req(owner, "GET", "/api/parties", 200).json().get("parties", [])
        linked_party = next((p for p in parties if p.get("party_type") in {"supplier", "staff", "labour"}), None)

        data = {
            "story": "PHAUD119-cash-family",
            "company_code": "XX0000",
            "write_setup_initialized": True,
            "setup_opening_date": "2027-05-01",
            "frozen_expected_before_first_write": {
                "wallet_a_opening": 1000.0,
                "wallet_b_opening": 0.0,
                "planned": [
                    "A->B transfer 1000 on 2027-05-02",
                    "B expense 400 on 2027-05-03",
                    "B->A transfer 600 on 2027-05-04",
                ],
                "expected_final": {
                    "wallet_a": 600.0,
                    "wallet_b": 0.0,
                    "company_cash": 600.0,
                    "expense_total": 400.0,
                },
            },
            "ids": {
                "site_id": site["id"],
                "party_id": linked_party["id"] if linked_party else None,
                "party_type": linked_party["party_type"] if linked_party else None,
                "wallet_a_id": None,
                "wallet_b_id": None,
            },
            "source_ids": {
                "t1_transfer_id": None,
                "t2_transfer_id": None,
                "expense_id": None,
            },
        }

    wallets = _req(owner, "GET", "/api/roznamcha/wallets", 200, params={"include_inactive": "true"}).json().get("wallets", [])
    wallet_a = _wallet_by_name(wallets, "PHAUD119 Wallet A")
    wallet_b = _wallet_by_name(wallets, "PHAUD119 Wallet B")

    if WRITE_SETUP:
        if not wallet_a:
            payload = {
                "wallet_type": "SITE",
                "owner_id": data["ids"]["site_id"],
                "name": "PHAUD119 Wallet A",
                "opening_balance": 1000,
                "opening_date": "2027-05-01",
            }
            wallet_a = _req(owner, "POST", "/api/roznamcha/wallets", (200, 201), json=payload).json()["wallet"]
        if not wallet_b:
            payload = {
                "wallet_type": "SITE",
                "owner_id": data["ids"]["site_id"],
                "name": "PHAUD119 Wallet B",
                "opening_balance": 0,
                "opening_date": "2027-05-01",
            }
            wallet_b = _req(owner, "POST", "/api/roznamcha/wallets", (200, 201), json=payload).json()["wallet"]

    assert wallet_a and wallet_b, "PHAUD119 wallets missing; run with WRITE_SETUP=1"
    data["ids"]["wallet_a_id"] = wallet_a["id"]
    data["ids"]["wallet_b_id"] = wallet_b["id"]
    _write_json(MANIFEST, data)

    return {
        "owner": owner,
        "admin": admin,
        "reviewer": reviewer,
        "manifest": data,
    }


def test_setup_manifest_and_wallets(ctx):
    # Module: setup manifest and dedicated wallet IDs
    m = _read_json(MANIFEST)
    assert m["ids"]["wallet_a_id"]
    assert m["ids"]["wallet_b_id"]
    wa = _req(ctx["owner"], "GET", f"/api/roznamcha/wallets/{m['ids']['wallet_a_id']}", 200).json()["wallet"]
    wb = _req(ctx["owner"], "GET", f"/api/roznamcha/wallets/{m['ids']['wallet_b_id']}", 200).json()["wallet"]
    assert wa["opening_date"] == "2027-05-01"
    assert wb["opening_date"] == "2027-05-01"


def test_story_writes_if_missing(ctx):
    # Module: cash journey writes (transfer->expense->return) captured exactly once
    if not WRITE_SETUP:
        pytest.skip("readonly mode")
    m = _read_json(MANIFEST)
    a = m["ids"]["wallet_a_id"]
    b = m["ids"]["wallet_b_id"]
    owner = ctx["owner"]

    if not m["source_ids"].get("t1_transfer_id"):
        r = _req(owner, "POST", "/api/roznamcha/transfer", (200, 201), json={
            "from_wallet_id": a,
            "to_wallet_id": b,
            "amount": 1000,
            "entry_date": "2027-05-02",
            "narration": "PHAUD119 transfer A to B",
        }).json()
        m["source_ids"]["t1_transfer_id"] = r["transfer_id"]
        _write_json(MANIFEST, m)

    if not m["source_ids"].get("expense_id"):
        expense_json = {
            "wallet_id": b,
            "amount": 400,
            "entry_date": "2027-05-03",
            "site_id": m["ids"]["site_id"],
            "paid_to_name": "PHAUD119 Expense Party",
            "linked_party_id": m["ids"].get("party_id"),
            "linked_party_type": m["ids"].get("party_type"),
            "category": "Daily Expense",
            "purpose": "PHAUD119 cost capture",
            "payment_mode": "cash",
            "remarks": "PHAUD119 expense",
        }
        r = _req(owner, "POST", "/api/roznamcha/expense", (200, 201), json=expense_json).json()
        m["source_ids"]["expense_id"] = r["expense_id"]
        _write_json(MANIFEST, m)

    if not m["source_ids"].get("t2_transfer_id"):
        r = _req(owner, "POST", "/api/roznamcha/transfer", (200, 201), json={
            "from_wallet_id": b,
            "to_wallet_id": a,
            "amount": 600,
            "entry_date": "2027-05-04",
            "narration": "PHAUD119 transfer B to A",
        }).json()
        m["source_ids"]["t2_transfer_id"] = r["transfer_id"]
        _write_json(MANIFEST, m)

    assert m["source_ids"]["t1_transfer_id"]
    assert m["source_ids"]["expense_id"]
    assert m["source_ids"]["t2_transfer_id"]


@pytest.mark.asyncio(loop_scope="session")
async def test_negative_dated_availability_and_overdraw(ctx):
    # Module: dated cash guard rejects future-funded/backdated overdraft for owner/admin
    m = _read_json(MANIFEST)
    a = m["ids"]["wallet_a_id"]
    b = m["ids"]["wallet_b_id"]
    owner = ctx["owner"]
    admin = ctx["admin"]

    e1 = _req(owner, "POST", "/api/roznamcha/expense", 409, json={
        "wallet_id": b,
        "amount": 1,
        "entry_date": "2027-05-01",
        "site_id": m["ids"]["site_id"],
        "paid_to_name": "neg",
        "category": "Daily Expense",
        "payment_mode": "cash",
    })
    # Closed story leaves B inactive; public route must reject that state.
    # Prove dated arithmetic independently without reopening or mutating money.
    wallet_b = await raw_db.roznamcha_wallets.find_one({"id": b}, {"_id": 0})
    assert ("Inactive wallet" if not wallet_b["active"] else "Insufficient dated cash") in e1.text
    from wallet_sources import require_available
    with pytest.raises(HTTPException) as dated_error:
        await require_available({"company_id": wallet_b["company_id"]}, wallet_b, 1, "2027-05-01")
    assert dated_error.value.status_code == 409 and "Insufficient dated cash" in dated_error.value.detail

    e2 = _req(admin, "POST", "/api/roznamcha/expense", 409, json={
        "wallet_id": a,
        "amount": 1,
        "entry_date": "2027-05-01",
        "site_id": m["ids"]["site_id"],
        "paid_to_name": "neg",
        "category": "Daily Expense",
        "payment_mode": "cash",
    })
    assert "Insufficient dated cash" in e2.text


def test_wallet_api_rejections_and_toggle_guards(ctx):
    # Module: same-wallet/date/precision/bank-mode/invalid refs and active-funded toggle guard
    m = _read_json(MANIFEST)
    a = m["ids"]["wallet_a_id"]
    b = m["ids"]["wallet_b_id"]
    owner = ctx["owner"]

    _req(owner, "POST", "/api/roznamcha/transfer", 400, json={
        "from_wallet_id": a,
        "to_wallet_id": a,
        "amount": 1,
        "entry_date": "2027-05-05",
    })

    _req(owner, "POST", "/api/roznamcha/expense", 400, json={
        "wallet_id": a,
        "amount": 1.123,
        "entry_date": "2027-05-05",
        "site_id": m["ids"]["site_id"],
        "paid_to_name": "bad",
        "category": "Daily Expense",
        "payment_mode": "cash",
    })

    _req(owner, "POST", "/api/roznamcha/expense", 409, json={
        "wallet_id": a,
        "amount": 1,
        "entry_date": "2027-05-05",
        "site_id": m["ids"]["site_id"],
        "paid_to_name": "bad",
        "category": "Daily Expense",
        "payment_mode": "bank",
    })

    _req(owner, "POST", "/api/roznamcha/expense", (400, 404, 409), json={
        "wallet_id": a,
        "amount": 1,
        "entry_date": "2027-05-05",
        "site_id": "not-a-site",
        "paid_to_name": "bad",
        "category": "Daily Expense",
        "payment_mode": "cash",
    })

    _req(owner, "POST", "/api/roznamcha/expense", 400, json={
        "wallet_id": a,
        "amount": 1,
        "entry_date": "2027-05-05",
        "site_id": m["ids"]["site_id"],
        "paid_to_name": "bad",
        "linked_party_id": "not-a-party",
        "linked_party_type": "supplier",
        "category": "Daily Expense",
        "payment_mode": "cash",
    })

    funded_toggle = _req(owner, "PUT", f"/api/roznamcha/wallets/{a}/toggle", 409)
    assert "remaining cash" in funded_toggle.text.lower()


def test_final_balances_and_reports(ctx):
    # Module: final balances + transfer/expense aggregates (cost only from expense, transfer net zero)
    m = _read_json(MANIFEST)
    a = m["ids"]["wallet_a_id"]
    b = m["ids"]["wallet_b_id"]
    owner = ctx["owner"]

    wa = _req(owner, "GET", f"/api/roznamcha/wallets/{a}", 200).json()["wallet"]
    wb = _req(owner, "GET", f"/api/roznamcha/wallets/{b}", 200).json()["wallet"]
    assert round(float(wa["current_balance"]), 2) == 600.0
    assert round(float(wb["current_balance"]), 2) == 0.0
    movements = _req(owner, "GET", f"/api/roznamcha/ledger/{b}", 200, params={"limit": 100}).json()["entries"]
    assert round(sum(e["amount"] for e in movements if e.get("is_expense")), 2) == 400.0
    for transfer_key in ("ui_desktop_transfer_id", "ui_mobile_return_transfer_id"):
        if m["source_ids"].get(transfer_key):
            row = next(e for e in movements if e.get("transfer_id") == m["source_ids"][transfer_key])
            assert row["amount"] == 100 and not row.get("is_expense")

    report = _req(owner, "GET", "/api/roznamcha-reports/site-expenses", 200, params={
        "date_from": "2027-05-01",
        "date_to": "2027-05-31",
    }).json()
    assert round(float(report["tiles"]["total_spent"]), 2) >= 400.0

    tx = _req(owner, "GET", "/api/roznamcha-reports/transfers-summary", 200, params={
        "date_from": "2027-05-01",
        "date_to": "2027-05-31",
    }).json()
    assert int(tx["tiles"]["total_transfers"]) >= 2
    routes = {row["route"]: row for row in tx.get("data", [])}
    assert any("PHAUD119 Wallet A" in k and "PHAUD119 Wallet B" in k for k in routes.keys())
    assert any("PHAUD119 Wallet B" in k and "PHAUD119 Wallet A" in k for k in routes.keys())


def test_ledger_period_and_pagination_contract(ctx):
    # Module: date-filtered opening/moves/closing and stable paged running balances
    m = _read_json(MANIFEST)
    b = m["ids"]["wallet_b_id"]
    owner = ctx["owner"]

    may03 = _req(owner, "GET", f"/api/roznamcha/ledger/{b}", 200, params={
        "date_from": "2027-05-03",
        "date_to": "2027-05-03",
    }).json()
    s = may03["summary"]
    assert round(float(s["opening_balance"]), 2) == 1000.0
    assert round(float(s["total_debit"]), 2) == 400.0
    assert round(float(s["closing_balance"]), 2) == 600.0

    may04 = _req(owner, "GET", f"/api/roznamcha/ledger/{b}", 200, params={
        "date_from": "2027-05-04",
        "date_to": "2027-05-04",
    }).json()["summary"]
    assert round(float(may04["opening_balance"]), 2) == 600.0
    assert round(float(may04["total_debit"]), 2) == 600.0
    assert round(float(may04["closing_balance"]), 2) == 0.0

    pg1 = _req(owner, "GET", f"/api/roznamcha/ledger/{b}", 200, params={
        "date_from": "2027-05-02",
        "date_to": "2027-05-04",
        "limit": 1,
        "page": 1,
    }).json()
    pg2 = _req(owner, "GET", f"/api/roznamcha/ledger/{b}", 200, params={
        "date_from": "2027-05-02",
        "date_to": "2027-05-04",
        "limit": 1,
        "page": 2,
    }).json()
    assert pg1["summary"] == pg2["summary"]
    assert pg1["entries"][0]["running_balance"] != pg2["entries"][0]["running_balance"]


def test_ledger_input_validation_and_injection_safety(ctx):
    # Module: invalid date/page/limit and SQL-style ids should not bypass tenant/read contracts
    m = _read_json(MANIFEST)
    owner = ctx["owner"]
    b = m["ids"]["wallet_b_id"]

    _req(owner, "GET", f"/api/roznamcha/ledger/{b}", 400, params={"date_from": "2027-05-32", "date_to": "2027-05-04"})
    _req(owner, "GET", f"/api/roznamcha/ledger/{b}", 422, params={"page": 0})
    _req(owner, "GET", f"/api/roznamcha/ledger/{b}", 422, params={"limit": 201})
    _req(owner, "GET", "/api/roznamcha/ledger/%7B%22$ne%22:%22x%22%7D", (404, 422))


def test_cross_tenant_wallet_access_denied(ctx):
    # Module: cross-company access denied for existing company reader
    m = _read_json(MANIFEST)
    wallet_a = m["ids"]["wallet_a_id"]
    reviewer = ctx["reviewer"]
    _req(reviewer, "GET", f"/api/roznamcha/wallets/{wallet_a}", 404)
    _req(reviewer, "POST", "/api/roznamcha/transfer", (404, 409), json={
        "from_wallet_id": wallet_a,
        "to_wallet_id": "non-tenant-wallet-id",
        "amount": 1,
        "entry_date": "2027-05-06",
    })


@pytest.mark.asyncio(loop_scope="session")
async def test_p2_defensive_cancellation_contract():
    # Defensive record-preservation only. Never create paper-invoice deals via public APIs.
    from routers.p2 import cancel_deal
    from source_corrections import SourceCorrection
    cid = f"TEST119-CANCEL-{uuid.uuid4().hex}"
    user = {"id": "in-process-only", "company_id": cid, "name": "Record preservation test", "is_owner": True, "is_admin": True}
    correction = SourceCorrection(action="cancel_recorded_posting", date="2027-06-01", reason="Withdraw unsupported uncollected legacy posting")
    try:
        original = {"id": "original-expense", "company_id": cid, "p2_deal_id": "unreceived",
                    "amount": 30, "expense_date": "2027-05-10", "site_id": "isolated-test-site"}
        await raw_db.p2_deals.insert_many([
            {"id": "unreceived", "company_id": cid, "status": "OPEN", "deal_date": "2027-05-10", "commission_amount": 30, "office_site_id": "isolated-test-site"},
            {"id": "received", "company_id": cid, "status": "OPEN", "office_site_id": "isolated-test-site"}])
        await raw_db.p2_expenses.insert_one(dict(original))
        await raw_db.p2_receipts.insert_one({"id": "record-only", "company_id": cid, "p2_deal_id": "received", "amount_received": 100})
        await cancel_deal("unreceived", user, correction)
        preserved = await raw_db.p2_expenses.find_one({"id": original["id"], "company_id": cid}, {"_id": 0})
        assert preserved == original
        contra = await raw_db.p2_expenses.find_one({"reversal_of": original["id"], "company_id": cid}, {"_id": 0})
        assert contra["amount"] == -30
        assert contra["expense_date"] == "2027-06-01"  # no silent backdate into original May
        assert (await raw_db.p2_deals.find_one({"company_id": cid, "id": "unreceived"}))["cancellation_date"] == "2027-06-01"
        with pytest.raises(HTTPException) as error:
            await cancel_deal("received", user, correction)
        assert error.value.status_code == 409
        assert await raw_db.p2_receipts.count_documents({"company_id": cid}) == 1
        assert (await raw_db.p2_deals.find_one({"id": "received", "company_id": cid}))["status"] == "OPEN"
    finally:
        for name in ["p2_deals", "p2_expenses", "p2_receipts", "audit_logs"]:
            await raw_db[name].delete_many({"company_id": cid})


@pytest.mark.asyncio(loop_scope="session")
async def test_fault_injection_transfer_half_write_should_rollback(monkeypatch):
    # Module: mocked second-side failure in transfer must rollback first-side write (expected contract)
    company_id = f"T119-RZ-{uuid.uuid4().hex[:8]}"
    site_id = f"site-{uuid.uuid4().hex[:8]}"
    wallet_a = f"wa-{uuid.uuid4().hex[:8]}"
    wallet_b = f"wb-{uuid.uuid4().hex[:8]}"
    user = {"id": f"u-{uuid.uuid4().hex[:8]}", "company_id": company_id, "name": "iter119", "is_admin": True, "is_owner": True, "assigned_site_ids": []}

    await raw_db.sites.insert_one({"id": site_id, "company_id": company_id, "name": "Iter119 Site", "status": "active", "is_office": True})
    await raw_db.roznamcha_wallets.insert_many([
        {"id": wallet_a, "company_id": company_id, "wallet_type": "SITE", "owner_id": site_id, "site_id": site_id, "name": "A", "owner_name": "A", "opening_balance": 100, "opening_date": "2027-05-01", "current_balance": 100, "active": True},
        {"id": wallet_b, "company_id": company_id, "wallet_type": "SITE", "owner_id": site_id, "site_id": site_id, "name": "B", "owner_name": "B", "opening_balance": 0, "opening_date": "2027-05-01", "current_balance": 0, "active": True},
    ])

    from business_commands.journal import JournalCollection
    from business_commands.service import command_handler
    from test_iteration117_fault_injection import _invoke
    orig_insert = JournalCollection.insert_one
    calls = {"n": 0}

    async def flaky_insert(self, doc, *args, **kwargs):
        if self.raw.name == "roznamcha_entries" and doc.get("company_id") == company_id:
            calls["n"] += 1
            if calls["n"] == 2:
                raise HTTPException(503, "MOCKED second-side insert failure")
        return await orig_insert(self, doc, *args, **kwargs)

    monkeypatch.setattr(JournalCollection, "insert_one", flaky_insert)
    request = TransferRequest(from_wallet_id=wallet_a, to_wallet_id=wallet_b,
        amount=50, entry_date="2027-05-02", narration="fault-injection")
    handler = command_handler(lambda user, request: create_transfer(request, user), raw_db)
    try:
        with pytest.raises(HTTPException) as error:
            await _invoke(handler, user=user, method="POST", path="/api/roznamcha/transfer",
                key=f"{company_id}-fault", request=request)
        assert error.value.status_code == 503 and calls["n"] == 2
        assert await raw_db.roznamcha_entries.count_documents({"company_id": company_id}) == 0
        assert (await raw_db.roznamcha_wallets.find_one({"company_id": company_id, "id": wallet_a}))["current_balance"] == 100
        assert (await raw_db.roznamcha_wallets.find_one({"company_id": company_id, "id": wallet_b}))["current_balance"] == 0
        command = await raw_db.business_commands.find_one({"company_id": company_id})
        assert command["state"] == "rolled_back"
        assert await raw_db.business_locks.find_one({"_id": company_id}) is None
        assert await raw_db.counters.count_documents({"company_id": company_id}) == 0
        assert await raw_db.audit_logs.count_documents({"company_id": company_id}) == 0
    finally:
        for name in ["roznamcha_entries", "roznamcha_wallets", "sites", "business_commands", "business_journal", "counters", "audit_logs"]:
            await raw_db[name].delete_many({"company_id": company_id})
        await raw_db.business_locks.delete_many({"_id": company_id})
