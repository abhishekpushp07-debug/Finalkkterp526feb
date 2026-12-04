"""Iter 373: Owner reminder (Phase 4): entries waiting in 2nd Opinion for more than 2 days show as one red strip for the owner.
Owner choice 2026-12: only the app's red banner (no mail). Read-only."""
from datetime import date, timedelta

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"


def test_owner_sees_waiting_second_opinion():
    owner = login_session("ST7301", "9111107301")
    waiting = owner.get(f"{API}/owner-alerts/summary").json()["second_opinion"]
    assert waiting["count"] >= 1   # ST7301 keeps TEST entries flagged since 2026-11-21
    assert waiting["oldest"] <= (date.today() - timedelta(days=2)).isoformat()


def test_only_the_owner_gets_it():
    checker = login_session("ST7301", "9111107303")
    assert checker.get(f"{API}/owner-alerts/summary").status_code == 403
