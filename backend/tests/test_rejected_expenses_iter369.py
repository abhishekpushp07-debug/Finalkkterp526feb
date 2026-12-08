"""Iter 369: Checking golden rule, Phase 2, pocket 2.4 Expenses (Daily Kharch and other expenses).

A final Rejected expense stays in the expense list and on its own page, but counts in no total, book or report.
Owner rule (same as PC and payments): a Rejected Daily Kharch is never reversed; a reversed one is not Rejected.
Wallet cash (owner choice 2026-12-05): a Rejected cash entry's cash is back in its wallet; its wallet line stays in the book marked
"Rejected: cash wapas" (counts 0); a Rejected reverse never happened (its kharch is live again, its cash goes out again).
A Rejected Daily Kharch is fixed in full by Edit (rakam / tareekh / wallet too); its cash then goes out again.
Fixtures (WA2606, kept): EXP00001 (bank, Rs 700, already Rejected); final Rejected by tests/tools/rj_fixture.py on 2026-12-05:
EXP00003 (Daily Kharch Rs 12), REV00007 (reverse of EXP00006, Rs 6) and PAY00066 (cash payment Rs 10), all WK Staff Wallet.
Writes: the Checking "open" of EXP00008 (its reject is refused); the full-fix journey adds one TEST Daily Kharch of Rs 2 each run."""
import time
import uuid

import pytest
from fastapi import HTTPException

from auth_session_helper import BASE_URL, login_session
from kharch_rejects import guard_check, guard_reverse
from rejected_rule import RULE_ON, counting, counting_for

API = f"{BASE_URL}/api"
EXP1 = "142e4577-9733-427b-be41-795f0ae9dae9"   # EXP00001/2026-27, bank Rs 700, Rejected
BOTH = {"from_date": "2026-04-01", "to_date": "2027-03-31", "date_from": "2026-04-01", "date_to": "2027-03-31"}


@pytest.fixture(scope="module")
def owner():
    return login_session("WA2606", "9111102606")


def test_expenses_switched_on():
    q = {"company_id": "c"}
    assert {"bills", "challans", "payments", "expenses"} <= RULE_ON
    assert counting_for("expenses", q) == counting(q)


def test_guards():
    with pytest.raises(HTTPException) as e:
        guard_check({"reversal_id": "r", "checked_status": "unchecked"}, "rejected")
    assert e.value.status_code == 409
    guard_check({"reversal_id": "r"}, "checked")
    guard_check({"checked_status": "flagged"}, "rejected")
    with pytest.raises(HTTPException) as e:
        guard_reverse({"checked_status": "rejected"})
    assert e.value.status_code == 409
    guard_reverse({"checked_status": "flagged"})


def test_rejected_expense_visible(owner):
    listed = owner.get(f"{API}/expenses", params={"checked_status": "rejected"}).json()["expenses"]
    assert EXP1 in {e["id"] for e in listed}
    assert owner.get(f"{API}/expenses/{EXP1}").json()["expense"]["checked_status"] == "rejected"


def test_rejected_expense_out_of_books_and_reports(owner):
    bank = owner.get(f"{API}/reports/bank-book", params=BOTH).json()
    assert EXP1 not in {e.get("source_id") for e in bank["sections"]["entries"]}
    register = owner.get(f"{API}/reports/expense-register").json()
    assert EXP1 not in {r.get("source_id") for r in register["sections"]["sources"]}
    audit = owner.get(f"{API}/audit-book", params=BOTH)
    if audit.status_code == 200:
        assert audit.json().get("bank_check", {}).get("matches") is not False


def test_rejected_kharch_reverse_refused(owner):
    r = owner.post(f"{API}/daily-kharch/{EXP1}/reverse", json={"date": "2026-12-05", "reason": "TEST iter369 must be refused"})
    assert r.status_code == 409 and "pehle hi hisaab se bahar" in r.json()["detail"]


def test_reversed_kharch_cannot_be_rejected(owner):
    listed = owner.get(f"{API}/expenses", params={"search": "EXP00008"}).json()["expenses"]
    exp6 = next(e for e in listed if e["expense_no"].startswith("EXP00008"))
    assert exp6.get("reversal_id")
    checker = login_session("WA2606", "9111102607")
    assert checker.post(f"{API}/checking/expenses/{exp6['id']}/open", json={"page_session_id": str(uuid.uuid4())}).status_code == 200
    time.sleep(31)
    r = checker.post(f"{API}/checking/expenses/{exp6['id']}/verify",
                     json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": "TEST iter369 must be refused"})
    assert r.status_code == 409 and "reverse ho chuki" in r.json()["detail"]
    assert owner.get(f"{API}/expenses/{exp6['id']}").json()["expense"]["checked_status"] == "unchecked"


WALLET = "e564d7fc-0fb3-4c86-bcc2-7d1b76e7d019"   # WK Staff Wallet
REJECTED_LINES = {"RZ00013/2026-27", "RZ00023/2026-27", "RZ00157/2026-27"}   # EXP00003, REV00007, PAY00066
EXP3, EXP6 = "b90aa03f-2638-403b-8def-008391902721", "65ae0df1-06f7-4357-ba95-526d75265d52"


def _book(owner):
    return owner.get(f"{API}/roznamcha/ledger/{WALLET}", params={"limit": 200}).json()


def test_wallet_book_keeps_rejected_lines_at_zero(owner):
    book = _book(owner)
    rows = book["entries"]
    flagged = [i for i, e in enumerate(rows) if e.get("source_rejected")]
    assert REJECTED_LINES <= {rows[i]["entry_no"] for i in flagged}
    for i in flagged:   # the running balance does not move on a Rejected line
        assert i == 0 or rows[i]["running_balance"] == rows[i - 1]["running_balance"]
    live = sum(e["amount"] * (1 if e["entry_type"] == "CREDIT" else -1) for e in rows if not e.get("source_rejected"))
    assert book["total"] <= 200 and round(book["summary"]["opening_balance"] + live, 2) == book["summary"]["closing_balance"]
    wallets = {w["id"]: w["balance"] for w in owner.get(f"{API}/daily-kharch/options").json()["wallets"]}
    assert wallets[WALLET] == book["summary"]["closing_balance"]


def test_cash_day_book_leaves_rejected_lines_out(owner):
    d = owner.get(f"{API}/reports/cash-day-book", params={"date_from": "2026-11-01", "date_to": "2026-11-30"}).json()
    assert not REJECTED_LINES & {r.get("entry_no") for seg in d["segments"] for r in seg["rows"]}


def test_rejected_reverse_makes_kharch_live_again(owner):
    exp6 = owner.get(f"{API}/expenses/{EXP6}").json()["expense"]
    assert not exp6.get("reversal_id")
    r = owner.post(f"{API}/daily-kharch/{EXP6}/reverse", json={"date": "2026-12-05", "reason": "TEST iter369 must be refused"})
    assert r.status_code == 409 and "reverse Reject hua tha" in r.json()["detail"]
    r = owner.post(f"{API}/daily-kharch/{EXP3}/reverse", json={"date": "2026-12-05", "reason": "TEST iter369 must be refused"})
    assert r.status_code == 409 and "wallet mein wapas" in r.json()["detail"]


def _balance(owner):
    return {w["id"]: w["balance"] for w in owner.get(f"{API}/daily-kharch/options").json()["wallets"]}[WALLET]


def test_rejected_kharch_fixed_in_full_takes_cash_again(owner):
    opts = owner.get(f"{API}/daily-kharch/options").json()
    food = next(c for c in opts["categories"] if c["name"] == "Food")
    site = owner.get(f"{API}/expenses/{EXP3}").json()["expense"]["site_id"]
    body = {"expense_date": "2026-12-05", "site_id": site, "wallet_id": WALLET, "paid_to": "TEST iter369 fix", "kharch_category_id": food["id"],
            "category": "Food", "description": "TEST iter369 fix", "amount": 1, "remarks": "TEST iter369 full fix journey", "is_cash": True,
            "bank_account_id": None, "party_id": None, "equipment_id": None}
    start = _balance(owner)
    made = owner.post(f"{API}/expenses", json=body)
    assert made.status_code in (200, 201), made.text
    eid = made.json()["expense"]["id"]
    assert _balance(owner) == round(start - 1, 2)
    picks, sid = [("expenses", eid)], str(uuid.uuid4())
    for phone, words in (("9111102607", "first"), ("9111102608", "final")):
        checker = login_session("WA2606", phone)
        assert checker.post(f"{API}/checking/expenses/{eid}/open", json={"page_session_id": sid}).status_code == 200
        time.sleep(31)
        r = checker.post(f"{API}/checking/expenses/{eid}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True,
                                                                         "comment": f"TEST iter369 {words} reject"})
        assert r.status_code == 200, r.text
    assert owner.get(f"{API}/expenses/{eid}").json()["expense"]["checked_status"] == "rejected"
    assert _balance(owner) == start   # cash back in the wallet
    r = owner.put(f"{API}/expenses/{eid}", json={**body, "amount": 2, "expense_date": "2026-12-04"})
    assert r.status_code == 200, r.text
    fixed = owner.get(f"{API}/expenses/{eid}").json()["expense"]
    assert fixed["checked_status"] == "unchecked" and fixed["amount"] == 2 and fixed["expense_date"] == "2026-12-04"
    assert _balance(owner) == round(start - 2, 2)   # the fixed kharch takes its cash again
    line = next(e for e in _book(owner)["entries"] if e["id"] == fixed["cash_wallet_entry_id"])
    assert line["amount"] == 2 and line["entry_date"] == "2026-12-04" and not line.get("source_rejected")


# ── Wallet spend (Roznamcha kharch): final Rejected on 2026-12-05 through /api/roznamcha/expenses/{id}/check (WK Checker, then Two)
WS_SITE = "b5090545-c3b0-41d0-8424-88a6b4e737fa"     # Rs 200, no party, WK Site Wallet, line RZ00007
WS_PARTY = "3743a78b-5f88-48c6-b105-407a5595adfa"    # Rs 500 given to a party (payment face PAY00005), WK Staff Wallet, line RZ00006
WS_REV = "54b8d108-2ff0-5bb7-88dd-bf3f4f268f7e"      # reverse (Rs -3) of WS_LIVE, line RZ00018
WS_LIVE = "c23ad30b"                                  # prefix: live again after its reverse was Rejected
SITE_WALLET = "45bdbcca-7c32-4911-999c-a1b4c81e8e55"


def test_wallet_spend_switched_on():
    from wallet_spend_rejects import guard_check as ws_check, guard_reverse as ws_reverse
    assert "roznamcha_expenses" in RULE_ON
    with pytest.raises(HTTPException):
        ws_check({"reversal_id": "r"}, "rejected")
    ws_check({"reversal_id": "r"}, "checked")
    for source, existing in (({"checked_status": "rejected"}, None), ({"checked_status": "checked"}, {"checked_status": "rejected"})):
        with pytest.raises(HTTPException):
            ws_reverse(source, existing)
    ws_reverse({"checked_status": "flagged"}, None)


def test_rejected_wallet_spends_visible_and_out_of_kharch_report(owner):
    listed = {e["id"] for e in owner.get(f"{API}/roznamcha/expenses", params={"checked_status": "rejected", "limit": 200}).json()["expenses"]}
    assert {WS_SITE, WS_PARTY, WS_REV} <= listed
    report = owner.get(f"{API}/daily-kharch/report").json()
    shown = {r["source_id"] for c in report["categories"] for r in c["rows"]} | {r["source_id"] for r in report["payments"]["rows"]}
    assert not {WS_SITE, WS_PARTY, WS_REV} & shown


@pytest.mark.parametrize("wallet,line", [(SITE_WALLET, "RZ00007/2026-27"), (WALLET, "RZ00006/2026-27"), (WALLET, "RZ00018/2026-27")])
def test_wallet_spend_cash_back_in_wallet(owner, wallet, line):
    book = owner.get(f"{API}/roznamcha/ledger/{wallet}", params={"limit": 200}).json()
    rows = book["entries"]
    i = next(i for i, e in enumerate(rows) if e["entry_no"] == line)
    assert rows[i].get("source_rejected") and (i == 0 or rows[i]["running_balance"] == rows[i - 1]["running_balance"])


def test_wallet_spend_reverse_rules(owner):
    r = owner.post(f"{API}/roznamcha/expenses/{WS_SITE}/reverse", json={"date": "2026-12-05", "reason": "TEST iter369 must be refused"})
    assert r.status_code == 409 and "wallet mein wapas" in r.json()["detail"]
    live = next(e for e in owner.get(f"{API}/roznamcha/expenses", params={"limit": 200}).json()["expenses"] if e["id"].startswith(WS_LIVE))
    assert not live.get("reversal_id")
    r = owner.post(f"{API}/roznamcha/expenses/{live['id']}/reverse", json={"date": "2026-12-05", "reason": "TEST iter369 must be refused"})
    assert r.status_code == 409 and "reverse Reject hua tha" in r.json()["detail"]


def test_reversed_wallet_spend_cannot_be_rejected(owner):
    spends = owner.get(f"{API}/roznamcha/expenses", params={"checked_status": "unchecked", "limit": 200}).json()["expenses"]
    reversed_one = next(e for e in spends if e.get("reversal_id") and e["amount"] > 0 and not e.get("party_id"))
    checker = login_session("WA2606", "9111102607")
    # Phase 2.8: a wallet category spend is checked only on the Checking Dashboard; the guard answers there before the 30 seconds
    r = checker.post(f"{API}/checking/roznamcha_expenses/{reversed_one['id']}/verify", json={"checked_status": "rejected", "checkbox_confirmed": True,
                                                                                         "comment": "TEST iter369 must be refused"})
    assert r.status_code == 409 and "reverse ho chuka" in r.json()["detail"]
    again = {e["id"]: e for e in owner.get(f"{API}/roznamcha/expenses", params={"limit": 200}).json()["expenses"]}[reversed_one["id"]]
    assert again["checked_status"] == "unchecked"
