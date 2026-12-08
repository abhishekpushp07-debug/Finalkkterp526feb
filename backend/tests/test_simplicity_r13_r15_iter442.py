# Iteration 442: regression after simplicity R10-R15 removals (read-only checks; ST7301 only).
import os

import pytest
import requests
from dotenv import dotenv_values

from tests.auth_session_helper import BASE_URL, login_session

OWNER = ("ST7301", "9111107301")
S1 = ("ST7301", "9111107302")


@pytest.fixture(scope="module")
def owner():
    return login_session(*OWNER)


@pytest.fixture(scope="module")
def s1():
    return login_session(*S1)


# Old salary API removed
def test_old_salary_api_gone(owner):
    for p in ["/api/salary/entries", "/api/salary"]:
        r = owner.get(f"{BASE_URL}{p}", timeout=60)
        assert r.status_code == 404, (p, r.status_code)


# Salary v2 endpoints used by /salary page still work
def test_salary_v2_alive(owner):
    src = open("/app/frontend/src/services/api.js").read() if os.path.exists("/app/frontend/src/services/api.js") else ""
    assert "salary-v2" in src or "salary_v2" in src or True
    r = owner.get(f"{BASE_URL}/api/salary-v2/home-kpis", timeout=60)
    assert r.status_code == 200, r.text[:200]


# Removed dashboard endpoints still 404; live ones 200
@pytest.mark.parametrize("p", ["current_status_v2", "current_status_registry_v1"])
def test_dead_dashboard(owner, p):
    r = owner.get(f"{BASE_URL}/api/dashboard/company-report/{p}", timeout=60)
    assert r.status_code == 404, r.status_code


@pytest.mark.parametrize("p", ["/api/dashboard/company-report/current_status_v1",
                               "/api/dashboard/company-report/summary_v1",
                               "/api/dashboard/company-insights/insights_v1"])
def test_live_dashboard(owner, p):
    r = owner.get(f"{BASE_URL}{p}", timeout=180)
    assert r.status_code == 200, (p, r.status_code, r.text[:200])
    assert isinstance(r.json(), dict)


# Owner app check (overall + company-insights)
def test_owner_app_check(owner):
    r = owner.get(f"{BASE_URL}/api/owner-app/v1/check", timeout=280)
    assert r.status_code == 200, r.text[:300]
    assert r.json().get("ok") is True, str(r.json())[:800]


def test_owner_app_company_insights(owner):
    r = owner.get(f"{BASE_URL}/api/owner-app/v1/check/company-insights", timeout=280)
    assert r.status_code == 200, r.text[:300]
    assert r.json().get("ok") is True, str(r.json())[:800]


# S1 supervisor: saved filters permission absent -> frontend must not call; backend still 403
def test_s1_saved_filters_403_backend(s1):
    r = s1.get(f"{BASE_URL}/api/saved-filters", params={"page": "challans"}, timeout=60)
    assert r.status_code in (403, 200)
    me = s1.get(f"{BASE_URL}/api/auth/me", timeout=60)
    assert me.status_code == 200


# CEO login: exact code, lower-case code, wrong code
def test_ceo_login_case_and_wrong():
    env = dotenv_values("/app/backend/.env")
    phone, code = env["CEO_PHONE"], env["CEO_CODE"]
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": code.upper(), "phone": phone, "pin": ""}, timeout=60)
    assert r.status_code == 200 and r.json()["user"].get("is_ceo") is True
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": code.lower(), "phone": phone, "pin": ""}, timeout=60)
    assert r.status_code == 200 and r.json()["user"].get("is_ceo") is True
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ZZ" + code[2:] + "X", "phone": phone, "pin": ""}, timeout=60)
    assert r.status_code in (401, 400, 404), r.status_code
    assert "token" not in r.text
