"""Pocket 1/2 smoke via the PUBLIC preview URL (REACT_APP_BACKEND_URL) for iter289."""
import os
from datetime import date, timedelta

import pytest
import requests

def _read_base_url():
    env = os.environ.get("REACT_APP_BACKEND_URL")
    if env:
        return env.rstrip("/")
    with open("/app/frontend/.env") as fh:
        for line in fh:
            if line.startswith("REACT_APP_BACKEND_URL="):
                return line.split("=", 1)[1].strip().rstrip("/")
    raise RuntimeError("REACT_APP_BACKEND_URL missing")

BASE_URL = _read_base_url()
PIN = os.environ.get("TEST_LOGIN_PIN", "4643")


@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": "WA2606", "phone": "9111102606", "pin": PIN,
    })
    assert r.status_code == 200, r.text
    tok = r.json().get("token") or r.json().get("access_token")
    assert tok
    s.headers.update({"Authorization": f"Bearer {tok}"})
    return s


def get_monthly(client, **params):
    return client.get(f"{BASE_URL}/api/budget/monthly", params={"month": "2026-11-01", **params})


def test_live_monthly_200(client):
    r = get_monthly(client)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data.get("read_only") is False
    assert "rows" in data and "totals" in data
    assert "view_date" in data and "overrides_ignored" in data


def test_as_of_today_matches_live(client):
    live = get_monthly(client).json()
    today = live.get("today") or live.get("view_date")
    r = get_monthly(client, as_of=today)
    assert r.status_code == 200
    data = r.json()
    assert data["read_only"] is False
    assert data["rows"] == live["rows"]


def test_as_of_past_is_read_only(client):
    r = get_monthly(client, as_of="2026-11-22")
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["read_only"] is True
    assert data["view_date"] == "2026-11-22"
    assert data["month"] == "2026-11-01"


def test_as_of_cross_month_switches_month(client):
    r = get_monthly(client, as_of="2026-10-15")
    assert r.status_code == 200
    data = r.json()
    assert data["month"] == "2026-10-01"
    assert data["read_only"] is True


def test_as_of_future_rejected(client):
    live = get_monthly(client).json()
    today = live.get("today") or live.get("view_date")
    future = (date.fromisoformat(today) + timedelta(days=1)).isoformat()
    r = get_monthly(client, as_of=future)
    assert r.status_code == 400


def test_as_of_bad_format_rejected(client):
    r = get_monthly(client, as_of="28-11-2026")
    assert r.status_code == 400


def test_special_expenses_heads_two_groups(client):
    r = client.get(f"{BASE_URL}/api/budget/special-expenses",
                   params={"date_from": "2026-11-01", "date_to": "2026-11-30"})
    assert r.status_code == 200, r.text
    heads = r.json().get("heads", [])
    autos = [h for h in heads if h.get("auto")]
    manuals = [h for h in heads if not h.get("auto")]
    assert autos and manuals


def test_special_expense_auto_needs_note(client):
    # pick an auto head (salaries)
    heads = client.get(f"{BASE_URL}/api/budget/special-expenses",
                      params={"date_from": "2026-11-01", "date_to": "2026-11-30"}).json()["heads"]
    salaries = next(h for h in heads if h.get("auto") and "alar" in h["name"].lower() or h["name"].lower() == "salaries")
    r = client.post(f"{BASE_URL}/api/budget/special-expenses", json={
        "expense_date": "2026-11-10", "category_id": salaries["id"], "amount": 5, "note": "",
    })
    assert r.status_code == 400
    assert "note" in r.json().get("detail", "").lower()


def test_site_viewer_forbidden_on_special_expenses():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{BASE_URL}/api/auth/login", json={
        "company_code": "FU1750", "phone": "9017532602", "pin": PIN,
    })
    assert r.status_code == 200, r.text
    tok = r.json().get("token") or r.json().get("access_token")
    s.headers.update({"Authorization": f"Bearer {tok}"})
    r = s.get(f"{BASE_URL}/api/budget/special-expenses",
              params={"date_from": "2026-11-01", "date_to": "2026-11-30"})
    assert r.status_code == 403
    # month view for this user should only show their site rows
    m = s.get(f"{BASE_URL}/api/budget/monthly", params={"month": "2026-11-01"})
    assert m.status_code == 200
    rows = m.json()["rows"]
    assert rows and all(row.get("category_type") == "SITE" for row in rows)
    assert all(row.get("special_expense", 0) == 0 for row in rows)
