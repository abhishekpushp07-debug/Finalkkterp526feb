"""Speed pocket 2 (2026-12-05): Site parties (concurrent-parties) reads every staff party's sources once, and the owner-app
Report check opens a few reports at a time. Same answers: every party's balance is still its own ledger closing."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session

API = "http://localhost:8001/api"
PERIOD = {"date_from": "2026-04-01", "date_to": "2026-12-05", "site_ids": "all"}


@pytest.fixture(scope="module")
def owner():
    return login_session("ST7301", "9111107301")


def test_every_staff_balance_is_its_own_ledger_closing(owner):
    t = time.time()
    d = owner.get(f"{API}/simple-reports/company/concurrent-parties", params=PERIOD, timeout=120).json()
    took = time.time() - t
    staff = [p for p in d["parties"] if p["party_type"] == "staff"]
    assert len(staff) > 50
    for p in staff[::25]:
        led = owner.get(f"{API}/ledgers/{p['party_id']}", params={"to_date": PERIOD["date_to"], "page_size": 10000}, timeout=60).json()
        assert abs(p["balance"] + led["summary"]["closing_balance"]) < 1, p["party_name"]
    assert took < 2.0, f"Site parties took {took:.2f}s"


def test_site_limited_person_keeps_his_own_sites(owner):
    person = login_session("ST7301", "9111107302")
    d = person.get(f"{API}/simple-reports/company/concurrent-parties", params=PERIOD, timeout=120)
    assert d.status_code in (200, 403)
    if d.status_code == 200:
        mine = {s["id"] for s in d.json()["all_sites"]}
        assert all(r["site_id"] in mine or r["site_id"] is None for p in d.json()["parties"] for r in p["site_breakdown"])


def test_report_check_same_list_and_quick(owner):
    t = time.time()
    r = owner.get(f"{API}/owner-app/v1/check", timeout=120)
    took = time.time() - t
    d = r.json()
    assert r.status_code == 200 and d["ok"] is True
    ids = [x["report"]["id"] for x in d["reports"]]
    assert ids[:3] == ["current-status", "total-party-dues", "company-insights"] and len(ids) == len(set(ids)) == 35
    assert took < 6.0, f"Report check took {took:.2f}s"
