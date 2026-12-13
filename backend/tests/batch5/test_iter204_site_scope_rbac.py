# Iteration 204: read-only RBAC probes for Detailed Reports site scope + Other Expenses summary (FU1750)
import sys
import pytest

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL  # noqa: E402

SITE_A = "784cea58"
SITE_B = "773bec4c-ef2f-417a-a70d-353efdfb07d7"
ENDPOINTS = ["bills", "payments", "challans", "roznamcha", "other-income", "inventory-transactions", "total-expense"]
P = {"date_from": "2026-04-01", "date_to": "2026-12-31", "limit": 200}   # list pages are 200 at most now


@pytest.fixture(scope="module")
def owner():
    return login_session("FU1750", "9017532522")


@pytest.fixture(scope="module")
def va():
    return login_session("FU1750", "9017532602")


@pytest.fixture(scope="module")
def vb():
    return login_session("FU1750", "9017532603")


def _site_ids(owner):
    r = owner.get(f"{BASE_URL}/api/sites")
    assert r.status_code == 200
    data = r.json()
    data = data.get("sites", data) if isinstance(data, dict) else data
    return {s["id"]: s["name"] for s in data}


def _site_a_full(owner):
    return [k for k in _site_ids(owner) if k.startswith(SITE_A)][0]


def _rows(data):
    """Detail cards; Other Expenses (source-positions contract, 2026-12-07) lists its source rows and site lines instead."""
    return data["cards"] if "cards" in data else data["sections"]["sources"] + data["by_site"]


# Site-only viewer default scope: only own site (or no site) on every card
@pytest.mark.parametrize("ep", ENDPOINTS)
def test_viewer_a_default_scope(va, owner, ep):
    a = _site_a_full(owner)
    r = va.get(f"{BASE_URL}/api/detailed-reports/{ep}", params=P)
    assert r.status_code == 200, r.text[:300]
    cards = _rows(r.json())
    bad = [c.get("site_id") for c in cards if c.get("site_id") and c.get("site_id") != a]
    assert not bad, f"{ep}: foreign sites {set(bad)}"


@pytest.mark.parametrize("ep", ENDPOINTS)
def test_viewer_a_siteB_forbidden(va, ep):
    r = va.get(f"{BASE_URL}/api/detailed-reports/{ep}", params={**P, "sites": SITE_B})
    assert r.status_code == 403, f"{ep}: {r.status_code} {r.text[:200]}"


@pytest.mark.parametrize("ep", ENDPOINTS)
def test_viewer_b_default_scope_and_siteA_forbidden(vb, owner, ep):
    a = _site_a_full(owner)
    r = vb.get(f"{BASE_URL}/api/detailed-reports/{ep}", params=P)
    assert r.status_code == 200, r.text[:300]
    bad = [c.get("site_id") for c in _rows(r.json()) if c.get("site_id") and c.get("site_id") != SITE_B]
    assert not bad, f"{ep}: foreign sites {set(bad)}"
    r2 = vb.get(f"{BASE_URL}/api/detailed-reports/{ep}", params={**P, "sites": a})
    assert r2.status_code == 403, f"{ep}: {r2.status_code}"


# Owner sees union >= viewer counts
@pytest.mark.parametrize("ep", ["bills", "payments", "challans"])
def test_owner_sees_all(owner, va, vb, ep):
    o = owner.get(f"{BASE_URL}/api/detailed-reports/{ep}", params=P).json()["total"]
    a = va.get(f"{BASE_URL}/api/detailed-reports/{ep}", params=P).json()["total"]
    b = vb.get(f"{BASE_URL}/api/detailed-reports/{ep}", params=P).json()["total"]
    assert o >= a + b and o > 0, (o, a, b)


# Salary payments: single-site viewer hides multi-site payroll; owner sees more or equal
def test_salary_payments_scope(owner, va, vb):
    o = owner.get(f"{BASE_URL}/api/detailed-reports/salary-payments", params=P).json()
    a = va.get(f"{BASE_URL}/api/detailed-reports/salary-payments", params=P)
    b = vb.get(f"{BASE_URL}/api/detailed-reports/salary-payments", params=P)
    print("salary owner/a/b", o["total"], a.status_code, a.json().get("total"), b.status_code, b.json().get("total"))
    assert a.status_code == 200 and b.status_code == 200
    assert o["total"] >= a.json()["total"]


# Other expenses summary site scoping
def test_other_expenses_summary_scope(va, vb, owner):
    r = va.get(f"{BASE_URL}/api/other-expenses/summary", params={"site_id": SITE_B})
    assert r.status_code == 403
    r = va.get(f"{BASE_URL}/api/other-expenses/summary")
    assert r.status_code == 200
    names = [x.get("site") for x in r.json().get("by_site", [])]
    print("viewer A by_site", names)
    assert all(n == "Full175 Site A" for n in names), names
    r = vb.get(f"{BASE_URL}/api/other-expenses/summary", params={"site_id": _site_a_full(owner)})
    assert r.status_code == 403
    names_b = [x.get("site") for x in vb.get(f"{BASE_URL}/api/other-expenses/summary").json().get("by_site", [])]
    print("viewer B by_site", names_b)
    assert all(n == "Full175 Site B" for n in names_b), names_b
    names_o = [x.get("site") for x in owner.get(f"{BASE_URL}/api/other-expenses/summary").json().get("by_site", [])]
    print("owner by_site", names_o)
    assert len(set(names_o)) >= 2


# P2 deals: viewer sees 0 (office-only deals); owner sees 3
def test_p2_deals_scope(owner, va):
    o = owner.get(f"{BASE_URL}/api/detailed-reports/p2-deals", params=P).json()
    assert o["total"] == 3
    a = va.get(f"{BASE_URL}/api/detailed-reports/p2-deals", params=P)
    print("viewer A p2", a.status_code, a.text[:200])
    assert a.status_code in (200, 403)
    if a.status_code == 200:
        assert a.json()["total"] == 0
    e = owner.get(f"{BASE_URL}/api/detailed-reports/p2-deals", params={**P, "txn_type": "expenses"}).json()
    print("expenses", e["total"], [(c.get("amount"), c.get("txn_type_display")) for c in e["cards"]])
    assert e["total"] == 4
    c = owner.get(f"{BASE_URL}/api/detailed-reports/p2-deals", params={"date_from": "2026-08-05", "date_to": "2026-08-07"}).json()
    assert c["total"] == 1 and c["cards"][0]["deal_no"].startswith("P200003")
