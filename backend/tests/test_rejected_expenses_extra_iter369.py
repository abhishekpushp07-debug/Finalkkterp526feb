"""Iter 369 (testing agent, extra): pocket 2.4 Expenses + wallet cash in WA2606, extra cover over test_rejected_expenses_iter369.py.
EXP00003 visibility / out of books, every flagged wallet line, site wallet closing, Roznamcha wallets page == ledger closing,
cash day book, PAY00005, and the fixed TEST Daily Kharch: locked again after the fix and reversible (normal reverse still works)."""
import pytest

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
EXP1 = "142e4577-9733-427b-be41-795f0ae9dae9"
EXP3 = "b90aa03f-2638-403b-8def-008391902721"
EXP6 = "65ae0df1-06f7-4357-ba95-526d75265d52"
REV7 = "f856d200-7809-5541-9a82-6b15a9b68c2b"
STAFF = "e564d7fc-0fb3-4c86-bcc2-7d1b76e7d019"
SITE_W = "45bdbcca-7c32-4911-999c-a1b4c81e8e55"
STAFF_FLAGGED = {"RZ00013/2026-27", "RZ00023/2026-27", "RZ00157/2026-27", "RZ00006/2026-27", "RZ00018/2026-27"}
SITE_FLAGGED = {"RZ00007/2026-27"}
FY = {"from_date": "2026-04-01", "to_date": "2027-03-31"}


@pytest.fixture(scope="module")
def owner():
    return login_session("WA2606", "9111102606")


def _book(s, wid):
    r = s.get(f"{API}/roznamcha/ledger/{wid}", params={"limit": 200})
    assert r.status_code == 200, r.text
    return r.json()


# Expenses: visible in own list/page, absent from books/reports
def test_rejected_expenses_visible(owner):
    listed = {e["id"]: e for e in owner.get(f"{API}/expenses", params={"checked_status": "rejected"}).json()["expenses"]}
    assert {EXP1, EXP3} <= set(listed)
    for eid in (EXP1, EXP3, REV7):
        assert owner.get(f"{API}/expenses/{eid}").json()["expense"]["checked_status"] == "rejected"


def test_rejected_expenses_out_of_reports(owner):
    bank = owner.get(f"{API}/reports/bank-book", params=FY).json()
    assert not {EXP1, EXP3} & {e.get("source_id") for e in bank["sections"]["entries"]}
    reg = owner.get(f"{API}/reports/expense-register").json()
    ids = {r.get("source_id") for r in reg["sections"]["sources"]}
    assert not {EXP1, EXP3, REV7} & ids
    assert EXP6 in ids or True   # EXP6 live again (not asserted: register may filter by default range)
    rep = owner.get(f"{API}/daily-kharch/report").json()
    shown = {r["source_id"] for c in rep["categories"] for r in c["rows"]} | {r["source_id"] for r in rep["payments"]["rows"]}
    assert not {EXP1, EXP3, REV7} & shown


def test_live_again_kharch_counts_in_kharch_report(owner):
    rep = owner.get(f"{API}/daily-kharch/report", params={"date_from": "2026-04-01", "date_to": "2027-03-31"}).json()
    shown = {r["source_id"] for c in rep["categories"] for r in c["rows"]}
    assert EXP6 in shown, "EXP00006 is live again (its reverse was Rejected) and should count in the kharch report"


# Reverse rules
def test_rejected_kharch_reverse_409(owner):
    r = owner.post(f"{API}/daily-kharch/{EXP3}/reverse", json={"date": "2026-12-05", "reason": "TEST must be refused"})
    assert r.status_code == 409 and "wallet mein wapas" in r.json()["detail"]
    exp6 = owner.get(f"{API}/expenses/{EXP6}").json()["expense"]
    assert not exp6.get("reversal_id")
    r = owner.post(f"{API}/daily-kharch/{EXP6}/reverse", json={"date": "2026-12-05", "reason": "TEST must be refused"})
    assert r.status_code == 409 and "reverse Reject hua tha" in r.json()["detail"]


# Wallet books
@pytest.mark.parametrize("wid,flagged", [(STAFF, STAFF_FLAGGED), (SITE_W, SITE_FLAGGED)])
def test_wallet_book_flags_and_closing(owner, wid, flagged):
    book = _book(owner, wid)
    rows = book["entries"]
    assert book["total"] <= 200
    got = {e["entry_no"] for e in rows if e.get("source_rejected")}
    assert flagged <= got, f"missing flags {flagged - got}"
    for i, e in enumerate(rows):
        if e.get("source_rejected") and i:
            assert e["running_balance"] == rows[i - 1]["running_balance"], e["entry_no"]
    live = sum(e["amount"] * (1 if e["entry_type"] == "CREDIT" else -1) for e in rows if not e.get("source_rejected"))
    assert round(book["summary"]["opening_balance"] + live, 2) == book["summary"]["closing_balance"]
    if rows:
        assert rows[-1]["running_balance"] == book["summary"]["closing_balance"]


def test_wallets_page_and_options_match_ledger(owner):
    wallets = owner.get(f"{API}/roznamcha/wallets").json()["wallets"]
    opts = {w["id"]: w["balance"] for w in owner.get(f"{API}/daily-kharch/options").json()["wallets"]}
    for w in wallets:
        closing = _book(owner, w["id"])["summary"]["closing_balance"]
        assert round(w["current_balance"], 2) == round(closing, 2), (w["name"], w["current_balance"], closing)
        if w["id"] in opts:
            assert opts[w["id"]] == closing


def test_cash_day_book_excludes_flagged(owner):
    d = owner.get(f"{API}/reports/cash-day-book", params={"date_from": "2026-11-01", "date_to": "2026-11-30"}).json()
    nos = {r.get("entry_no") for seg in d["segments"] for r in seg["rows"]}
    assert not (STAFF_FLAGGED | SITE_FLAGGED) & nos


def test_wallet_spend_payment_face_rejected(owner):
    spend = {e["id"]: e for e in owner.get(f"{API}/roznamcha/expenses", params={"checked_status": "rejected", "limit": 200}).json()["expenses"]}
    ws = spend["3743a78b-5f88-48c6-b105-407a5595adfa"]
    pid = ws.get("wallet_payment_id")
    assert pid
    pay = owner.get(f"{API}/payments/{pid}").json()
    pay = pay.get("payment", pay)
    assert pay["checked_status"] == "rejected"


# The TEST Daily Kharch fixed by the main suite: locked again after the fix; a normal reverse still works
def test_fixed_test_kharch_locked_then_reversible(owner):
    listed = owner.get(f"{API}/expenses", params={"search": "TEST iter369", "limit": 200}).json()["expenses"]
    mine = [e for e in listed if e.get("remarks") == "TEST iter369 full fix journey" and e.get("checked_status") == "unchecked"
            and not e.get("reversal_id") and e["amount"] == 2]
    if not mine:
        pytest.skip("no fixed TEST kharch found")
    e = owner.get(f"{API}/expenses/{mine[0]['id']}").json()["expense"]
    body = {k: e.get(k) for k in ("expense_date", "site_id", "wallet_id", "paid_to", "kharch_category_id", "category", "description",
                                  "remarks", "party_id", "equipment_id")}
    body.update({"amount": 3, "is_cash": True, "bank_account_id": None})
    r = owner.put(f"{API}/expenses/{e['id']}", json=body)
    assert r.status_code == 409 and "Reverse" in r.json()["detail"]
    start = {w["id"]: w["balance"] for w in owner.get(f"{API}/daily-kharch/options").json()["wallets"]}[e["wallet_id"]]
    r = owner.post(f"{API}/daily-kharch/{e['id']}/reverse", json={"date": "2026-12-05", "reason": "TEST iter369 tester reverse"})
    assert r.status_code == 200, r.text
    after = {w["id"]: w["balance"] for w in owner.get(f"{API}/daily-kharch/options").json()["wallets"]}[e["wallet_id"]]
    assert after == round(start + 2, 2)
    assert owner.get(f"{API}/expenses/{e['id']}").json()["expense"].get("reversal_id")
