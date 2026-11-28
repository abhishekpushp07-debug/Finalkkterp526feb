"""Pocket 10 TDS deposit backend verifications (iteration 296)."""
from __future__ import annotations

import os
import sys
import time
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from auth_session_helper import login_session, BASE_URL  # noqa: E402

COMPANY = "ST7301"
OWNER = "9111107301"
CHECKER = "9111107303"
SUPERVISOR = "9111107302"

BILL_ID = "e08191e3-328f-4a08-8954-a12135464ff8"
PARTY_ID = "7fd2ea6c-5663-41f6-bca9-df93fdd64c14"


@pytest.fixture(scope="module")
def owner():
    return login_session(COMPANY, OWNER)


@pytest.fixture(scope="module")
def checker():
    return login_session(COMPANY, CHECKER)


@pytest.fixture(scope="module")
def supervisor():
    return login_session(COMPANY, SUPERVISOR)


def test_bill_initial_state(owner):
    r = owner.get(f"{BASE_URL}/api/bills/{BILL_ID}")
    assert r.status_code == 200, r.text
    payload = r.json()
    b = payload.get("bill", payload)
    print(
        f"BILL state: no={b.get('bill_no')} grand={b.get('grand_total')} "
        f"tds={b.get('withholding_amount')} liability={b.get('party_liability_amount')} "
        f"is_audit={b.get('is_audit')} checked={b.get('checked_status')}"
    )
    assert b.get("withholding_amount") == 200
    assert b.get("party_liability_amount") == 9800
    assert b.get("is_audit") is True
    assert b.get("checked_status") == "checked"


def test_bill_liability_position(owner):
    r = owner.get(f"{BASE_URL}/api/supplier-settlements/bills/{BILL_ID}/position")
    assert r.status_code == 200, r.text
    pos = r.json()
    print("POSITION keys:", list(pos.keys()))
    print("POSITION:", {k: pos.get(k) for k in ["withholding_amount", "withholding_remitted", "withholding_outstanding", "scope_label", "remittance_history"] if k in pos})


def test_supplier_ledger_before(owner):
    r = owner.get(f"{BASE_URL}/api/ledgers/{PARTY_ID}")
    assert r.status_code == 200, r.text
    led = r.json()
    summ = led.get("summary", {})
    print(f"LEDGER summary before: closing={summ.get('closing_balance')} withholding_due={summ.get('withholding_due')}")


def test_bank_book_tds_lines(owner):
    r = owner.get(f"{BASE_URL}/api/reports/bank-book?from_date=2026-04-01&to_date=2027-03-31")
    assert r.status_code == 200, r.text
    bb = r.json()
    entries = bb.get("sections", {}).get("entries", [])
    tds_entries = [e for e in entries if e.get("source") == "Individual TDS deposited"]
    print(f"BANK BOOK TDS deposited entries ({len(tds_entries)}):")
    for e in tds_entries[-5:]:
        print("  ", {k: e.get(k) for k in ["date", "debit", "reference", "source_id"]})
    for_bill = [e for e in tds_entries if e.get("source_id") == BILL_ID]
    print(f"For BILL00127 ({len(for_bill)} rows total):")
    for e in for_bill:
        print("  ", {k: e.get(k) for k in ["date", "debit", "reference", "source_id"]})
    assert any(e.get("reference") == "P10-UI-CHLN-1" for e in for_bill)


def test_audit_book_other_out(owner):
    r = owner.get(f"{BASE_URL}/api/audit-book/sections/other_out?date_from=2026-04-01&date_to=2027-03-31")
    assert r.status_code == 200, r.text
    rows = [row for row in r.json().get("rows", []) if row.get("kind") == "Individual TDS deposited"]
    print(f"AUDIT other_out TDS rows: {len(rows)}; last 3:")
    for row in rows[-3:]:
        print("  ", {k: row.get(k) for k in ["date", "amount", "reference", "bank_name", "party_name"] if k in row})


def test_ca_book_tds_balance(owner):
    r = owner.get(f"{BASE_URL}/api/ca-book/reports?date_from=2026-04-01&date_to=2027-03-31")
    assert r.status_code == 200, r.text
    data = r.json()
    sections = data.get("sections", {}) if isinstance(data.get("sections"), dict) else {s.get("key"): s for s in data.get("sections", [])}
    tds = sections.get("tds_balance") or {}
    print(f"CA tds_balance keys: {list(tds.keys())[:20]}")
    print(f"CA tds tiles: {tds.get('tiles') or tds.get('cards')}")


def test_total_expense_kpi(owner):
    r = owner.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis")
    assert r.status_code == 200, r.text
    data = r.json()
    # find Total Expense
    import json as _j
    txt = _j.dumps(data)
    idx = txt.find("Total Expense")
    print("Total Expense present:", idx >= 0)


def test_access_supervisor_blocked(supervisor):
    r = supervisor.post(
        f"{BASE_URL}/api/supplier-settlements/bills/{BILL_ID}/withholding-remittances",
        json={"amount": 1, "effective_date": "2026-11-28", "bank_account_id": "x", "reference": "nope", "reason": "none allowed"},
    )
    print(f"SUPERVISOR POST: status={r.status_code} body={r.text[:200]}")
    assert r.status_code == 403


def test_access_checker_blocked(checker):
    r = checker.post(
        f"{BASE_URL}/api/supplier-settlements/bills/{BILL_ID}/withholding-remittances",
        json={"amount": 1, "effective_date": "2026-11-28", "bank_account_id": "x", "reference": "nope2", "reason": "none allowed"},
    )
    print(f"CHECKER POST: status={r.status_code} body={r.text[:200]}")
    assert r.status_code == 403


def test_deposit_part_amount(owner):
    bank_list = owner.get(f"{BASE_URL}/api/bank-accounts").json()
    bank_id = bank_list["accounts"][0]["id"]
    print(f"Bank chosen: {bank_id}")
    ref = f"P10-IT296-{int(time.time())}"
    # refusal 1: amount > outstanding
    r1 = owner.post(
        f"{BASE_URL}/api/supplier-settlements/bills/{BILL_ID}/withholding-remittances",
        json={"amount": 51, "effective_date": "2026-11-28", "bank_account_id": bank_id, "reference": ref + "-big", "reason": "too big attempt test"},
    )
    print(f"REFUSE >outstanding: {r1.status_code} {r1.text[:200]}")
    assert r1.status_code in (400, 409, 422)
    # refusal 2: duplicate ref
    r2 = owner.post(
        f"{BASE_URL}/api/supplier-settlements/bills/{BILL_ID}/withholding-remittances",
        json={"amount": 5, "effective_date": "2026-11-28", "bank_account_id": bank_id, "reference": "P10-UI-CHLN-1", "reason": "duplicate ref test"},
    )
    print(f"REFUSE dup ref: {r2.status_code} {r2.text[:200]}")
    assert r2.status_code in (400, 409, 422)
    # refusal 3: date before bill
    r3 = owner.post(
        f"{BASE_URL}/api/supplier-settlements/bills/{BILL_ID}/withholding-remittances",
        json={"amount": 5, "effective_date": "2026-01-01", "bank_account_id": bank_id, "reference": ref + "-old", "reason": "date too old test"},
    )
    print(f"REFUSE date: {r3.status_code} {r3.text[:200]}")
    assert r3.status_code in (400, 409, 422)
    # success: deposit 20
    r4 = owner.post(
        f"{BASE_URL}/api/supplier-settlements/bills/{BILL_ID}/withholding-remittances",
        json={"amount": 20, "effective_date": "2026-11-28", "bank_account_id": bank_id, "reference": ref, "reason": "iter296 part deposit"},
    )
    print(f"DEPOSIT: {r4.status_code} {r4.text[:300]}")
    assert r4.status_code in (200, 201), r4.text
    # verify
    pos = owner.get(f"{BASE_URL}/api/supplier-settlements/bills/{BILL_ID}/position").json()
    print("POST-deposit position:", {k: pos.get(k) for k in ["withholding_amount", "withholding_remitted", "withholding_outstanding", "scope_label"] if k in pos})
    # second deposit while waiting in checking
    r5 = owner.post(
        f"{BASE_URL}/api/supplier-settlements/bills/{BILL_ID}/withholding-remittances",
        json={"amount": 5, "effective_date": "2026-11-28", "bank_account_id": bank_id, "reference": ref + "-2", "reason": "second while waiting"},
    )
    print(f"REFUSE second while waiting: {r5.status_code} {r5.text[:200]}")
    assert r5.status_code in (400, 409, 422)


def test_bill_in_checking_after_deposit(owner, checker):
    pend = checker.get(f"{BASE_URL}/api/checking/pending").json()
    items = pend if isinstance(pend, list) else pend.get("items", []) or pend.get("entries", [])
    found = any((it.get("entry_id") == BILL_ID or it.get("id") == BILL_ID) and it.get("_module") == "bills" for it in items)
    print(f"Pending contains BILL00127: {found} (total items: {len(items)})")
    # owner self-check 403
    r = owner.post(f"{BASE_URL}/api/checking/bills/{BILL_ID}/verify", json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "self-check", "request_id": "x"})
    print(f"Owner self-check: {r.status_code} {r.text[:200]}")
    assert r.status_code == 403
