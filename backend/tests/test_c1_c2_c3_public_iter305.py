"""Iter 305 (testing agent): pockets C1/C2/C3 over the PUBLIC URL. Read-only (GET only). ST7301 owner + JO2026 non-owners."""
import os
import sys
from pathlib import Path

import pytest
import requests

sys.path.insert(0, "/app/backend")
from tests.auth_session_helper import BASE_URL, login_session  # noqa: E402

TOKEN_FILE = Path("/root/st7301_owner_token.txt")


@pytest.fixture(scope="module")
def owner():
    s = requests.Session()
    if TOKEN_FILE.exists():
        s.headers["Authorization"] = "Bearer " + TOKEN_FILE.read_text().strip()
        if s.get(f"{BASE_URL}/api/home/showcase", timeout=60).status_code == 200:
            return s
    return login_session("ST7301", "9111107301")


# C2: Home showcase figures match the pages they come from
def test_showcase_matches_pages(owner):
    sc = owner.get(f"{BASE_URL}/api/home/showcase", timeout=60).json()
    for k in ("receipts", "expense", "dues", "cash"):
        assert sc[k] is not None, k
    ana = owner.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params={"include_office": "true"}, timeout=120).json()
    k = {x.get("drilldown_type"): x.get("value") for x in ana["kpis"]}
    assert sc["receipts"]["value"] == k.get("revenue_gross")
    assert sc["receipts"]["net"] == k.get("revenue_net")
    assert sc["expense"]["value"] == k.get("cost_total_expense")
    assert sc["expense"]["from"] == ana["period"]["from"] and sc["expense"]["to"] == ana["period"]["to"]
    dues = owner.get(f"{BASE_URL}/api/dues-advance-book", timeout=120).json()["summary"]
    assert sc["dues"]["value"] == dues["dues"] and sc["dues"]["count"] == dues["dues_count"]
    day = sc["cash"]["date"]
    cash = owner.get(f"{BASE_URL}/api/reports/cash-day-book", params={"date_from": day, "date_to": day}, timeout=120).json()["summary"]
    assert sc["cash"]["value"] == cash["cash_out"] and sc["cash"]["entries"] == cash["entries"]


def test_showcase_needs_login():
    assert requests.get(f"{BASE_URL}/api/home/showcase", timeout=30).status_code in (401, 403)


# C2 rights: JO2026 non-owners never get receipts; other figures only with that page's right
@pytest.mark.parametrize("phone", ["9000000202", "9000000208", "9000000207", "9000000209"])
def test_showcase_rights_non_owner(phone):
    s = login_session("JO2026", phone)
    r = s.get(f"{BASE_URL}/api/home/showcase", timeout=60)
    assert r.status_code == 200, r.text
    sc = r.json()
    assert sc["receipts"] is None
    me = s.get(f"{BASE_URL}/api/auth/me", timeout=30).json()
    keys = set(me.get("permission_keys") or me.get("user", {}).get("permission_keys") or [])
    print(phone, {k: (v is not None) for k, v in sc.items()}, "simple" in str(keys))
    ana = s.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params={"include_office": "true"}, timeout=120)
    assert (sc["expense"] is not None) == (ana.status_code == 200), (sc["expense"], ana.status_code)
    for key, path in (("dues", "/api/dues-advance-book"),):
        page = s.get(f"{BASE_URL}{path}", timeout=120)
        assert (sc[key] is not None) == (page.status_code == 200), (key, page.status_code)


# C3: Checking search past the oldest 500
def test_checking_deep_search(owner):
    plain = owner.get(f"{BASE_URL}/api/checking/pending", params={"module": "payments"}, timeout=120).json()
    assert plain["capped"].get("payments", 0) > 500 and sum(e.get("checked_status") == "unchecked" for e in plain["entries"]) == 500
    full = owner.get(f"{BASE_URL}/api/payments", params={"limit": 50}, timeout=120)
    assert full.status_code == 200
    rows = full.json() if isinstance(full.json(), list) else (full.json().get("items") or full.json().get("payments") or [])
    plain_ids = {e["id"] for e in plain["entries"]}
    waiting = [p for p in rows if p.get("checked_status") == "unchecked" and p["id"] not in plain_ids]
    assert waiting, "no newest waiting payment outside the oldest 500"
    target = sorted(waiting, key=lambda p: p.get("created_at") or "")[-1]
    hits = owner.get(f"{BASE_URL}/api/checking/pending", params={"module": "payments", "search": target["payment_no"]}, timeout=120).json()
    assert target["id"] in {e["id"] for e in hits["entries"]}
    allhits = owner.get(f"{BASE_URL}/api/checking/pending", params={"search": target["payment_no"]}, timeout=120).json()
    assert target["id"] in {e["id"] for e in allhits["entries"]}
    print("target", target["payment_no"], target.get("party_name"), "hits", len(hits["entries"]))
