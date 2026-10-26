"""Iteration114: Phase2 first-slice contracts for salary/loan linked payments + save safety."""

from __future__ import annotations

import json
import os
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import pymongo
import pytest
import requests
from dotenv import dotenv_values
from auth_session_helper import login_session


# Module: runtime config + API/DB helpers.
FRONTEND_ENV = dotenv_values("/app/frontend/.env")
BACKEND_ENV = dotenv_values("/app/backend/.env")
BASE_URL = FRONTEND_ENV["REACT_APP_BACKEND_URL"].rstrip("/")
MONGO_URL = BACKEND_ENV["MONGO_URL"]
DB_NAME = BACKEND_ENV["DB_NAME"]
ART_DIR = Path("/app/test_reports/phase2_linked")
ORIGINAL_MANIFEST = ART_DIR / "phase2v114_manifest.json"
IMMUTABLE_ORIGINAL = ART_DIR / "phase2v114_manifest.original.iter115.json"
RUN_MANIFEST = ART_DIR / "phase2v114_manifest.iter115.json"
WRITE_SETUP = os.environ.get("WRITE_SETUP", "0") == "1"
PREFIX = os.environ.get("ITER115_PREFIX", "PH2V114")


def _db():
    return pymongo.MongoClient(MONGO_URL)[DB_NAME]


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _login(code: str, phone: str) -> requests.Session:
    return login_session(code, phone)


def _atomic_write(path: Path, payload: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    tmp.replace(path)


def _read_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def _save_created_id(doc_type: str, doc_id: str, extra: dict | None = None) -> None:
    manifest = _read_manifest(RUN_MANIFEST)
    manifest.setdefault("created_docs", {})
    manifest["created_docs"].setdefault(doc_type, [])
    if doc_id and doc_id not in manifest["created_docs"][doc_type]:
        manifest["created_docs"][doc_type].append(doc_id)
    if extra:
        manifest.setdefault("meta", {}).update(extra)
    _atomic_write(RUN_MANIFEST, manifest)


def _req(s: requests.Session, method: str, path: str, expected, **kwargs) -> requests.Response:
    r = s.request(method, f"{BASE_URL}{path}", timeout=120, **kwargs)
    exp = expected if isinstance(expected, tuple) else (expected,)
    assert r.status_code in exp, f"{method} {path} => {r.status_code}, expected={exp}, body={r.text[:800]}"
    return r


def _pick_payment_type(codes: list[str], hint: str) -> str:
    by_code = {c.get("code"): c for c in codes if c.get("code")}
    for want in [hint, f"{hint}_payment", "staff_salary" if hint == "staff_salary" else "loan_repayment"]:
        if want in by_code:
            return want
    for code in by_code:
        if hint in code:
            return code
    raise AssertionError(f"payment type with hint '{hint}' missing")


def _bank_debit(s: requests.Session, bank_id: str, day: str) -> float:
    data = _req(
        s,
        "GET",
        "/api/reports/bank-book",
        200,
        params={"bank_account_id": bank_id, "from_date": day, "to_date": day},
    ).json()
    rows = [b for b in data.get("banks", []) if b.get("bank_id") == bank_id]
    return float(rows[0]["total_debit"]) if rows else 0.0


def _new_bank_payload(tag: str) -> dict:
    suffix = str(int(time.time() * 1000))[-8:]
    return {
        "bank_name": f"{tag} Bank",
        "account_name": f"{tag} Account",
        "account_no": f"77{suffix}01",
        "ifsc_code": "SBIN0001234",
        "branch": "HQ",
        "opening_balance": 10000,
        "opening_balance_date": "2026-01-01",
    }


@pytest.fixture(scope="module")
def ctx():
    # Module: write setup explicit; verify-only reruns use persisted fixture IDs.
    ART_DIR.mkdir(parents=True, exist_ok=True)

    if ORIGINAL_MANIFEST.exists() and not IMMUTABLE_ORIGINAL.exists():
        IMMUTABLE_ORIGINAL.write_text(ORIGINAL_MANIFEST.read_text(encoding="utf-8"), encoding="utf-8")
        IMMUTABLE_ORIGINAL.chmod(0o444)

    if RUN_MANIFEST.exists() and not WRITE_SETUP:
        existing = _read_manifest(RUN_MANIFEST)
        existing["owner"] = _login("XX0000", "1")
        return existing

    if not WRITE_SETUP:
        pytest.skip("WRITE_SETUP=1 required for new Phase2 fixture writes; verify-only must reuse saved manifest")

    s = _login("XX0000", "1")
    me_payload = _req(s, "GET", "/api/auth/me", 200).json()
    me = me_payload["user"]
    company_id = me.get("company_id") or (me_payload.get("company") or {}).get("id")
    assert company_id, "company id missing from /api/auth/me"
    sites = _req(s, "GET", "/api/sites", 200, params={"limit": 200}).json().get("sites", [])
    active_sites = [row for row in sites if row.get("status", "active") == "active"]
    assert active_sites, "No active site found in XX0000"
    site_id = active_sites[0]["id"]
    site2_id = active_sites[1]["id"] if len(active_sites) > 1 else site_id

    bank = _req(s, "POST", "/api/bank-accounts", (200, 201), json=_new_bank_payload(PREFIX)).json()["account"]
    _save_created_id("bank_accounts", bank["id"])
    payment_types = _req(s, "GET", "/api/payment-types", 200).json().get("payment_types", [])
    staff_type = _pick_payment_type(payment_types, "staff_salary")
    loan_type = _pick_payment_type(payment_types, "loan_repayment")

    foreign_bank = _db().bank_accounts.find_one(
        {"company_id": {"$ne": company_id}}, {"_id": 0, "id": 1}
    )

    payload = {
        "meta": {
            "created_at": datetime.now(timezone.utc).isoformat(),
            "write_setup": True,
            "test_prefix": PREFIX,
            "expected_salary": {"net": 990, "chunks": [330, 330, 330]},
            "expected_loan": {"principal_start": 5000, "principal_delta": 1600, "principal_outstanding": 3400, "interest_paid": 150, "bank_debit_before_cash": 1650},
        },
        "company_id": company_id,
        "site_id": site_id,
        "site2_id": site2_id,
        "bank_id": bank["id"],
        "foreign_bank_id": (foreign_bank or {}).get("id"),
        "staff_payment_type": staff_type,
        "loan_payment_type": loan_type,
        "created_docs": {
            "bank_accounts": [bank["id"]],
        },
    }
    _atomic_write(RUN_MANIFEST, payload)
    payload["owner"] = s
    return payload


def _create_party(s: requests.Session, *, name: str, party_type: str) -> dict:
    code = f"{party_type[:3].upper()}{uuid.uuid4().hex[:6].upper()}"
    phone = f"9{uuid.uuid4().int % 10**9:09d}"
    data = {
        "party_type": party_type,
        "name": name,
        "code": code,
        "phone": phone,
        "opening_balance": 0,
        "opening_balance_type": "cr",
    }
    row = _req(s, "POST", "/api/parties", (200, 201), json=data).json()["party"]
    _save_created_id("parties", row["id"])
    return row


def _create_salary_slip(s: requests.Session, c: dict, tag: str) -> dict:
    staff_party = _create_party(s, name=f"{PREFIX} Staff {tag}", party_type="staff")
    staff_payload = {
        "name": f"{PREFIX} Staff {tag}",
        "phone": f"8{uuid.uuid4().int % 10**9:09d}",
        "designation": "Operator",
        "salary_type": "monthly",
        "base_salary": 900,
        "site_allocations": [{"site_id": c["site_id"], "allocation_pct": 100}],
        "masters_party_id": staff_party["id"],
    }
    staff = _req(s, "POST", "/api/salary-v2/staff", (200, 201), json=staff_payload).json()["staff"]
    _save_created_id("salary_staff", staff["id"])
    month = f"2026-12"
    _req(s, "POST", "/api/salary-v2/payroll/run", 200, json={"month": month, "staff_ids": [staff["id"]]})
    slips = _req(s, "GET", "/api/salary-v2/slips", 200, params={"month": month, "staff_id": staff["id"], "limit": 20}).json()["slips"]
    assert slips, "salary slip not generated"
    slip = slips[0]
    _save_created_id("salary_slips", slip["id"])
    assert round(float(slip["net_salary"]), 2) == 990.0
    return {"staff_party": staff_party, "staff": staff, "slip": slip}


def _create_loan(s: requests.Session, c: dict, tag: str, *, principal=5000.0) -> dict:
    lender = _create_party(s, name=f"{PREFIX} Lender {tag}", party_type="lender")
    loan_payload = {
        "lender_type": "PARTY",
        "lender_party_id": lender["id"],
        "loan_name": f"{PREFIX} Loan {tag}",
        "start_date": "2026-01-01",
        "principal_amount": principal,
        "interest_rate": 12,
        "interest_frequency": "MONTHLY",
        "repayment_type": "INTEREST_ONLY",
        "day_count_convention": "ACTUAL/365",
        "tenure_months": 24,
        "site_id": c["site_id"],
    }
    loan = _req(s, "POST", "/api/loans-v2", (200, 201), json=loan_payload).json()["loan"]
    _save_created_id("loans", loan["id"])
    _req(
        s,
        "POST",
        f"/api/loans-v2/{loan['id']}/disbursements",
        (200, 201),
        json={"date": "2026-12-01", "amount": principal, "bank_account_id": c["bank_id"], "remarks": f"{PREFIX} disb"},
    )
    return {"lender": lender, "loan": loan}


@pytest.mark.skipif(not WRITE_SETUP, reason="WRITE_SETUP=1 required for mutation contracts")
def test_salary_linked_generic_then_native_then_settlement(ctx):
    # Feature: generic and native salary payments coexist; links, totals and bank write must be precise.
    s = ctx["owner"]
    info = _create_salary_slip(s, ctx, "S1")
    slip_id = info["slip"]["id"]
    day = "2026-12-10"
    before_debit = _bank_debit(s, ctx["bank_id"], day)

    generic_payload = {
        "payment_date": day,
        "payment_type": ctx["staff_payment_type"],
        "site_id": ctx["site_id"],
        "party_id": info["staff_party"]["id"],
        "party_type": "staff",
        "bank_account_id": ctx["bank_id"],
        "is_cash": False,
        "amount": 330,
        "remarks": f"{PREFIX} salary generic",
        "source_salary_slip_id": slip_id,
    }
    g = _req(s, "POST", "/api/payments", (200, 201), json=generic_payload).json()["payment"]
    _save_created_id("payments", g["id"])
    assert g["source_salary_slip_id"] == slip_id

    n1 = _req(
        s,
        "POST",
        "/api/salary-v2/payments",
        (200, 201),
        json={
            "slip_id": slip_id,
            "amount": 330,
            "payment_date": day,
            "payment_mode": "bank",
            "bank_account_id": ctx["bank_id"],
            "remarks": f"{PREFIX} salary native instalment",
        },
    ).json()["payment"]
    _save_created_id("salary_payments", n1["id"])

    n2 = _req(
        s,
        "POST",
        "/api/salary-v2/payments",
        (200, 201),
        json={
            "slip_id": slip_id,
            "amount": 330,
            "payment_date": day,
            "payment_mode": "bank",
            "bank_account_id": ctx["bank_id"],
            "remarks": f"{PREFIX} salary settlement",
        },
    ).json()["payment"]
    _save_created_id("salary_payments", n2["id"])

    detail = _req(s, "GET", f"/api/salary-v2/slips/{slip_id}", 200).json()["slip"]
    assert round(float(detail["paid_amount"]), 2) == 990.0
    assert round(float(detail["balance"]), 2) == 0.0
    assert detail["payment_status"] == "paid"

    db = _db()
    sp_rows = list(db.salary_payments.find({"company_id": ctx["company_id"], "slip_id": slip_id}, {"_id": 0}))
    mp_rows = list(db.payments.find({"company_id": ctx["company_id"], "source_salary_slip_id": slip_id}, {"_id": 0}))
    assert len(sp_rows) == 3
    assert len(mp_rows) == 3
    by_source = {row["source_salary_payment_id"]: row for row in mp_rows}
    for row in sp_rows:
        assert row.get("source_payment_id")
        mirror = by_source.get(row["id"])
        assert mirror and mirror["id"] == row["source_payment_id"]

    after_debit = _bank_debit(s, ctx["bank_id"], day)
    assert round(after_debit - before_debit, 2) == 990.0
    assert n1.get("source_payment_id"), "native salary payment must carry reverse pointer"


@pytest.mark.skipif(not WRITE_SETUP, reason="WRITE_SETUP=1 required for mutation contracts")
def test_salary_linked_rejections_and_native_idempotency(ctx):
    # Negative: overpay + identity mismatches + disallowed source combinations + idempotency replay.
    s = ctx["owner"]
    info = _create_salary_slip(s, ctx, "S2")
    slip = info["slip"]
    other_party = _create_party(s, name=f"{PREFIX} Wrong Supplier", party_type="supplier")

    base = {
        "payment_date": "2026-12-11",
        "payment_type": ctx["staff_payment_type"],
        "site_id": ctx["site_id"],
        "party_id": info["staff_party"]["id"],
        "party_type": "staff",
        "bank_account_id": ctx["bank_id"],
        "is_cash": False,
        "amount": 500,
        "source_salary_slip_id": slip["id"],
    }
    first_main = _req(s, "POST", "/api/payments", (200, 201), json=base).json()["payment"]
    _save_created_id("payments", first_main["id"])
    _req(s, "POST", "/api/payments", 400, json={**base, "amount": 600, "remarks": "overpay generic"})

    _req(
        s,
        "POST",
        "/api/salary-v2/payments",
        400,
        json={"slip_id": slip["id"], "amount": 600, "payment_date": "2026-12-11", "payment_mode": "bank", "bank_account_id": ctx["bank_id"]},
    )

    _req(s, "POST", "/api/payments", 409, json={**base, "party_id": other_party["id"], "amount": 1})
    _req(s, "POST", "/api/payments", 409, json={**base, "site_id": ctx["site2_id"], "amount": 1})
    _req(s, "POST", "/api/payments", 409, json={**base, "payment_type": ctx["loan_payment_type"], "amount": 1})
    _req(s, "POST", "/api/payments", 400, json={**base, "source_loan_id": "fake-loan", "amount": 1})
    _req(s, "POST", "/api/payments", 400, json={**base, "source_loan_id": "x", "source_salary_slip_id": slip["id"], "amount": 1})
    _req(
        s,
        "POST",
        "/api/payments",
        409,
        json={**base, "amount": 1, "allocations": [{"bill_id": "fake", "amount": 1, "allocation_date": "2026-12-11"}]},
    )
    if ctx.get("foreign_bank_id"):
        _req(s, "POST", "/api/payments", 400, json={**base, "amount": 1, "bank_account_id": ctx["foreign_bank_id"]})

    idem = f"{PREFIX}-salary-idem-{uuid.uuid4().hex[:8]}"
    payload = {
        "slip_id": slip["id"],
        "amount": 200,
        "payment_date": "2026-12-11",
        "payment_mode": "bank",
        "bank_account_id": ctx["bank_id"],
        "remarks": "idem",
    }
    first = _req(s, "POST", "/api/salary-v2/payments", (200, 201), json=payload, headers={"Idempotency-Key": idem}).json()
    second = _req(s, "POST", "/api/salary-v2/payments", (200, 201), json=payload, headers={"Idempotency-Key": idem}).json()
    _save_created_id("salary_payments", first["payment"]["id"])
    assert first["payment"]["id"] == second["payment"]["id"]
    _req(
        s,
        "POST",
        "/api/salary-v2/payments",
        409,
        json={**payload, "amount": 100},
        headers={"Idempotency-Key": idem},
    )


@pytest.mark.skipif(not WRITE_SETUP, reason="WRITE_SETUP=1 required for mutation contracts")
def test_loan_linked_generic_native_cash_and_rejections(ctx):
    # Feature + negative: principal/interest split integrity, pointers, cash-vs-bank effects, invalid payload guards.
    s = ctx["owner"]
    info = _create_loan(s, ctx, "L1", principal=5000.0)
    loan_id = info["loan"]["id"]
    day_bank = "2026-12-12"
    day_cash = "2026-12-13"

    before = _req(s, "GET", f"/api/loans-v2/{loan_id}", 200).json()["stats"]
    before_out = float(before["principal_outstanding"])
    before_ip = float(before["interest_paid_total"])
    before_debit = _bank_debit(s, ctx["bank_id"], day_bank)

    payload_generic = {
        "payment_date": day_bank,
        "payment_type": ctx["loan_payment_type"],
        "site_id": ctx["site_id"],
        "party_id": info["lender"]["id"],
        "party_type": "lender",
        "bank_account_id": ctx["bank_id"],
        "is_cash": False,
        "amount": 1100,
        "source_loan_id": loan_id,
        "loan_allocation_principal": 1000,
        "loan_allocation_interest": 100,
        "remarks": f"{PREFIX} loan generic",
    }
    g = _req(s, "POST", "/api/payments", (200, 201), json=payload_generic).json()["payment"]
    _save_created_id("payments", g["id"])
    assert g["source_loan_id"] == loan_id

    native = _req(
        s,
        "POST",
        f"/api/loans-v2/{loan_id}/payments",
        (200, 201),
        json={
            "date": day_bank,
            "amount_total": 550,
            "allocation_principal": 500,
            "allocation_interest": 50,
            "bank_account_id": ctx["bank_id"],
            "remarks": f"{PREFIX} loan native",
        },
    ).json()
    native_id = ((native.get("payment") or {}).get("id") if isinstance(native, dict) else None)
    if native_id:
        _save_created_id("loan_payments", native_id)

    after = _req(s, "GET", f"/api/loans-v2/{loan_id}", 200).json()["stats"]
    assert round(before_out - float(after["principal_outstanding"]), 2) == 1500.0
    assert round(float(after["interest_paid_total"]) - before_ip, 2) == 150.0
    assert round(float(after["principal_outstanding"]), 2) == 3500.0
    assert round(_bank_debit(s, ctx["bank_id"], day_bank) - before_debit, 2) == 1650.0

    db = _db()
    lp_rows = list(db.loan_payments_v2.find({"company_id": ctx["company_id"], "loan_id": loan_id}, {"_id": 0}))
    mp_rows = list(db.payments.find({"company_id": ctx["company_id"], "source_loan_id": loan_id}, {"_id": 0}))
    assert len(lp_rows) >= 2 and len(mp_rows) >= 2
    mp_by_child = {row.get("source_loan_payment_id"): row for row in mp_rows if row.get("source_loan_payment_id")}
    for child in lp_rows:
        assert child.get("source_payment_id"), "child loan payment must point to main payment"
        mirror = mp_by_child.get(child["id"])
        assert mirror and mirror["id"] == child["source_payment_id"]
        assert mirror["party_type"] == "lender"

    before_cash_debit = _bank_debit(s, ctx["bank_id"], day_cash)
    cash = _req(
        s,
        "POST",
        "/api/payments",
        (200, 201),
        json={
            **payload_generic,
            "payment_date": day_cash,
            "is_cash": True,
            "bank_account_id": None,
            "amount": 100,
            "loan_allocation_principal": 100,
            "loan_allocation_interest": 0,
            "remarks": f"{PREFIX} loan cash",
        },
    ).json()["payment"]
    _save_created_id("payments", cash["id"])
    child_cash = db.loan_payments_v2.find_one({"id": cash["source_loan_payment_id"], "company_id": ctx["company_id"]}, {"_id": 0})
    after_cash = _req(s, "GET", f"/api/loans-v2/{loan_id}", 200).json()["stats"]
    assert cash["is_cash"] is True
    assert child_cash and child_cash.get("is_cash") is True
    assert round(float(after_cash["principal_outstanding"]), 2) == 3400.0
    assert round(_bank_debit(s, ctx["bank_id"], day_cash) - before_cash_debit, 2) == 0.0

    snap_counts = {
        "loan_payments": db.loan_payments_v2.count_documents({"company_id": ctx["company_id"], "loan_id": loan_id}),
        "main_payments": db.payments.count_documents({"company_id": ctx["company_id"], "source_loan_id": loan_id}),
    }
    out_before_invalid = _req(s, "GET", f"/api/loans-v2/{loan_id}", 200).json()["stats"]["principal_outstanding"]

    _req(s, "POST", "/api/payments", 400, json={**payload_generic, "loan_allocation_principal": None, "loan_allocation_interest": 100})
    _req(s, "POST", "/api/payments", 400, json={**payload_generic, "loan_allocation_principal": 900, "loan_allocation_interest": 100})
    _req(s, "POST", "/api/payments", 409, json={**payload_generic, "party_type": "party"})
    _req(s, "POST", "/api/payments", 409, json={**payload_generic, "site_id": ctx["site2_id"]})
    _req(s, "POST", "/api/payments", 400, json={**payload_generic, "source_salary_slip_id": "fake-slip"})
    _req(s, "POST", "/api/payments", 400, json={**payload_generic, "loan_allocation_principal": 10_000, "loan_allocation_interest": 0, "amount": 10_000})
    if ctx.get("foreign_bank_id"):
        _req(s, "POST", "/api/payments", 400, json={**payload_generic, "bank_account_id": ctx["foreign_bank_id"]})

    out_after_invalid = _req(s, "GET", f"/api/loans-v2/{loan_id}", 200).json()["stats"]["principal_outstanding"]
    assert out_before_invalid == out_after_invalid
    assert snap_counts["loan_payments"] == db.loan_payments_v2.count_documents({"company_id": ctx["company_id"], "loan_id": loan_id})
    assert snap_counts["main_payments"] == db.payments.count_documents({"company_id": ctx["company_id"], "source_loan_id": loan_id})
    assert db.business_locks.count_documents({"_id": ctx["company_id"]}) == 0


@pytest.mark.skipif(not WRITE_SETUP, reason="WRITE_SETUP=1 required for mutation contracts")
def test_generic_payment_idempotency_and_missing_source_contract(ctx):
    # Contract: replay with same key must not duplicate; changed payload must 409.
    s = ctx["owner"]
    info = _create_loan(s, ctx, "L2", principal=3000.0)
    loan_id = info["loan"]["id"]

    payload = {
        "payment_date": "2026-12-14",
        "payment_type": ctx["loan_payment_type"],
        "site_id": ctx["site_id"],
        "party_id": info["lender"]["id"],
        "party_type": "lender",
        "bank_account_id": ctx["bank_id"],
        "is_cash": False,
        "amount": 220,
        "source_loan_id": loan_id,
        "loan_allocation_principal": 200,
        "loan_allocation_interest": 20,
    }
    key = f"{PREFIX}-generic-idem-{uuid.uuid4().hex[:8]}"
    a = _req(s, "POST", "/api/payments", (200, 201), json=payload, headers={"Idempotency-Key": key}).json()
    b = _req(s, "POST", "/api/payments", (200, 201), json=payload, headers={"Idempotency-Key": key}).json()
    _save_created_id("payments", a["payment"]["id"])
    assert a["payment"]["id"] == b["payment"]["id"]
    _req(s, "POST", "/api/payments", 409, json={**payload, "amount": 221}, headers={"Idempotency-Key": key})

    # Business contract from Phase2 request: loan/staff payment type without source should fail safe.
    _req(
        s,
        "POST",
        "/api/payments",
        409,
        json={
            "payment_date": "2026-12-14",
            "payment_type": ctx["loan_payment_type"],
            "site_id": ctx["site_id"],
            "party_id": info["lender"]["id"],
            "party_type": "lender",
            "bank_account_id": ctx["bank_id"],
            "is_cash": False,
            "amount": 1,
        },
    )


@pytest.mark.skipif(not WRITE_SETUP, reason="WRITE_SETUP=1 required for mutation contracts")
def test_salary_payment_type_without_source_is_rejected_fail_safe(ctx):
    s = ctx["owner"]
    staff_party = _create_party(s, name=f"{PREFIX} Staff NoSource", party_type="staff")
    payload = {
        "payment_date": "2026-12-16",
        "payment_type": ctx["staff_payment_type"],
        "site_id": ctx["site_id"],
        "party_id": staff_party["id"],
        "party_type": "staff",
        "bank_account_id": ctx["bank_id"],
        "is_cash": False,
        "amount": 1,
    }
    _req(s, "POST", "/api/payments", 409, json=payload)


@pytest.mark.skipif(not WRITE_SETUP, reason="WRITE_SETUP=1 required for mutation contracts")
def test_salary_one_paise_remaining_not_marked_paid(ctx):
    s = ctx["owner"]
    info = _create_salary_slip(s, ctx, "S3")
    slip_id = info["slip"]["id"]
    day = "2026-12-17"

    paid = _req(
        s,
        "POST",
        "/api/salary-v2/payments",
        (200, 201),
        json={
            "slip_id": slip_id,
            "amount": 989.99,
            "payment_date": day,
            "payment_mode": "bank",
            "bank_account_id": ctx["bank_id"],
            "remarks": f"{PREFIX} one paise remaining",
        },
    ).json()["payment"]
    _save_created_id("salary_payments", paid["id"])
    detail = _req(s, "GET", f"/api/salary-v2/slips/{slip_id}", 200).json()["slip"]
    assert round(float(detail["balance"]), 2) == 0.01
    assert detail["payment_status"] != "paid"


@pytest.mark.skipif(not WRITE_SETUP, reason="WRITE_SETUP=1 required for mutation contracts")
def test_loans_gets_are_read_only_refresh_is_explicit_and_commands_succeed(ctx):
    # Save safety: GET loan/detail/schedule must not mutate schedule docs; explicit refresh is separate.
    s = ctx["owner"]
    info = _create_loan(s, ctx, "L3", principal=2000.0)
    loan_id = info["loan"]["id"]

    db = _db()
    before = list(db.loan_schedule_v2.find({"company_id": ctx["company_id"], "loan_id": loan_id}, {"_id": 0, "id": 1, "status": 1, "interest_paid": 1, "interest_due_final": 1, "updated_at": 1}).sort("period_start_date", 1))
    _req(s, "GET", f"/api/loans-v2/{loan_id}", 200)
    _req(s, "GET", f"/api/loans-v2/{loan_id}/schedule", 200)
    after = list(db.loan_schedule_v2.find({"company_id": ctx["company_id"], "loan_id": loan_id}, {"_id": 0, "id": 1, "status": 1, "interest_paid": 1, "interest_due_final": 1, "updated_at": 1}).sort("period_start_date", 1))
    assert before == after

    count_before_refresh = len(after)
    _req(s, "POST", f"/api/loans-v2/{loan_id}/schedule/refresh", 200)
    count_after_refresh = db.loan_schedule_v2.count_documents({"company_id": ctx["company_id"], "loan_id": loan_id})
    assert count_after_refresh >= count_before_refresh

    # Save safety path coverage: successful commands must be tracked under business command journal.
    salary_cmd = db.business_commands.find_one(
        {"company_id": ctx["company_id"], "operation": "/api/salary-v2/payroll/run", "method": "POST", "state": "succeeded"},
        {"_id": 0, "operation": 1, "state": 1},
    )
    loan_cmd = db.business_commands.find_one(
        {"company_id": ctx["company_id"], "operation": "/api/loans-v2", "method": "POST", "state": "succeeded"},
        {"_id": 0, "operation": 1, "state": 1},
    )
    assert salary_cmd and loan_cmd


def test_saved_ids_read_only_verifier(ctx):
    manifest = _read_manifest(RUN_MANIFEST)
    if not manifest and IMMUTABLE_ORIGINAL.exists():
        manifest = _read_manifest(IMMUTABLE_ORIGINAL)
    if not manifest and ORIGINAL_MANIFEST.exists():
        manifest = _read_manifest(ORIGINAL_MANIFEST)
    created = manifest.get("created_docs", {})
    assert created, "created_docs missing; write evidence not captured"

    owner = _login("XX0000", "1")
    endpoint_map = {
        "payments": "/api/payments/{id}",
        "loans": "/api/loans-v2/{id}",
        "salary_slips": "/api/salary-v2/slips/{id}",
    }
    for doc_type, ids in created.items():
        collection = "loans_v2" if doc_type == "loans" else "loan_payments_v2" if doc_type == "loan_payments" else doc_type
        for doc_id in ids:
            assert _db()[collection].find_one({"company_id": ctx["company_id"], "id": doc_id}, {"_id": 0, "id": 1}), f"Missing saved {doc_type}/{doc_id}"
        path_tmpl = endpoint_map.get(doc_type)
        if not path_tmpl:
            continue
        for doc_id in ids:
            _req(owner, "GET", path_tmpl.format(id=doc_id), 200)


def test_saved_salary_balances_links_and_site_read_only(ctx):
    owner = ctx["owner"]
    ids = _read_manifest(RUN_MANIFEST)["created_docs"]["salary_slips"]
    # Independent inputs from the mutation contracts above, not today's totals.
    for slip_id, paid, balance, status in zip(ids, [990, 700, 989.99], [0, 290, 0.01], ["paid", "partial", "partial"]):
        body = _req(owner, "GET", f"/api/salary-v2/slips/{slip_id}", 200).json()
        slip, payments = body["slip"], body["payments"]
        assert slip["net_salary"] == 990
        assert slip["paid_amount"] == paid and slip["balance"] == balance and slip["payment_status"] == status
        assert round(sum(row["amount"] for row in payments), 2) == paid
        for child in payments:
            main = _req(owner, "GET", f"/api/payments/{child['source_payment_id']}", 200).json()["payment"]
            assert main["source_salary_payment_id"] == child["id"]
            assert main["source_salary_slip_id"] == slip_id and main["amount"] == child["amount"]
        if balance:
            staff = _db().salary_staff.find_one({"id": slip["staff_id"], "company_id": ctx["company_id"]}, {"_id": 0})
            pending = _req(owner, "GET", f"/api/salary-v2/pending-slips-by-party/{staff['masters_party_id']}", 200).json()["slips"]
            row = next(row for row in pending if row["id"] == slip_id)
            assert row["site_costs"][0]["site_id"] == ctx["site_id"]
    assert _bank_debit(owner, ctx["bank_id"], "2026-12-10") == 990


def test_saved_loan_balances_sources_and_lists_read_only(ctx):
    owner = ctx["owner"]
    ids = _read_manifest(RUN_MANIFEST)["created_docs"]["loans"]
    listed = _req(owner, "GET", "/api/loans-v2", 200).json()["loans"]
    for loan_id, outstanding, interest in zip(ids, [3400, 2800, 2000], [150, 20, 0]):
        loan = _req(owner, "GET", f"/api/loans-v2/{loan_id}", 200).json()
        assert loan["stats"]["principal_outstanding"] == outstanding
        assert loan["stats"]["interest_paid_total"] == interest
        row = next(row for row in listed if row["id"] == loan_id)
        assert row["interest_paid_total"] == interest
        sources = _req(owner, "GET", f"/api/loans-v2/by-party/{loan['lender_party_id']}", 200).json()["loans"]
        source = next(row for row in sources if row["id"] == loan_id)
        assert source["site_id"] == source["payment_site_id"] == ctx["site_id"]
        children = list(_db().loan_payments_v2.find({"loan_id": loan_id, "company_id": ctx["company_id"]}, {"_id": 0}))
        assert round(sum(row["allocation_interest"] for row in children), 2) == interest
        for child in children:
            main = _req(owner, "GET", f"/api/payments/{child['source_payment_id']}", 200).json()["payment"]
            assert main["source_loan_payment_id"] == child["id"] and main["source_loan_id"] == loan_id
            assert main["amount"] == child["amount_total"]
            assert main["allocation_principal"] == child["allocation_principal"]
            assert main["allocation_interest"] == child["allocation_interest"]
            assert main["is_cash"] == child["is_cash"]
    assert _bank_debit(owner, ctx["bank_id"], "2026-12-12") == 1650
    assert _bank_debit(owner, ctx["bank_id"], "2026-12-13") == 0


def test_allocate_salary_cost_rounding_and_validation_contracts():
    from payment_sources import allocate_salary_cost

    out = allocate_salary_cost(0.01, [{"site_id": "A", "allocation_pct": 33.33}, {"site_id": "B", "allocation_pct": 33.33}, {"site_id": "C", "allocation_pct": 33.34}])
    cents = [int(round(float(amount) * 100)) for _site_row, amount in out]
    assert sum(cents) == 1
    assert sorted(cents) == [0, 0, 1]

    out2 = allocate_salary_cost(1.00, [{"site_id": "A", "allocation_pct": 33.33}, {"site_id": "B", "allocation_pct": 33.33}, {"site_id": "C", "allocation_pct": 33.34}])
    cents2 = [int(round(float(amount) * 100)) for _site_row, amount in out2]
    assert sum(cents2) == 100
    assert all(c >= 0 for c in cents2)

    with pytest.raises(Exception):
        allocate_salary_cost(10, [{"site_id": "A", "allocation_pct": 50}, {"site_id": "B", "allocation_pct": 30}])
