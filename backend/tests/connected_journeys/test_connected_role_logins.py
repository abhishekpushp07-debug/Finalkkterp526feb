"""Connected journeys role access smoke checks (API-level)."""

import time

import requests


from dotenv import dotenv_values

BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")


def _login(company_code: str, phone: str):
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login", json={"company_code": company_code, "phone": phone}, timeout=60)
    assert r.status_code == 200, f"Login failed for {phone}: {r.status_code} {r.text[:200]}"
    token = r.json()["token"]
    s.headers.update({"Authorization": f"Bearer {token}"})
    return s


def test_connected_roles_can_login_and_fetch_profile():
    # Internal cast accounts created during connected journey setup
    users = [
        ("owner", "9000000001"),
        ("accountant", "9000000102"),
        ("supervisor", "9000000104"),
        ("read_only", "9000000108"),
    ]

    for _, phone in users:
        s = _login("GC0001", phone)
        me = s.get(f"{BASE_URL}/api/auth/me", timeout=60)
        assert me.status_code == 200, f"/auth/me failed for {phone}: {me.status_code} {me.text[:200]}"
        data = me.json()
        assert data.get("user", {}).get("phone") == phone
        assert data.get("company", {}).get("code") == "GC0001"
        time.sleep(6.5)
