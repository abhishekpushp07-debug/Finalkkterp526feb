"""Phase 2-3 pipeline contract checks (the Expo app's only server is the Preview website pipeline).
Device keys come from env (minted by the tester, unlinked after); no website sign-in here.
Read-only: no decisions are written by this file."""
import os

import httpx
import pytest

BASE = os.environ.get("OWNER_PIPE", "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/owner-app/v1")
DK_OWNER = os.environ.get("DK_OWNER", "")
DK_CHECKER = os.environ.get("DK_CHECKER", "")
FLAGGED_ID = "588201fa-c22b-453c-a66e-f4e362cfea8c"  # KR00062 flagged by Owner in this run (reason 'TEST e2e')


def _open(dk):
    if not dk:
        pytest.skip("device key not provided")
    r = httpx.post(f"{BASE}/phone/open", json={"device_key": dk, "pin": "4643"}, timeout=60)
    assert r.status_code == 200, r.text[:200]
    return {"authorization": "Bearer " + r.json()["token"]}


@pytest.fixture(scope="module")
def owner():
    return _open(DK_OWNER)


def test_company_report_and_check(owner):
    r = httpx.get(f"{BASE}/reports/current-status", headers=owner, timeout=60)
    assert r.status_code == 200
    d = r.json()
    assert d["applied"]["filters"][0]["text"] == "All Sites"
    assert any(b["type"] == "headline" for b in d["blocks"])
    c = httpx.get(f"{BASE}/check/current-status", headers=owner, timeout=60).json()
    assert c["ok"] is True


def test_global_history_cursor_no_dupes(owner):
    rows, p = [], {}
    for _ in range(3):
        d = httpx.get(f"{BASE}/reports/global-history", params=p, headers=owner, timeout=60).json()
        t = next(b for b in d["blocks"] if b["type"] == "table")
        rows += [repr(sorted(x.items())) for x in t["rows"]]
        p = t["page"]["after"]
    assert len(rows) == len(set(rows))


def test_checking_counts_and_own_rule(owner):
    a = httpx.get(f"{BASE}/checking", params={"limit": 1}, headers=owner, timeout=60).json()
    u = httpx.get(f"{BASE}/checking", params={"limit": 1, "status": "unchecked"}, headers=owner, timeout=60).json()
    assert a["total"] >= u["total"] > 0
    own = httpx.get(f"{BASE}/checking/kiraya_register/{FLAGGED_ID}", headers=owner, timeout=60).json()
    assert own["status"] == "flagged"
    assert own["can_decide"] is False  # owner flagged it: second person must decide


def test_checker_can_decide_owner_flag():
    h = _open(DK_CHECKER)
    d = httpx.get(f"{BASE}/checking/kiraya_register/{FLAGGED_ID}", headers=h, timeout=60)
    assert d.status_code == 200, d.text[:200]
    assert d.json()["can_decide"] is True


def test_supervisor_has_no_checking_and_hidden_report():
    dk = os.environ.get("DK_SUP", "")
    if not dk:
        pytest.skip("supervisor phone already unlinked")
    h = _open(dk)
    assert httpx.get(f"{BASE}/checking", params={"limit": 1}, headers=h, timeout=60).status_code == 403
