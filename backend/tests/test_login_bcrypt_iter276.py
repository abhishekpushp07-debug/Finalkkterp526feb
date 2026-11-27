"""Iter276 Phase 1: every preview test account still signs in after passlib -> bcrypt; one wrong PIN fails."""
import pytest
import requests

from auth_session_helper import BASE_URL, preview_pin, login_session

ACCOUNTS = [("ST7301", p) for p in ("9111107301", "9111107302", "9111107303")] + \
           [("FU1750", p) for p in ("9017532522", "9017532602", "9017532603", "9017532604")] + \
           [("JO2026", f"90000002{i:02d}") for i in range(1, 10)] + [("WA2606", "9111102606"), ("NI0901", "9111100902")]


# Each account logs in with the shared preview PIN (existing $2b$ hashes verify)
@pytest.mark.parametrize("code,phone", ACCOUNTS)
def test_login_ok(code, phone):
    s = login_session(code, phone)
    assert s.headers["Authorization"].startswith("Bearer ") and len(s.headers["Authorization"]) > 40


# A wrong PIN fails (only ONE wrong attempt on throwaway TE2571 owner), then the right PIN works again
def test_wrong_pin_fails_then_right_pin_works():
    wrong = "1111" if preview_pin() != "1111" else "2222"
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "TE2571", "phone": "9111102571", "pin": wrong}, timeout=60)
    assert r.status_code in (400, 401, 403), r.text[:200]
    assert "token" not in r.text
    s = login_session("TE2571", "9111102571")
    assert s.headers["Authorization"].startswith("Bearer ")
