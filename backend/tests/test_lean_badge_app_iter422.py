"""Lean audit Phase 2 (2026-12-06): Rejected badge + Owner app milaan, read-only guards.
Badge: GET /api/rejected-counts = last 30 days (IST) by the entry's own date, only modules the person may view, own sites;
each badge = its list's own Rejected total; all badges = the Checking Status report's Rejected count.
Owner app: every number on every app screen (and next levels) is the website's own number for the same person; a site-limited
person's app screens carry no other site's entry numbers; a type of Total Party Dues opens without the Party Types master right."""
import os
import sys
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools", "lean"))


def test_badge_window_and_parity():
    import badge_parity
    from perm_people import API, database, people, session
    db = database()
    company, owner = people(db, ["ST7301"], owners=True)[0]
    d = session(company, owner).get(f"{API}/rejected-counts", timeout=60).json()
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    assert (d["to"], d["from"], d["days"]) == (today.isoformat(), (today - timedelta(days=30)).isoformat(), 30)
    assert date.fromisoformat(d["from"]) < date.fromisoformat(d["to"])
    assert badge_parity.main(["ST7301", "FU1750"]) == 0


def test_badge_needs_sign_in():
    import requests
    from perm_people import API
    assert requests.get(f"{API}/rejected-counts", timeout=30).status_code in (401, 403)


def test_owner_app_numbers_are_the_websites():
    import app_milaan
    assert app_milaan.main(["FU1750", "WA2606"]) == 0


def test_site_limited_app_screens():
    import app_milaan
    assert app_milaan.main(["NI0901"], limited=True) == 0
