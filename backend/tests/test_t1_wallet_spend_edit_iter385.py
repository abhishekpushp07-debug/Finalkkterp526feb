"""Iter 385 (T1): independent probes for Wallet spend Edit (Roznamcha kharch) in ST7301 TEST P9 Office Cash.
Uses the TEST spend 'TEST T1 UI spend edit' made + UI-edited by T1 (expense id in env T1_SPEND_ID). No delete; ends with a Reverse."""
import os
import sys
import time

import pytest

sys.path[:0] = ["/app/backend/tests", "/app/backend"]
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from test_rejected_stock_iter370 import SITE, TODAY  # noqa: E402
from test_wallet_transfer_edit_iter377 import OFFICE, SPARE, balance  # noqa: E402

API = f"{BASE_URL}/api"
SPEND = os.environ.get("T1_SPEND_ID", "6650a781-3505-4d28-b1b8-438c1c8eba3d")
PAYMENT = os.environ.get("T1_PAYMENT_ID", "1f7f76a6-8260-5551-9db5-27818eccdf6e")


@pytest.fixture(scope="module")
def s():
    return {"owner": login_session("ST7301", "9111107301"), "checker": login_session("ST7301", "9111107303")}


@pytest.fixture(autouse=True)
def _needs_live_spend(request, s):
    """The T1 spend was reversed at the end of iter 385 (cleanup); spend-bound probes skip unless T1_SPEND_ID points to a live spend."""
    if request.node.name.startswith(("test_ui_edit", "test_checker_cannot", "test_over_cash", "test_move_to_empty", "test_checked_spend", "test_wallet_move")):
        sp = spend_doc(s["owner"])
        if not sp or sp.get("reversal_id"):
            pytest.skip("T1 spend is reversed; set T1_SPEND_ID / T1_PAYMENT_ID to a live TEST spend")


def body(**kw):
    return {"wallet_id": OFFICE, "amount": 45, "entry_date": TODAY, "site_id": SITE, "remarks": "TEST T1 UI spend edit v2", **kw}


def spend_doc(owner):
    r = owner.get(f"{API}/roznamcha/expenses", params={"limit": 200})
    return next((e for e in r.json()["expenses"] if e["id"] == SPEND), None)


def ledger_leg(owner, wallet):
    r = owner.get(f"{API}/roznamcha/ledger/{wallet}", params={"limit": 500})
    return next((e for e in r.json().get("entries", []) if e.get("expense_id") == SPEND and e["entry_type"] == "DEBIT"), None)


def payment(owner):
    p = owner.get(f"{API}/payments/{PAYMENT}").json()
    return p.get("payment", p)


# UI edit result persisted on all three docs
def test_ui_edit_persisted_everywhere(s):
    o = s["owner"]
    sp, leg, pay = spend_doc(o), ledger_leg(o, OFFICE), payment(o)
    assert sp and sp["amount"] == 45 and sp["checked_status"] == "unchecked", sp
    assert leg and leg["amount"] == 45, leg
    assert pay["amount"] == 45 and pay["checked_status"] == "unchecked", pay


# Checker without Edit right -> 403
def test_checker_cannot_edit(s):
    r = s["checker"].put(f"{API}/roznamcha/expenses/{SPEND}", json=body(amount=46))
    assert r.status_code == 403, r.text


# Over wallet cash -> refused, nothing changed
def test_over_cash_refused(s):
    o = s["owner"]
    start = balance(o, OFFICE)
    r = o.put(f"{API}/roznamcha/expenses/{SPEND}", json=body(amount=start + 45 + 1000))
    assert r.status_code in (400, 409), r.text
    assert balance(o, OFFICE) == start and spend_doc(o)["amount"] == 45


# Move to Spare wallet (0 cash) refused; validation of bad amount
def test_move_to_empty_wallet_and_validation(s):
    o = s["owner"]
    assert o.put(f"{API}/roznamcha/expenses/{SPEND}", json=body(wallet_id=SPARE)).status_code == 409
    assert o.put(f"{API}/roznamcha/expenses/{SPEND}", json=body(amount=0)).status_code == 422
    assert o.put(f"{API}/roznamcha/expenses/{SPEND}", json=body(amount=10.123)).status_code in (400, 422)
    assert o.put(f"{API}/roznamcha/expenses/nope-404", json=body()).status_code == 404


# Owner (maker+editor) cannot check own entry; checker checks; then edit without reason -> 400, with reason -> unchecked again
def test_checked_spend_needs_reason(s):
    o, c = s["owner"], s["checker"]
    own = o.post(f"{API}/roznamcha/expenses/{SPEND}/check", params={"status": "checked"})
    assert own.status_code in (400, 403, 409), own.text
    # Phase 2.8: a party spend is checked as its Payment on the Checking Dashboard
    pid = payment(o)["id"]
    assert c.post(f"{API}/checking/payments/{pid}/open", json={"page_session_id": str(uuid.uuid4())}).status_code == 200
    time.sleep(31)
    v = c.post(f"{API}/checking/payments/{pid}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
    assert v.status_code == 200, v.text
    assert spend_doc(o)["checked_status"] == "checked"
    no_reason = o.put(f"{API}/roznamcha/expenses/{SPEND}", json=body(amount=44))
    assert no_reason.status_code == 400, no_reason.text
    ok = o.put(f"{API}/roznamcha/expenses/{SPEND}", json=body(amount=44, correction_reason="TEST T1 amount fixed"))
    assert ok.status_code == 200, ok.text
    sp = spend_doc(o)
    assert sp["amount"] == 44 and sp["checked_status"] == "unchecked" and not sp.get("checked_by"), sp
    assert payment(o)["amount"] == 44


# ---------- Cross-module probes (iter 385) ----------
import uuid  # noqa: E402

TRANSFER = "d06b32de-9379-4e87-b86a-4e0933655af0"     # ST00002 made by T1, UI-edited to qty 2 (requested)
LOAN, LOAN_PAY = "5486805c-fd8c-46f2-9789-f9874e6a9669", "a4864871-af7d-4091-8928-daf7b568d8b3"
RECEIPT = "8c0f06ca-30ed-4c1c-bd59-8058a1287f7e"
GRN_ROW, TRANSFER_LEG = "5c94c526-2e99-4b53-9937-1d1dc4196297", "f093ee3b-b951-4609-b80e-9c2f978fcc95"


# Checker (no Edit right) gets 403 on every Edit API
@pytest.mark.parametrize("path,payload", [
    (f"/site-transfers/{TRANSFER}", {"transfer_date": TODAY, "lines": [{"quantity": 1}], "remarks": "TEST"}),
    (f"/loans-v2/{LOAN}/payments/{LOAN_PAY}", {"date": TODAY, "amount_total": 9, "allocation_interest": 9, "allocation_principal": 0}),
    (f"/govt-receipts/{RECEIPT}", {"remarks": "TEST"}),
    ("/inventory/transactions/26b0b7aa-698f-4a78-97c7-e49af1163e82", {"lines": [{"quantity": 2}], "remarks": "TEST"}),
    ("/salary-v2/payments/da6e8ed3-6f41-4cdb-9e7b-33791f9e0755", {"amount": 10000, "payment_date": "2026-12-04"}),
    ("/salary-tds/deposits/d7bfc1ab-b22c-438e-a3cd-c7ea6a543ddc", {"deposit_date": "2026-11-05", "reference": "X"}),
    ("/opening-balances/d4bc9f76-841a-4c9c-b624-019a569f9e0e", {"amount": 650}),
])
def test_checker_403_everywhere(s, path, payload):
    r = s["checker"].put(f"{API}{path}", json=payload)
    assert r.status_code in (403, 422) and (r.status_code == 403 or "Permission" in r.text), f"{path}: {r.status_code} {r.text[:200]}"


# Regression iter375: source/transfer-leg stock rows are not openable / verifiable in Checking
@pytest.mark.parametrize("row", [GRN_ROW, TRANSFER_LEG])
def test_stock_source_rows_not_in_checking(s, row):
    c = s["checker"]
    o = c.post(f"{API}/checking/stock_transactions/{row}/open", json={"page_session_id": str(uuid.uuid4())})
    assert o.status_code in (404, 409), o.text
    v = c.post(f"{API}/checking/stock_transactions/{row}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST T1 probe"})
    assert v.status_code in (404, 409), v.text


# Edited receipt is listed in Checking as unchecked
def test_edited_receipt_in_checking(s):
    r = s["checker"].get(f"{API}/checking/pending", params={"module": "govt_receipts", "limit": 500})
    assert r.status_code == 200
    row = next((e for e in r.json()["entries"] if e["id"] == RECEIPT), None)
    assert row and row.get("checked_status") in ("unchecked", None), row


# Wallet move: spend moved Office -> Spare (after cash goes to Spare) moves balances on both wallets, then back
def test_wallet_move_both_balances(s):
    o = s["owner"]
    off0, sp0 = balance(o, OFFICE), balance(o, SPARE)
    t = o.post(f"{API}/roznamcha/transfer", json={"from_wallet_id": OFFICE, "to_wallet_id": SPARE, "amount": 100, "entry_date": TODAY, "narration": "TEST T1 move"})
    assert t.status_code == 200, t.text
    tid = t.json()["transfer_id"]
    r = o.put(f"{API}/roznamcha/expenses/{SPEND}", json=body(amount=44, wallet_id=SPARE, correction_reason="TEST T1 move"))
    assert r.status_code == 200, r.text
    assert balance(o, OFFICE) == off0 - 100 + 44 and balance(o, SPARE) == sp0 + 100 - 44
    assert payment(o).get("wallet_id") == SPARE
    back = o.put(f"{API}/roznamcha/expenses/{SPEND}", json=body(amount=44, wallet_id=OFFICE, correction_reason="TEST T1 move back"))
    assert back.status_code == 200, back.text
    ret = o.post(f"{API}/roznamcha/transfer", json={"from_wallet_id": SPARE, "to_wallet_id": OFFICE, "amount": 100, "entry_date": TODAY, "narration": "TEST T1 move back"})
    assert ret.status_code == 200, ret.text
    assert balance(o, OFFICE) == off0 and balance(o, SPARE) == sp0, tid


# Final-Rejected spend: Edit takes the cash out again
def test_rejected_spend_edit_takes_cash_again(s):
    o, c1 = s["owner"], s["checker"]
    c2 = login_session("ST7301", "9111107304")
    start = balance(o, OFFICE)
    sid, pid = os.environ.get("T1_REJ_SPEND"), os.environ.get("T1_REJ_PAY")
    if not sid:
        r = o.post(f"{API}/roznamcha/expense", json={"wallet_id": OFFICE, "amount": 30, "entry_date": TODAY, "site_id": SITE, "spend_type": "individual",
                                                    "linked_party_id": "101cb9b7-5fcb-400c-b10c-8235692b0de5", "remarks": "TEST T1 reject then edit"})
        assert r.status_code == 200, r.text
        sid, pid = r.json()["expense_id"], r.json()["payment_id"]
        start = balance(o, OFFICE) + 30
    else:
        start = balance(o, OFFICE) + 30
    print("REJECT_SPEND", sid, pid)
    for who, note in ((c1, "TEST T1 wrong amount"), (c2, "TEST T1 agree reject")):
        assert who.post(f"{API}/checking/payments/{pid}/open", json={"page_session_id": str(uuid.uuid4())}).status_code == 200
        time.sleep(31)
        v = who.post(f"{API}/checking/payments/{pid}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": note})
        assert v.status_code == 200, v.text
        print("verify", v.json())
    assert balance(o, OFFICE) == start, "final reject should give cash back"
    e = o.put(f"{API}/roznamcha/expenses/{sid}", json=body(amount=30, remarks="TEST T1 reject then edit", correction_reason="TEST T1 fixed after reject"))
    assert e.status_code == 200, e.text
    assert balance(o, OFFICE) == start - 30
    got = next(x for x in o.get(f"{API}/roznamcha/expenses", params={"limit": 200}).json()["expenses"] if x["id"] == sid)
    assert got["checked_status"] == "unchecked" and payment_of(o, pid)["checked_status"] == "unchecked"


def payment_of(owner, pid):
    p = owner.get(f"{API}/payments/{pid}").json()
    return p.get("payment", p)
