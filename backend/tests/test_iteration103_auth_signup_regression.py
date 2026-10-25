"""Iteration 103 auth/signup regression tests (real preview API).

# Modules/Features covered: auth signup/login/me/refresh, pending-approval flow, and auth hardening checks.
"""

import os
import random
import string
from pathlib import Path
from uuid import uuid4

import pytest
import requests
from dotenv import dotenv_values


BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")


def _record_identity(code, phone, name, role, status):
    path = Path('/app/memory/test_credentials.md')
    text = path.read_text()
    row = f'| {name} | {code} | {phone} | {role} | {status} |'
    marker = f'| {code} | {phone} |'
    if any(marker in line for line in text.splitlines()):
        text = '\n'.join(row if marker in line else line for line in text.splitlines()) + '\n'
    else:
        heading = '## Auth regression reruns (fictional preview only)'
        if heading not in text:
            text += '\n\n' + heading + '\n\n| Name | Company code | Phone | Role | Status |\n|---|---|---|---|---|\n'
        text += row + '\n'
    path.write_text(text)


def _rand_digits(n: int = 4) -> str:
    return "".join(random.choices(string.digits, k=n))


def _rand_phone() -> str:
    return "93" + "".join(random.choices(string.digits, k=8))


@pytest.fixture(scope="module")
def api_client():
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="module")
def auth_state():
    suffix = "".join(random.choices(string.ascii_uppercase, k=2))
    owner_digits = _rand_digits(4)
    company_name = f"TestVerifier {suffix}"
    expected_prefix = "TE"  # from 'TestVerifier'
    return {
        "company_name": company_name,
        "owner_name": f"Owner {suffix}",
        "owner_digits_4": owner_digits,
        "owner_phone": _rand_phone(),
        "expected_code": f"{expected_prefix}{owner_digits}",
        "employee_phone": _rand_phone(),
    }


class TestAuthSignupRegression:
    def test_company_signup_success_and_code_shape(self, api_client, auth_state):
        response = api_client.post(
            f"{BASE_URL}/api/auth/signup/company",
            json={
                "company_name": auth_state["company_name"],
                "phone": auth_state["owner_phone"],
                "owner_name": auth_state["owner_name"],
                "owner_digits_4": auth_state["owner_digits_4"],
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["company_code"] == auth_state["expected_code"]
        assert len(data["company_code"]) == 6
        assert isinstance(data.get("token"), str) and len(data["token"]) > 20
        auth_state["owner_token"] = data["token"]
        auth_state["company_code"] = data["company_code"]
        _record_identity(data["company_code"], auth_state["owner_phone"], auth_state["owner_name"], 'owner', 'Created through preview signup API')

    def test_login_owner_and_verify_company(self, api_client, auth_state):
        response = api_client.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": auth_state["company_code"], "phone": auth_state["owner_phone"]},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["company"]["code"] == auth_state["company_code"]
        assert data["user"]["phone"] == auth_state["owner_phone"]
        assert data["user"]["is_owner"] is True
        auth_state["owner_login_token"] = data["token"]
        auth_state["owner_id"] = data["user"]["id"]

    def test_auth_me_owner_tenant(self, api_client, auth_state):
        response = api_client.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {auth_state['owner_login_token']}"},
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["company"]["code"] == auth_state["company_code"]
        assert data["user"]["id"] == auth_state["owner_id"]

    def test_duplicate_company_code_rejected(self, api_client, auth_state):
        response = api_client.post(
            f"{BASE_URL}/api/auth/signup/company",
            json={
                "company_name": auth_state["company_name"],
                "phone": _rand_phone(),
                "owner_name": "Dup Owner",
                "owner_digits_4": auth_state["owner_digits_4"],
            },
        )
        assert response.status_code == 400
        assert "already taken" in response.json().get("detail", "").lower()

    def test_duplicate_owner_phone_rejected(self, api_client, auth_state):
        response = api_client.post(
            f"{BASE_URL}/api/auth/signup/company",
            json={
                "company_name": "TestVerifier Next",
                "phone": auth_state["owner_phone"],
                "owner_name": "Dup Phone Owner",
                "owner_digits_4": _rand_digits(4),
            },
        )
        assert response.status_code == 400
        assert "phone" in response.json().get("detail", "").lower()

    def test_employee_signup_with_lowercase_and_whitespace_code(self, api_client, auth_state):
        response = api_client.post(
            f"{BASE_URL}/api/auth/signup/employee",
            json={
                "company_code": f"  {auth_state['company_code'].lower()}  ",
                "phone": auth_state["employee_phone"],
                "name": "Emp Pending",
            },
        )
        assert response.status_code == 200, response.text
        data = response.json()
        assert data["status"] == "pending"
        auth_state["employee_user_id"] = data["user_id"]
        _record_identity(auth_state["company_code"], auth_state["employee_phone"], 'Emp Pending', 'non-admin employee', 'Pending approval')

    def test_pending_employee_login_blocked_403(self, api_client, auth_state):
        response = api_client.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": auth_state["company_code"], "phone": auth_state["employee_phone"]},
        )
        assert response.status_code == 403
        assert "pending" in response.json().get("detail", "").lower()

    def test_owner_approves_employee_non_admin_designation(self, api_client, auth_state):
        designation_res = api_client.get(
            f"{BASE_URL}/api/designations",
            headers={"Authorization": f"Bearer {auth_state['owner_login_token']}"},
        )
        assert designation_res.status_code == 200, designation_res.text
        designations = designation_res.json().get("designations", [])
        non_admin = next((d for d in designations if not d.get("is_admin")), None)
        assert non_admin is not None

        approve_res = api_client.post(
            f"{BASE_URL}/api/users/approve",
            headers={"Authorization": f"Bearer {auth_state['owner_login_token']}"},
            json={
                "user_id": auth_state["employee_user_id"],
                "designation_id": non_admin["id"],
                "assigned_site_ids": [],
            },
        )
        assert approve_res.status_code == 200, approve_res.text
        auth_state["employee_designation"] = non_admin["name"]
        _record_identity(auth_state["company_code"], auth_state["employee_phone"], 'Emp Pending', 'non-admin employee', 'Approved via official API')

    def test_employee_login_refresh_and_auth_me(self, api_client, auth_state):
        login_res = api_client.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": auth_state["company_code"], "phone": auth_state["employee_phone"]},
        )
        assert login_res.status_code == 200, login_res.text
        login_data = login_res.json()
        assert login_data["user"]["is_owner"] is False
        assert login_data["user"]["is_admin"] is False
        assert login_data["user"]["designation"] == auth_state["employee_designation"]
        employee_token = login_data["token"]
        auth_state["employee_token"] = employee_token

        refresh_res = api_client.post(
            f"{BASE_URL}/api/auth/refresh",
            headers={"Authorization": f"Bearer {employee_token}"},
            json={},
        )
        assert refresh_res.status_code == 200, refresh_res.text
        refreshed_token = refresh_res.json().get("token")
        assert isinstance(refreshed_token, str) and len(refreshed_token) > 20

        me_res = api_client.get(
            f"{BASE_URL}/api/auth/me",
            headers={"Authorization": f"Bearer {refreshed_token}"},
        )
        assert me_res.status_code == 200, me_res.text
        me_data = me_res.json()
        assert me_data["company"]["code"] == auth_state["company_code"]
        assert me_data["user"]["phone"] == auth_state["employee_phone"]

    def test_wrong_credentials_and_short_code(self, api_client, auth_state):
        wrong_phone = api_client.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": auth_state["company_code"], "phone": "9000000999"},
        )
        assert wrong_phone.status_code == 401
        assert "invalid credentials" in wrong_phone.json().get("detail", "").lower()

        short_code = api_client.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": "AB12", "phone": auth_state["owner_phone"]},
        )
        assert short_code.status_code == 401

    def test_fastapi_422_detail_array_shape(self, api_client):
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={"company_code": "AA0000"})
        assert response.status_code == 422
        detail = response.json().get("detail")
        assert isinstance(detail, list)
        assert isinstance(detail[0].get("msg"), str)

    def test_bearer_cors_preflight_and_actual_response(self, api_client, auth_state):
        # Existing phone/code auth uses explicit Bearer tokens, not app cookies.
        # A Cloudflare cookie or a library bcrypt hash is NOT evidence of this
        # application's authentication contract.
        options = api_client.options(
            f"{BASE_URL}/api/auth/login",
            headers={
                "Origin": BASE_URL,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "authorization,content-type",
            },
        )
        assert options.status_code == 200
        response = api_client.post(
            f"{BASE_URL}/api/auth/refresh",
            headers={"Origin": BASE_URL, "Authorization": f"Bearer {auth_state['owner_login_token']}"}, json={},
        )
        assert response.status_code == 200, response.text
        for result in (options, response):
            assert result.headers.get('access-control-allow-origin') in ('*', BASE_URL)
            assert result.headers.get('access-control-allow-credentials', '').lower() != 'true'

    def test_documented_rate_limiter_threshold_and_recovery(self, monkeypatch):
        # Deterministic UNIT test, separate Python-process state. Never issue a
        # burst to the live/preview gateway or invent a five-failure policy.
        from routers import auth as router
        from fastapi import HTTPException
        key = 'unit-auth-' + uuid4().hex
        clock = [1000.0]
        monkeypatch.setattr(router.time, 'time', lambda: clock[0])
        try:
            assert router.RATE_LIMIT_MAX == 10
            for _ in range(router.RATE_LIMIT_MAX):
                router._check_rate_limit(key)
            with pytest.raises(HTTPException) as exc:
                router._check_rate_limit(key)
            assert exc.value.status_code == 429
            clock[0] += router.LOCKOUT_DURATION + 1
            router._check_rate_limit(key)
        finally:
            router._rate_limit_store.pop(key, None)
            router._lockout_store.pop(key, None)
