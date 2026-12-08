# iter441 READ-ONLY: 5 removed DISABLED dashboard endpoints now 404; v1 endpoints + CEO feature-flags still 200
import os
import pytest
import requests
from dotenv import dotenv_values

from tests.auth_session_helper import BASE_URL, login_session

D = f"{BASE_URL}/api/dashboard/company-report"
REMOVED = ["widget1_site_summary_v2", "current_status_contract_v1", "current_status_registry_v1",
           "current_status_v2", "current_status_contract_v2"]


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


@pytest.fixture(scope="module")
def ceo():
    env = dotenv_values("/app/backend/.env")
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"company_code": env["CEO_CODE"], "phone": env["CEO_PHONE"], "pin": ""}, timeout=60)
    if r.status_code != 200 or "token" not in r.json():
        pytest.skip(f"CEO login failed {r.status_code}")
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


# Removed endpoints answer 404 (route gone)
@pytest.mark.parametrize("name", REMOVED)
def test_removed_404(owner, name):
    r = owner.get(f"{D}/{name}", params={"site_id": "all"}, timeout=60)
    assert r.status_code == 404, (name, r.status_code, r.text[:200])


# Kept v1 endpoints still work
@pytest.mark.parametrize("name", ["current_status_v1", "summary_v1"])
def test_v1_ok(owner, name):
    r = owner.get(f"{D}/{name}", params={"site_id": "all"}, timeout=200)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    assert not d.get("error")
    assert "site_table" in d and "company_totals" in d
    assert isinstance(d["site_table"], list)


# CEO: /api/admin/feature-flags is a company resource (guard gives CEO 403 by design, guard unchanged); CEO uses /api/ceo/reports/feature-flags
def test_ceo_flags(ceo):
    a = ceo.get(f"{BASE_URL}/api/admin/feature-flags", timeout=60)
    print("CEO admin/feature-flags", a.status_code, a.text[:120])
    r = ceo.get(f"{BASE_URL}/api/ceo/reports/feature-flags", timeout=60)
    print("CEO ceo/reports/feature-flags", r.status_code, r.text[:200])
    assert r.status_code == 200, r.text[:300]


# Owner feature flags list
def test_feature_flags(owner):
    r = owner.get(f"{BASE_URL}/api/admin/feature-flags", timeout=60)
    assert r.status_code == 200, r.text[:300]
    body = str(r.json())
    for n in REMOVED:
        assert n not in body, f"flag for removed endpoint still listed: {n}"
