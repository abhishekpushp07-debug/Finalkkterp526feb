import os
import requests


# Iteration 106: LIVE auth verification for owner/employee login, me, and refresh.
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
OWNER_COMPANY_CODE = "ZZ3639"
OWNER_PHONE = "9792953639"
EMPLOYEE_PHONE = "9892953639"


def _login(company_code: str, phone: str):
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": company_code, "phone": phone},
        timeout=30,
    )
    return response


def test_live_owner_login_and_me_tenant_match():
    login_response = _login(OWNER_COMPANY_CODE, OWNER_PHONE)
    assert login_response.status_code == 200
    login_data = login_response.json()
    assert login_data["company"]["code"] == OWNER_COMPANY_CODE
    assert login_data["user"]["is_owner"] is True
    token = login_data["token"]
    assert isinstance(token, str) and len(token) > 20

    me_response = requests.get(
        f"{BASE_URL}/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    assert me_response.status_code == 200
    me_data = me_response.json()
    assert me_data["company"]["code"] == OWNER_COMPANY_CODE
    assert me_data["user"]["is_owner"] is True


def test_live_employee_login_and_me_role_non_owner():
    login_response = _login(OWNER_COMPANY_CODE, EMPLOYEE_PHONE)
    assert login_response.status_code == 200
    login_data = login_response.json()
    assert login_data["company"]["code"] == OWNER_COMPANY_CODE
    assert login_data["user"]["is_owner"] is False
    assert login_data["user"].get("designation") == "Accounts Manager"
    token = login_data["token"]
    assert isinstance(token, str) and len(token) > 20

    me_response = requests.get(
        f"{BASE_URL}/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    assert me_response.status_code == 200
    me_data = me_response.json()
    assert me_data["company"]["code"] == OWNER_COMPANY_CODE
    assert me_data["user"]["is_owner"] is False
    assert me_data["user"].get("designation") == "Accounts Manager"


def test_live_refresh_token_after_owner_login():
    login_response = _login(OWNER_COMPANY_CODE, OWNER_PHONE)
    assert login_response.status_code == 200
    token = login_response.json()["token"]

    refresh_response = requests.post(
        f"{BASE_URL}/api/auth/refresh",
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    assert refresh_response.status_code == 200
    refresh_data = refresh_response.json()
    assert isinstance(refresh_data.get("token"), str)
    assert len(refresh_data["token"]) > 20
