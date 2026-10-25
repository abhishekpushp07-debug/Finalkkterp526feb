"""Iteration 105 targeted auth regression tests.

# Modules/Features covered: login normalization for spaced/lowercase company code and tenant consistency via /auth/me.
"""

from dotenv import dotenv_values
import requests


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")


OWNER_PHONE = "9396144511"
APPROVED_EMP_PHONE = "9376129975"


def test_owner_login_with_spaced_lowercase_company_code():
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": "  te1475  ", "phone": OWNER_PHONE},
        headers={"Content-Type": "application/json"},
        timeout=30,
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["company"]["code"] == "TE1475"
    assert data["user"]["phone"] == OWNER_PHONE
    assert data["user"]["is_owner"] is True


def test_approved_employee_login_with_spaced_lowercase_company_code():
    response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": "  te1475  ", "phone": APPROVED_EMP_PHONE},
        headers={"Content-Type": "application/json"},
        timeout=30,
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["company"]["code"] == "TE1475"
    assert data["user"]["phone"] == APPROVED_EMP_PHONE
    assert data["user"]["is_owner"] is False


def test_auth_me_keeps_tenant_for_owner_session():
    login_response = requests.post(
        f"{BASE_URL}/api/auth/login",
        json={"company_code": "  te1475  ", "phone": OWNER_PHONE},
        headers={"Content-Type": "application/json"},
        timeout=30,
    )
    assert login_response.status_code == 200, login_response.text
    token = login_response.json()["token"]

    me_response = requests.get(
        f"{BASE_URL}/api/auth/me",
        headers={"Authorization": f"Bearer {token}"},
        timeout=30,
    )
    assert me_response.status_code == 200, me_response.text
    me_data = me_response.json()
    assert me_data["company"]["code"] == "TE1475"
    assert me_data["user"]["phone"] == OWNER_PHONE
