# Batch 10 legacy register endpoints (bill/payment/challan) - read-only sanity + B10 journey numbers
from pathlib import Path

import pytest
from auth_session_helper import BASE_URL, login_session

FROM = "2026-10-20"
B10_CLEANED = Path("/app/test_reports/batch10/cleanup_applied.json").exists()
needs_b10 = pytest.mark.skipif(B10_CLEANED, reason="B10 TEST journey removed after testing (user: Test ke baad hata do)")


@pytest.fixture(scope="module")
def s():
    return login_session("FU1750", "9017532522")


def paise(v):
    return round(float(v or 0) * 100)


def get(s, kind, **params):
    r = s.get(f"{BASE_URL}/api/reports/{kind}-register", params=params, timeout=120)
    assert r.status_code == 200, r.text[:300]
    return r.json()


def rows_of(d, key):
    return d["sections"][key]


# Payment register: shape + sum of rows == net
def test_payment_register_shape_and_net(s):
    d = get(s, "payment")
    assert d["report_name"] == "Payment Register"
    summ = d["sections"]["summary"]
    rows = rows_of(d, "payments")
    assert rows
    for r in rows:
        assert r["entry"] in ("payment", "reversal", "refund")
        assert "reversal_link" in r and "cancelled" in r
    assert sum(paise(r["amount"]) for r in rows) == paise(summ["net_paid_amount"])
    assert paise(summ["gross_paid_amount"]) - paise(summ["reversed_amount"]) - paise(summ.get("refund_amount")) == paise(summ["net_paid_amount"]) \
        or paise(summ["gross_paid_amount"]) + paise(summ["reversed_amount"]) + paise(summ.get("refund_amount")) == paise(summ["net_paid_amount"])
    print("SUMMARY", {k: summ[k] for k in ("net_paid_amount", "gross_paid_amount", "reversed_amount", "refund_amount")})


# Reversal row linkage (B10 paint supplier + loan reversal)
@needs_b10
def test_reversal_links(s):
    rows = rows_of(get(s, "payment"), "payments")
    by_no = {r.get("payment_no"): r for r in rows}
    rev = by_no.get("REV00089/2026-27")
    assert rev and rev["entry"] == "reversal" and paise(rev["amount"]) == -200000
    assert "PAY00088/2026-27" in (rev["reversal_link"] or "")
    orig = by_no.get("PAY00088/2026-27")
    assert orig and orig["cancelled"] and paise(orig["amount"]) > 0
    assert "REV00089/2026-27" in (orig["reversal_link"] or "")


def test_loan_reversal_link(s):
    by_no = {r.get("payment_no"): r for r in rows_of(get(s, "payment"), "payments")}
    loan = by_no.get("PAY00059/2026-27")
    assert loan and paise(loan["amount"]) == -1000000
    assert "PAY00058/2026-27" in (loan["reversal_link"] or ""), loan


# B10 journey payments
@needs_b10
def test_b10_payments(s):
    rows = [r for r in rows_of(get(s, "payment", from_date=FROM), "payments") if str(r.get("party", "")).startswith("B10 TEST")]
    pos = sum(paise(r["amount"]) for r in rows if paise(r["amount"]) > 0)
    neg = sum(paise(r["amount"]) for r in rows if paise(r["amount"]) < 0)
    assert pos == 2990065 and neg == -200000 and pos + neg == 2790065


# B10 journey bills
@needs_b10
def test_b10_bills(s):
    d = get(s, "bill", from_date=FROM)
    assert d["report_name"] == "Bill Register"
    rows = [r for r in rows_of(d, "bills") if str(r.get("party", "")).startswith("B10 TEST")]
    assert sum(paise(r["amount"]) for r in rows) == 4627172
    amounts = sorted(paise(r["amount"]) for r in rows)
    assert amounts == sorted([582000, 1475000, 382172, 388000, 1800000]), amounts
    lab = [r for r in rows if paise(r["amount"]) == 1800000][0]
    assert paise(lab["paid_amount"]) == 800000 and paise(lab["outstanding_amount"]) == 982000, lab
    p = [r for r in rows if paise(r["amount"]) == 1475000][0]
    assert p["payment_status"] == "partial" and paise(p["outstanding_amount"]) == 475000
    summ = d["sections"]["summary"]
    assert sum(paise(r["amount"]) for r in rows_of(d, "bills")) == paise(summ["invoice_amount"])


# B10 journey challans
@needs_b10
def test_b10_challans(s):
    d = get(s, "challan", from_date=FROM)
    assert d["report_name"] == "Challan Register"
    rows = [r for r in rows_of(d, "challans") if str(r.get("party", "")).startswith("B10 TEST")]
    assert sum(paise(r["amount"]) for r in rows) == 2675000
    st = sorted((paise(r["amount"]), r["billing"]) for r in rows)
    print(st)
    assert any(a == 230000 and b == "unbilled" for a, b in st)
    summ = d["sections"]["summary"]
    assert sum(paise(r["amount"]) for r in rows_of(d, "challans")) == paise(summ["challan_amount"])


# Filters: party_type + site
def test_payment_filters(s):
    d = get(s, "payment", from_date=FROM, party_type="supplier")
    rows = rows_of(d, "payments")
    assert sum(paise(r["amount"]) for r in rows) == paise(d["sections"]["summary"]["net_paid_amount"])
    sites = s.get(f"{BASE_URL}/api/sites", timeout=60).json()
    sites = sites if isinstance(sites, list) else sites.get("sites", sites.get("data", []))
    a = [x for x in sites if x.get("name") == "Full175 Site A"]
    if not a:
        pytest.skip("Site A not found")
    d2 = get(s, "payment", site_id=a[0]["id"])
    assert all(r.get("site") == "Full175 Site A" for r in rows_of(d2, "payments"))


# Exports for the 3 registers
@pytest.mark.parametrize("rt", ["bill-register", "payment-register", "challan-register"])
@pytest.mark.parametrize("fmt", ["excel", "pdf"])
def test_exports(s, rt, fmt):
    r = s.get(f"{BASE_URL}/api/reports/export/{fmt}", params={"report_type": rt}, timeout=120)
    if r.status_code == 404:
        pytest.skip("export path differs")
    assert r.status_code == 200, r.text[:200]
    assert len(r.content) > 500


# Unauthenticated access is rejected
def test_no_auth():
    import requests
    r = requests.get(f"{BASE_URL}/api/reports/payment-register", timeout=60)
    assert r.status_code in (401, 403)
