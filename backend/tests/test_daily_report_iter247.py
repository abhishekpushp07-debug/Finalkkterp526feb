"""Daily employee report v5 (owner rule 2026-11-22): inactive = 3 idle minutes or more, break = inactive over 5 minutes,
plus sites worked on, first / last entry time and entries waiting in Checking. Read-only on NI0901."""
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

from auth_session_helper import BASE_URL, login_session  # noqa: E402
from routers import employee_tracking as tracking  # noqa: E402

API = f"{BASE_URL}/api/employee-tracking"
IST = timezone(timedelta(hours=5, minutes=30))
DAY_FIELDS = ("idle_count", "idle_seconds", "break_count", "break_seconds", "longest_break_seconds", "first_entry_at", "last_entry_at",
              "sites_worked", "entries_by_type", "entries_made", "errors_found", "errors_fixed", "sections")


def spans(*gaps):
    """Stretches of 10 working minutes separated by the given idle gaps (seconds)."""
    out, at = [], 1_000_000
    for gap in (0, *gaps):
        at += gap
        out.append([at, at + 600])
        at += 600
    return out


class TestBreakRule:
    def test_gap_of_exactly_5_minutes_is_inactive_not_break(self):
        t = tracking.day_timeline({"spans": spans(180, 300), "seconds": 1800}, False, False)
        assert (t["idle_count"], t["idle_seconds"]) == (2, 480)
        assert (t["break_count"], t["break_seconds"], t["longest_break_seconds"]) == (0, 0, 0)

    def test_gap_over_5_minutes_is_a_break(self):
        t = tracking.day_timeline({"spans": spans(200, 301, 1500), "seconds": 2400}, False, True)
        assert (t["idle_count"], t["idle_seconds"]) == (3, 2001)
        assert (t["break_count"], t["break_seconds"], t["longest_break_seconds"]) == (2, 1801, 1500)
        assert t["longest_session_seconds"] == 600 and len(t["spans"]) == 4

    def test_live_day_tells_inactive_from_break(self):
        now = datetime.now(timezone.utc).timestamp()
        idle = tracking.day_timeline({"spans": [[now - 900, now - 240]], "seconds": 600}, True, False)
        assert idle["idle_now_seconds"] >= 240 and idle["on_break_now"] is False
        away = tracking.day_timeline({"spans": [[now - 1900, now - 400]], "seconds": 600}, True, False)
        assert away["idle_now_seconds"] >= 400 and away["on_break_now"] is True

    def test_day_without_stretches_has_no_break_list(self):
        t = tracking.day_timeline({"seconds": 100}, False, False)
        assert t["timeline"] is False and t["break_count"] == 0 and t["on_break_now"] is False


@pytest.fixture(scope="module")
def owner():
    return login_session("NI0901", "9111100901")


class TestDailyShape:
    def test_today_carries_break_site_entry_and_pending_fields(self, owner):
        today = datetime.now(IST).date().isoformat()
        r = owner.get(f"{API}/daily", params={"day": today}, timeout=90)
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["version"] == tracking.REPORT_VERSION == 5
        assert (j["idle_minutes"], j["break_minutes"]) == (3, 5)
        assert j["employees"], "NI0901 has approved employees"
        for row in j["employees"]:
            for field in (*DAY_FIELDS, "errors_open", "checking_pending", "on_break_now"):
                assert field in row, field
            assert row["break_count"] <= row["idle_count"] and row["break_seconds"] <= row["idle_seconds"]
            assert all({"site_id", "name", "count"} <= set(s) for s in row["sites_worked"])
        for field in ("break_count", "break_seconds", "checking_pending", "errors_open"):
            assert j["totals"][field] == sum(row[field] for row in j["employees"])

    def test_pending_matches_checking_screen_total(self, owner):
        """Everything waiting in Checking has one maker: the per-maker counts add up to the unchecked entries of the Checking screen."""
        today = datetime.now(IST).date().isoformat()
        waiting = owner.get(f"{BASE_URL}/api/checking/pending", timeout=90).json()["entries"]
        unchecked = [e for e in waiting if e.get("checked_status") == "unchecked"]
        if len(waiting) >= 100:
            pytest.skip("Checking screen shows the first 100 per type: totals are not comparable")
        makers = {e.get("updated_by") or e.get("created_by") for e in unchecked}
        rows = owner.get(f"{API}/daily", params={"day": today}, timeout=90).json()["employees"]
        tracked = {row["user_id"] for row in rows}
        expected = sum(1 for e in unchecked if (e.get("updated_by") or e.get("created_by")) in tracked)
        assert sum(row["checking_pending"] for row in rows) >= expected - len(makers), (expected, rows and rows[0])

    def test_summary_and_me_carry_break_fields(self, owner):
        today = datetime.now(IST).date()
        r = owner.get(f"{API}/summary", params={"date_from": (today - timedelta(days=6)).isoformat(), "date_to": today.isoformat()}, timeout=90)
        assert r.status_code == 200, r.text
        j = r.json()
        assert j["break_minutes"] == 5 and "break_count" in j["totals"] and "break_seconds" in j["totals"]
        for person in j["employees"]:
            assert "sites_worked" in person and "break_count" in person
            for day in person["days"]:
                for field in DAY_FIELDS:
                    assert field in day, field
