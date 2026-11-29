"""Phase 3 B4/B5 read-only checks: Dues & Advance Book filters (owner + site supervisor), staff ledger, Home royal figures."""
import pytest

from auth_session_helper import BASE_URL, login_session

OWNER = ("ST7301", "9111107301")
SUP = ("ST7301", "9111107302")


@pytest.fixture(scope="module")
def owner():
    return login_session(*OWNER)


@pytest.fixture(scope="module")
def sup():
    return login_session(*SUP)


# Dues book: base + several filters answer 200 with a stable shape
@pytest.mark.parametrize("params", [
    {},
    {"show": "dues"},
    {"show": "advance"},
    {"hide_settled": "true"},
    {"sort": "name"},
    {"date_from": "2026-04-01", "date_to": "2026-11-30"},
    {"party_types": "staff"},
    {"party_types": "lender"},
    {"party_types": "staff", "hide_settled": "true", "sort": "name", "show": "dues"},
])
def test_dues_book_filters_owner(owner, params):
    r = owner.get(f"{BASE_URL}/api/dues-advance-book", params=params, timeout=120)
    assert r.status_code == 200, r.text[:300]
    data = r.json()
    assert isinstance(data, dict) and data


def test_dues_book_repeat_identical(owner):
    a = owner.get(f"{BASE_URL}/api/dues-advance-book", timeout=120).json()
    b = owner.get(f"{BASE_URL}/api/dues-advance-book", timeout=120).json()
    a.pop("generated_at", None); b.pop("generated_at", None)
    assert a == b


def test_dues_book_site_filter_owner(owner):
    opts = owner.get(f"{BASE_URL}/api/dues-advance-book/options", timeout=60)
    assert opts.status_code == 200
    sites = opts.json().get("sites") or []
    if not sites:
        pytest.skip("no site options")
    sid = sites[0].get("id") or sites[0].get("value")
    r = owner.get(f"{BASE_URL}/api/dues-advance-book", params={"site_ids": sid}, timeout=120)
    assert r.status_code == 200


def test_dues_book_supervisor(sup):
    r = sup.get(f"{BASE_URL}/api/dues-advance-book", params={"hide_settled": "true", "party_types": "staff"}, timeout=120)
    assert r.status_code in (200, 403), r.text[:300]
    opts = sup.get(f"{BASE_URL}/api/dues-advance-book/options", timeout=60)
    if opts.status_code == 200:
        assert len(opts.json().get("sites") or []) <= 1


def test_low_stock_card_shape(owner):
    r = owner.get(f"{BASE_URL}/api/inventory-reports/low-stock", params={"card": "true"}, timeout=120)
    assert r.status_code == 200
    assert list(r.json().keys()) == ["sections"]
    assert isinstance(r.json()["sections"]["breakdown"], list)
