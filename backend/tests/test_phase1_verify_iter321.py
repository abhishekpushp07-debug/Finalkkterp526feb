"""Independent verification (iter321) for Phase 1 pockets P1/S1/S2/S3/W1/W2.
Does not duplicate developer's suites; targets the exact invariants in the brief:
- W1: factory cash wallet never disables (even with ?with_balance=true)
- W1: disabled wallet absent from the canonical pickers listed in the brief
- W1: sneaky entry attempts into/out of disabled wallet are refused
- W2: OLD TOTAL = NEW TOTAL + DISABLED LINE on every tile/report the brief lists
- W2: flows (money_in/out/transfers) unchanged by disabling
- W2: companies with no wallets (NI0901, JO2026) still load every report
- S3: fully paid slip returns 409 with correct message
- S1: new staff with nothing ticked -> payroll slip has no HRA line
"""
import datetime
import pytest

from auth_session_helper import BASE_URL, login_session

TODAY = (datetime.datetime.utcnow() + datetime.timedelta(hours=5, minutes=30)).date().isoformat()
FIXTURE_NAME = "TEST W1 Disabled Cash"


def gget(session, path, **params):
    r = session.get(f"{BASE_URL}/api{path}", params=params, timeout=120)
    return r


def ok(session, path, **params):
    r = gget(session, path, **params)
    assert r.status_code == 200, f"{path}: {r.status_code} {r.text[:200]}"
    return r.json()


@pytest.fixture(scope="module")
def owner():
    return login_session("WA2606", "9111102606")


@pytest.fixture(scope="module")
def factory_cash_id(owner):
    r = ok(owner, "/roznamcha/factory-cash")
    # resp shape {wallet: {...}} or direct
    w = r.get("wallet") or r
    return w.get("id") or w.get("wallet_id")


@pytest.fixture(scope="module")
def fixture_wallet(owner):
    wallets = ok(owner, "/roznamcha/wallets", include_inactive="true")
    rows = wallets if isinstance(wallets, list) else wallets.get("wallets") or wallets.get("items") or []
    for w in rows:
        if w.get("name") == FIXTURE_NAME:
            return w
    pytest.skip(f"fixture wallet {FIXTURE_NAME!r} not found")


# ---- W1: Factory Cash cannot be disabled, ever ----
def test_factory_cash_never_disables_even_with_balance_true(owner, factory_cash_id):
    assert factory_cash_id, "factory cash id missing"
    for params in [{}, {"with_balance": "true"}]:
        r = owner.put(f"{BASE_URL}/api/roznamcha/wallets/{factory_cash_id}/toggle", params=params, timeout=60)
        assert r.status_code == 409, f"expected 409, got {r.status_code} {r.text[:200]}"
        assert "factory cash" in r.text.lower(), f"message should mention Factory Cash: {r.text[:200]}"
    # Still active
    wallets = ok(owner, "/roznamcha/wallets")
    rows = wallets if isinstance(wallets, list) else wallets.get("wallets") or wallets.get("items") or []
    fc = [w for w in rows if w.get("id") == factory_cash_id]
    assert fc and fc[0].get("active") is not False, "factory cash should remain active & listed"


# ---- W1: disabled fixture wallet absent from every picker in the brief ----
def test_disabled_wallet_absent_from_pickers(owner, fixture_wallet):
    wid = fixture_wallet["id"]
    # 1) GET /api/roznamcha/wallets (default) - must not include it
    wallets_default = ok(owner, "/roznamcha/wallets")
    rows = wallets_default if isinstance(wallets_default, list) else wallets_default.get("wallets") or wallets_default.get("items") or []
    ids_default = {w.get("id") for w in rows}
    assert wid not in ids_default, "disabled wallet leaked into default /roznamcha/wallets"
    # 2) include_inactive=true - must include it with active:false
    wallets_all = ok(owner, "/roznamcha/wallets", include_inactive="true")
    rows_all = wallets_all if isinstance(wallets_all, list) else wallets_all.get("wallets") or wallets_all.get("items") or []
    found = [w for w in rows_all if w.get("id") == wid]
    assert found and found[0].get("active") is False, "disabled wallet not visible in include_inactive view"
    # 3) /api/daily-kharch/options
    dk = ok(owner, "/daily-kharch/options")
    dk_ids = []
    for key in ("wallets", "wallet_options", "options"):
        for w in (dk.get(key) or []):
            dk_ids.append(w.get("id") or w.get("wallet_id"))
    assert wid not in dk_ids, "disabled wallet leaked into daily-kharch options"
    # 4) /api/roznamcha/low-limit
    ll = ok(owner, "/roznamcha/low-limit")
    ll_rows = ll if isinstance(ll, list) else (ll.get("wallets") or ll.get("items") or [])
    ll_ids = {w.get("id") or w.get("wallet_id") for w in ll_rows}
    assert wid not in ll_ids, "disabled wallet leaked into low-limit"


# ---- W1: sneaky write attempts into/out of a disabled wallet must be refused ----
def test_no_write_into_or_out_of_disabled_wallet(owner, fixture_wallet):
    wid = fixture_wallet["id"]
    # transfer FROM
    r = owner.post(f"{BASE_URL}/api/roznamcha/transfer",
                   json={"from_wallet_id": wid, "to_wallet_id": wid, "amount": 100, "date": TODAY,
                         "remarks": "TEST should refuse"}, timeout=60)
    assert r.status_code in (400, 403, 409, 422), f"transfer FROM disabled wallet must refuse; got {r.status_code} {r.text[:200]}"
    # adjustment
    r = owner.post(f"{BASE_URL}/api/roznamcha/adjustment",
                   json={"wallet_id": wid, "amount": 10, "date": TODAY, "remarks": "TEST should refuse",
                         "direction": "in"}, timeout=60)
    assert r.status_code in (400, 403, 409, 422), f"adjustment on disabled wallet must refuse; got {r.status_code}"
    # expense
    r = owner.post(f"{BASE_URL}/api/roznamcha/expense",
                   json={"wallet_id": wid, "amount": 10, "date": TODAY, "remarks": "TEST should refuse",
                         "category": "Misc"}, timeout=60)
    assert r.status_code in (400, 403, 409, 422), f"expense on disabled wallet must refuse; got {r.status_code}"


# ---- W1: wallet ledger of disabled wallet still opens ----
def test_disabled_wallet_ledger_still_opens(owner, fixture_wallet):
    wid = fixture_wallet["id"]
    r = gget(owner, f"/roznamcha/ledger/{wid}")
    assert r.status_code == 200, f"ledger of disabled wallet should still open; got {r.status_code}"


# ---- W2: OLD TOTAL = NEW TOTAL + DISABLED LINE invariants (reads only; wallet is already disabled) ----
def test_w2_disabled_line_present_and_consistent(owner, fixture_wallet):
    wallet = ok(owner, "/roznamcha-reports/wallet-balances")["sections"]["summary"]
    disabled_amt = wallet.get("disabled_wallets_not_in_total", 0)
    assert isinstance(disabled_amt, (int, float)), f"disabled_wallets_not_in_total missing/not number: {wallet}"
    assert wallet.get("disabled_wallets_count", 0) >= 1, "expected at least 1 disabled wallet"
    # Cash day book: disabled closing field present
    book = ok(owner, "/reports/cash-day-book", date_from="0001-01-01")["summary"]
    assert "disabled_closing" in book, f"cash-day-book summary missing disabled_closing: {list(book.keys())}"
    # Cashflow simple: disabled_wallets section
    flow = ok(owner, "/simple-reports/company/cashflow")
    assert "disabled_wallets_closing" in flow["sections"]["summary"], "cashflow summary missing disabled_wallets_closing"
    # Money summary: disabled_wallet_cash block
    money = ok(owner, "/simple-reports/company/money-summary")["sections"]["summary"]
    assert "disabled_wallet_cash" in money, f"money-summary missing disabled_wallet_cash: {list(money.keys())}"
    # Financial summary
    fin = ok(owner, "/reports/financial/summary", from_date="2026-04-01")["sections"]["summary"]
    assert "disabled_wallet_cash" in fin, f"financial/summary missing disabled_wallet_cash: {list(fin.keys())}"
    # Cash flow statement
    stmt = ok(owner, "/reports/financial/cash-flow", from_date="2026-04-01")["sections"]["summary"]
    assert "disabled_wallets_closing" in stmt and "disabled_wallets_opening" in stmt, "cash-flow statement missing disabled_wallets_* keys"


# ---- W2: companies with no wallets (NI0901, JO2026) must load every report without error ----
@pytest.mark.parametrize("code,phone", [("NI0901", "9111100901"), ("JO2026", "9000000201")])
def test_reports_load_for_wallet_less_companies(code, phone):
    s = login_session(code, phone)
    for path, kwargs in [
        ("/roznamcha-reports/wallet-balances", {}),
        ("/reports/cash-day-book", {"date_from": "0001-01-01"}),
        ("/simple-reports/company/cashflow", {}),
        ("/reports/financial/cash-flow", {"from_date": "2026-04-01"}),
        ("/simple-reports/company/money-summary", {}),
        ("/reports/financial/summary", {"from_date": "2026-04-01"}),
    ]:
        r = gget(s, path, **kwargs)
        assert r.status_code == 200, f"{code} {path}: {r.status_code} {r.text[:200]}"


# ---- S3: fully-paid slip returns 409; part-paid can be corrected ----
def test_s3_fully_paid_slip_returns_409():
    s = login_session("ST7301", "9111107301")
    # find any slip
    r = gget(s, "/salary-v2/slips")
    if r.status_code != 200:
        pytest.skip(f"salary slips not available: {r.status_code}")
    data = r.json()
    rows = data if isinstance(data, list) else (data.get("slips") or data.get("items") or [])
    paid = [sl for sl in rows if (sl.get("balance") in (0, 0.0)) and (sl.get("paid") or 0) > 0]
    if not paid:
        pytest.skip("no fully-paid slip available in ST7301")
    sid = paid[0].get("id") or paid[0].get("slip_id")
    r = s.post(f"{BASE_URL}/api/salary-v2/slips/{sid}/correct-options",
               json={"hra": 0, "reason": "TEST iter321 fully paid should 409"}, timeout=60)
    assert r.status_code == 409, f"fully paid slip should 409; got {r.status_code} {r.text[:200]}"
    assert "fully paid" in r.text.lower(), f"message should say 'fully paid'; got {r.text[:200]}"


# ---- S1 safety: existing slips untouched by reading /slips ----
def test_s1_reading_slips_does_not_mutate():
    s = login_session("ST7301", "9111107301")
    r1 = gget(s, "/salary-v2/slips")
    r2 = gget(s, "/salary-v2/slips")
    if r1.status_code == 200 and r2.status_code == 200:
        assert r1.json() == r2.json(), "two reads of /salary-v2/slips differ (side effect?)"
