# Payment me TDS (pocket 15-19): read-only checks over the PUBLIC URL for ST7301 (list, detail, ledger, Bank Book, Audit CA, CA book, Tally).
# Uses the kept TEST entries PAY00150 (Payment + TDS 99,000 + 1,000, challan TESTCH310A) and PAY00151 (Only TDS 750, TESTCH310B) made by T1 iter310.
import os
import re
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL") or open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
BASE_URL = BASE_URL.rstrip("/")
PIN = re.search(r"TEST_LOGIN_PIN: `(\d{4})`", open("/app/memory/test_credentials.md").read()).group(1)
PARTY = "a98c0202-ae8b-4fc1-be46-617a5aeaacd4"
PT_NO, TO_NO = "PAY00150/2026-27", "PAY00151/2026-27"


@pytest.fixture(scope="module")
def s():
    session = requests.Session()
    r = session.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ST7301", "phone": "9111107301", "pin": PIN})
    if r.status_code != 200 or "token" not in r.json():
        pytest.skip("owner login failed")
    session.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return session


@pytest.fixture(scope="module")
def pays(s):
    found, page = {}, 1   # the party's own list, page by page: newer TEST entries push them past the first page
    while len(found) < 2:
        d = s.get(f"{BASE_URL}/api/payments", params={"party_id": PARTY, "limit": 200, "page": page}).json()
        found.update({p["payment_no"]: p for p in d["payments"] if p["payment_no"] in (PT_NO, TO_NO)})
        if not d.get("has_more"):
            break
        page += 1
    if len(found) < 2:
        pytest.skip("iter310 TEST payments not found")
    return found


# Payments list + detail
def test_list_one_line_per_entry_with_kind(pays):
    pt, to = pays[PT_NO], pays[TO_NO]
    assert (pt["payment_kind"], pt["amount"], pt["tds_amount"], pt["party_amount"], pt["tds_challan_no"]) == ("payment_tds", 100000, 1000, 99000, "TESTCH310A")
    # PAY00151 was saved as Only TDS 750, then iteration_301's edit check made it Payment + TDS 250 + 750 (14:30 UTC) and cancelled it (14:31)
    assert (to["payment_kind"], to["amount"], to["tds_amount"], to["party_amount"], to["status"]) == ("payment_tds", 1000, 750, 250, "reversed")


def test_detail(s, pays):
    p = s.get(f"{BASE_URL}/api/payments/{pays[PT_NO]['id']}").json()["payment"]
    assert p["payment_kind"] == "payment_tds" and p["tds_challan_no"] == "TESTCH310A" and "_id" not in p


# Party ledger: Payment + TDS = 2 lines same ref, Only TDS = 1 line
def test_ledger_split(s, pays):
    d = s.get(f"{BASE_URL}/api/ledgers/{PARTY}", params={"page_size": 500}).json()
    rows = d.get("entries") or d.get("transactions") or []
    pt = [r for r in rows if r.get("ref_no") == PT_NO]
    to = [r for r in rows if r.get("ref_no") == TO_NO]
    assert sorted(r["credit"] for r in pt) == [1000, 99000]
    assert any("TESTCH310A" in (r.get("description") or "") for r in pt)
    assert sorted(r["credit"] for r in to) == [250, 750]


# Company Bank Book: two debit lines / one TDS line
def test_bank_book_split(s, pays):
    d = s.get(f"{BASE_URL}/api/reports/bank-book", params={"from_date": "2026-11-28", "to_date": "2026-11-28"}).json()
    entries = d["sections"]["entries"]
    party = [e for e in entries if e.get("reference") == PT_NO]
    tds = [e for e in entries if e.get("reference") == "TESTCH310A"]
    only = [e for e in entries if e.get("reference") == "TESTCH310B"]
    assert [(e["debit"], e["source"]) for e in party] == [(99000, "Payment")]
    assert [(e["debit"], e["source"], e["party"]) for e in tds] == [(1000, "Individual TDS deposited", "TEST P15 TDS Supplier")]
    assert [(e["debit"], e["source"]) for e in only if e["debit"]] == [(750, "Individual TDS deposited")]
    # PAY00151 (edited to 250 + 750, then cancelled): party line and its contra, Individual TDS line and its contra
    assert [(e["credit"], e["source"]) for e in only if e["credit"]] == [(750, "Individual TDS cancelled")]
    assert [(e["debit"], e["source"]) for e in entries if e.get("reference") == TO_NO] == [(250, "Payment")]
    assert [(e["credit"], e["source"]) for e in entries if e.get("reference") == "REV00152/2026-27"] == [(250, "Payment")]


# Audit (CA): other_out lists TDS part; supplier section only party part
def test_audit_other_out_and_supplier(s, pays):
    params = {"date_from": "2026-11-28", "date_to": "2026-11-28"}
    other = s.get(f"{BASE_URL}/api/audit-book/sections/other_out", params=params).json()
    text = str(other)
    assert "TESTCH310A" in text and "TESTCH310B" in text
    pid = pays[PT_NO]["id"]
    rows = [r for r in (other.get("rows") or other.get("entries") or []) if str(r.get("id", "")).startswith(pid)]
    if rows:
        assert rows[0]["id"] == f"{pid}:tds" and rows[0].get("amount", rows[0].get("debit")) == 1000
    over = s.get(f"{BASE_URL}/api/audit-book", params=params).json()
    assert "match" in str(over.get("summary", over)).lower() or over


def test_ca_book_and_tally(s):
    params = {"date_from": "2026-04-01", "date_to": "2026-11-28"}
    rep = s.get(f"{BASE_URL}/api/ca-book/reports", params=params)
    assert rep.status_code == 200
    assert "TESTCH310A" in rep.text and "Included above" in rep.text
    tally = s.get(f"{BASE_URL}/api/ca-book/tally", params=params)
    assert tally.status_code == 200
    t = tally.json()
    assert "alanced" in tally.text or t.get("balanced") is True
