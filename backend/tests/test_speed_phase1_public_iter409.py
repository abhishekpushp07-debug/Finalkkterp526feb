# Speed Phase 1 (Layout lazy + report memo) public-URL read-only sanity: 200s and same-answer checks.
import os
import sys

import pytest
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import login_session

BASE = None
with open("/app/frontend/.env") as f:
    for ln in f:
        if ln.startswith("REACT_APP_BACKEND_URL="):
            BASE = ln.split("=", 1)[1].strip().rstrip("/")
API = f"{BASE}/api"
PERIOD = {"date_from": "2026-04-01", "date_to": "2026-12-05"}
ROUTES = ["/simple-reports/company/site-trace", "/home/showcase", "/dues-advance-book",
          "/simple-reports/company/total-party-dues", "/simple-reports/company/concurrent-parties"]


@pytest.fixture(scope="module")
def owner():
    s = login_session("ST7301", "9111107301")
    return s


@pytest.mark.parametrize("route", ROUTES)
def test_report_200_and_stable(owner, route):
    a = owner.get(API + route, params=PERIOD, timeout=120)
    assert a.status_code == 200, a.text[:300]
    b = owner.get(API + route, params=PERIOD, timeout=120)
    assert b.status_code == 200
    ja, jb = a.json(), b.json()
    for k in ("generated_at", "as_of", "computed_at", "timing", "took_ms", "checked_at"):
        ja.pop(k, None); jb.pop(k, None)
    assert ja == jb, f"{route} answered differently on repeat"


def test_user_activity(owner):
    r = owner.get(f"{API}/reports/operations/user-activity", params=PERIOD, timeout=120)
    assert r.status_code == 200, r.text[:300]


def test_site_trace_per_site_equals_drilldown(owner):
    sites = owner.get(f"{API}/sites", timeout=60).json()
    sites = sites if isinstance(sites, list) else sites.get("sites", sites.get("items", []))
    assert sites
    checked = 0
    for s in sites[:3]:
        sid = s.get("id") or s.get("site_id")
        r = owner.get(f"{API}/simple-reports/company/site-trace", params={**PERIOD, "site_id": sid}, timeout=120)
        assert r.status_code == 200, r.text[:300]
        for line in r.json().get("lines", []):
            own = owner.get(f"{API}/simple-reports/company/partb-drilldown",
                            params={**PERIOD, "field": line["field"], "site_id": sid}, timeout=120).json()
            assert own.get("meta", {}).get("total") == line["entries_total"], (sid, line["field"])
            assert own.get("count", 0) == line["entries"], (sid, line["field"])
            checked += 1
    print("site lines checked", checked)


def test_lender_balance_equals_ledger(owner):
    d = owner.get(f"{API}/simple-reports/company/concurrent-parties", params={**PERIOD, "site_ids": "all"}, timeout=120).json()
    lenders = [p for p in d["parties"] if p["party_type"] == "lender"]
    assert lenders
    for p in lenders:
        led = owner.get(f"{API}/ledgers/{p['party_id']}", params={"to_date": PERIOD["date_to"], "page_size": 10000}, timeout=60)
        assert led.status_code == 200
        assert abs(p["balance"] + led.json()["summary"]["closing_balance"]) < 1, p["party_name"]
