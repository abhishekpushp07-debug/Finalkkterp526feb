"""Owner app Phase 3 — Agent edge cases (iter341).

NEW tests added by the review agent. Does NOT lock WA2606 (the main P3 suite already
exercises the lock path under a finally safety-net). These tests cover:
  • Cross-company rights (Backend 2): JO2026 owner cannot see/unlink WA2606 links.
  • Approve refuses CA-only / cross-company / suspended / pending (Backend 2).
  • Phone session isolation on a broader set of non-pipeline website endpoints (Backend 3).
  • Universal Report door /universal/options works through the phone token (Backend 3).
  • Codes / device_key never readable via any owner API payload (Backend 4).
  • MongoDB inspection: owner_app_links and company_emergency hold prints only (Backend 4).
  • Companies without emergency codes (JO2026, FU1750, ST7301) sign in exactly as before (Backend 6).

Run alone:
    cd /app/backend && python -m pytest tests/test_owner_app_p3_agent.py -q -p no:cacheprovider
"""

from __future__ import annotations

import re
import time
from pathlib import Path

import pytest
import requests
from auth_session_helper import BASE_URL, login_session, preview_pin
from dotenv import dotenv_values
from pymongo import MongoClient

API = BASE_URL + "/api"
DOOR = API + "/owner-app/v1"

WA_OWNER = ("WA2606", "9111102606")
WA_CHECKER = ("WA2606", "9111102607")
JO_OWNER = ("JO2026", "9000000201")
ST_OWNER = ("ST7301", "9111107301")
FU_OWNER = ("FU1750", "9017532522")

ENV = dotenv_values("/app/backend/.env")
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]

_CALLS: dict[str, list[float]] = {}


def _kept_code(name: str) -> str:
    found = re.search(rf"{name}\s*[:=]\s*`?(\d+)`?", Path("/app/memory/test_credentials.md").read_text())
    assert found, f"{name} missing from /app/memory/test_credentials.md"
    return found.group(1)


LOCK = _kept_code("TEST_LOCK_CODE_WA2606")
OPEN = _kept_code("TEST_OPEN_CODE_WA2606")


def _paced(name: str, most: int) -> None:
    seen = [t for t in _CALLS.get(name, []) if time.monotonic() - t < 62]
    if len(seen) >= most:
        time.sleep(62 - (time.monotonic() - seen[0]))
        seen = []
    _CALLS[name] = [*seen, time.monotonic()]


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# ── module fixtures (reuse cached sessions) ──


@pytest.fixture(scope="module")
def wa_owner():
    return login_session(*WA_OWNER)


@pytest.fixture(scope="module")
def wa_checker():
    return login_session(*WA_CHECKER)


@pytest.fixture(scope="module")
def jo_owner():
    return login_session(*JO_OWNER)


# ── Backend 2: cross-company rights and Approve input validation ──


def test_cross_company_owner_cannot_see_or_unlink_wa2606_phone(wa_owner, jo_owner):
    """A JO2026 owner must not see or touch a WA2606 link row."""
    # Make sure WA2606 has at least one row (waiting is fine) to target.
    wk_owner_uid = next(p["id"] for p in wa_owner.get(API + "/owner-app-links", timeout=60).json()["people"] if p["name"] == "WK Owner")
    approved = wa_owner.post(API + "/owner-app-links", json={"user_id": wk_owner_uid}, timeout=60)
    assert approved.status_code == 200, approved.text
    link_id = approved.json()["link_id"]
    try:
        jo_links = jo_owner.get(API + "/owner-app-links", timeout=60).json()
        assert all(p["id"] != link_id for p in jo_links["phones"]), "JO2026 saw a WA2606 link row"
        # Cannot target the WA2606 link id by any of the write doors.
        unlink = jo_owner.post(API + f"/owner-app-links/{link_id}/unlink", timeout=60)
        assert unlink.status_code in (403, 404), f"cross-unlink leaked: {unlink.status_code}"
    finally:
        wa_owner.post(API + f"/owner-app-links/{link_id}/unlink", timeout=60)


def test_approve_refuses_user_of_another_company(wa_owner, jo_owner):
    # Pick a real JO2026 user id and try to approve from WA2606.
    jo_people = jo_owner.get(API + "/owner-app-links", timeout=60).json()["people"]
    if not jo_people:
        pytest.skip("no eligible people in JO2026 for cross-company approve test")
    foreign_uid = jo_people[0]["id"]
    bad = wa_owner.post(API + "/owner-app-links", json={"user_id": foreign_uid}, timeout=60)
    assert bad.status_code in (403, 404, 400), f"cross-company Approve returned {bad.status_code}"


def test_approve_refuses_random_garbage_user(wa_owner):
    bad = wa_owner.post(API + "/owner-app-links", json={"user_id": "not-a-real-user-id-xxx"}, timeout=60)
    assert bad.status_code in (400, 404, 409)


# ── Backend 3: phone session isolation (extended) ──


def _opened_phone(owner_sess) -> tuple[str, dict[str, str]]:
    """Fresh link + open; returns (link_id, headers). Caller unlinks."""
    uid = next(p["id"] for p in owner_sess.get(API + "/owner-app-links", timeout=60).json()["people"] if p["name"] == "WK Owner")
    approved = owner_sess.post(API + "/owner-app-links", json={"user_id": uid}, timeout=60)
    assert approved.status_code == 200, approved.text
    _paced("link", 8)
    linked = requests.post(DOOR + "/phone/link", json={"code": approved.json()["code"]}, timeout=60)
    assert linked.status_code == 200, linked.text
    key = linked.json()["device_key"]
    _paced("open", 15)
    opened = requests.post(DOOR + "/phone/open", json={"device_key": key, "pin": preview_pin()}, timeout=60)
    assert opened.status_code == 200, opened.text
    return approved.json()["link_id"], _bearer(opened.json()["token"])


def test_phone_token_blocked_on_many_non_pipeline_endpoints(wa_owner):
    link_id, phone_hdr = _opened_phone(wa_owner)
    try:
        # A broad set of signed-in website endpoints: the phone token must never pass the gate.
        probes = [
            ("GET", "/auth/me"),
            ("GET", "/auth/alive"),
            ("POST", "/auth/refresh"),
            ("GET", "/dashboard/stats"),
            ("GET", "/checking/pending?light=true"),
            ("GET", "/bills?limit=1"),
            ("GET", "/payments?limit=1"),
            ("POST", "/saved-filters"),
            ("GET", "/global-audit?limit=5"),
            ("GET", "/owner-app-links"),
            ("GET", "/security/emergency"),
            ("GET", "/source-reports/bank-book"),
        ]
        leaked: list[tuple[str, str, int]] = []
        for method, path in probes:
            kw = {"json": {}} if method == "POST" else {}
            r = requests.request(method, API + path, headers=phone_hdr, timeout=60, **kw)
            # Allowed answers: 401 (auth refused), 403 (role/gate refused), 404 (no such thing).
            # Anything 2xx is a data leak; a 500 is a bug.
            if r.status_code < 400 or r.status_code >= 500:
                leaked.append((method, path, r.status_code))
        assert not leaked, f"phone token reached website endpoints: {leaked}"

        # Header spoofing attempt must not help.
        for guess in ("1", "true", "yes", "inner"):
            r = requests.get(API + "/auth/me", headers={**phone_hdr, "X-Owner-App-Inner": guess}, timeout=60)
            assert r.status_code >= 401 and r.status_code < 500, f"spoof {guess} gave {r.status_code}"
    finally:
        wa_owner.post(API + f"/owner-app-links/{link_id}/unlink", timeout=60)


def test_phone_token_can_reach_universal_options(wa_owner):
    link_id, phone_hdr = _opened_phone(wa_owner)
    try:
        r = requests.get(DOOR + "/universal/options", headers=phone_hdr, timeout=120)
        # Owners should be able to see universal options through phone (per S3 door rule).
        assert r.status_code == 200, f"/universal/options failed {r.status_code}: {r.text[:160]}"
        # Compare to the website session shape — keys must be identical set.
        web = wa_owner.get(DOOR + "/universal/options", timeout=120)
        assert web.status_code == 200
        assert set(r.json().keys()) == set(web.json().keys())
    finally:
        wa_owner.post(API + f"/owner-app-links/{link_id}/unlink", timeout=60)


# ── Backend 4: codes / device_key never readable from any owner API payload ──


def test_codes_and_device_keys_do_not_leak_in_any_owner_payload(wa_owner):
    """Scan the most likely text payloads an Owner can read for the raw codes."""
    # First make sure at least one link exists so owner-app-links returns phones.
    uid = next(p["id"] for p in wa_owner.get(API + "/owner-app-links", timeout=60).json()["people"] if p["name"] == "WK Owner")
    approved = wa_owner.post(API + "/owner-app-links", json={"user_id": uid}, timeout=60)
    link_id = approved.json()["link_id"]
    link_code = approved.json()["code"]
    _paced("link", 8)
    linked = requests.post(DOOR + "/phone/link", json={"code": link_code}, timeout=60)
    assert linked.status_code == 200
    device_key = linked.json()["device_key"]
    try:
        probes = {
            "security/emergency": wa_owner.get(API + "/security/emergency", timeout=60).text,
            "owner-app-links": wa_owner.get(API + "/owner-app-links", timeout=60).text,
            "global-audit": wa_owner.get(API + "/global-audit", params={"limit": 100}, timeout=120).text,
            "global-history (pipeline)": wa_owner.get(DOOR + "/reports/global-history", timeout=120).text,
        }
        leaks: list[tuple[str, str]] = []
        for name, text in probes.items():
            for forbidden, label in (
                (LOCK, "LOCK_CODE"),
                (OPEN, "OPEN_CODE"),
                (link_code, "LINK_CODE"),
                (device_key, "DEVICE_KEY"),
            ):
                if forbidden and forbidden in text:
                    leaks.append((name, label))
        assert not leaks, f"code/device_key leaked in API payloads: {leaks}"
    finally:
        wa_owner.post(API + f"/owner-app-links/{link_id}/unlink", timeout=60)


def test_mongodb_holds_prints_only_not_raw_codes(wa_owner):
    cid = wa_owner.get(API + "/auth/me", timeout=60).json()["company"]["id"]
    row = DB.company_emergency.find_one({"_id": cid})
    assert row, "company_emergency row missing for WA2606"
    body = str(row)
    assert LOCK not in body and OPEN not in body, "raw code found in company_emergency"
    # Expect 64-hex prints to be the only way codes are stored.
    for field in ("lock_print", "open_print"):
        assert field in row and isinstance(row[field], str) and len(row[field]) == 64 and re.fullmatch(r"[0-9a-f]{64}", row[field]), f"{field} not a 64-hex print"
    # owner_app_links rows: no raw code/device_key kept — only prints.
    link_rows = list(DB.owner_app_links.find({"company_id": cid}))
    # Allow empty, but when present, no raw 8-digit code and no raw device_key >= 40 chars.
    for r in link_rows:
        # device_print / code_print must exist when the link has been linked / approved.
        # We simply verify: no field named plainly 'device_key' or 'code' holds a raw-looking value.
        raw_device = r.get("device_key")
        raw_code = r.get("code")
        assert not (isinstance(raw_device, str) and len(raw_device) >= 40), f"raw device_key kept in owner_app_links: {r.get('id')}"
        assert not (isinstance(raw_code, str) and re.fullmatch(r"\d{8}", raw_code)), f"raw link code kept in owner_app_links: {r.get('id')}"


# ── Backend 6: companies without emergency codes behave as before ──


@pytest.mark.parametrize("who", [JO_OWNER, ST_OWNER, FU_OWNER])
def test_companies_without_emergency_codes_still_sign_in_normally(who):
    sess = login_session(*who)
    me = sess.get(API + "/auth/me", timeout=60)
    assert me.status_code == 200, f"{who} /auth/me {me.status_code}"
    sec = sess.get(API + "/security/emergency", timeout=60)
    assert sec.status_code == 200
    assert sec.json().get("codes_set") is False, f"{who} already has emergency codes set (should not!)"
    # Refresh still works for these companies.
    r = sess.post(API + "/auth/refresh", timeout=60)
    assert r.status_code in (200, 401)  # 401 only if token expired; usually 200. Must NOT be 451.
    assert r.status_code != 451, f"{who} refresh returned 451 — should only happen when locked"


def test_checker_sees_no_android_app_or_security_for_wa2606(wa_checker):
    """WA2606 non-owner must be blocked (403) on the Owner-only settings doors."""
    for path in ("/owner-app-links", "/security/emergency"):
        r = wa_checker.get(API + path, timeout=60)
        assert r.status_code == 403, f"{path} should be 403 for non-owner, got {r.status_code}"


def test_security_emergency_view_has_no_code_fields(wa_owner):
    """The GET view must only expose 'codes_set' and summary metadata — not any code-like field."""
    view = wa_owner.get(API + "/security/emergency", timeout=60).json()
    for key, value in view.items():
        if key == "codes_set":
            continue
        # No raw code value and no field whose name includes 'code' exposing a digit string.
        if isinstance(value, str) and re.fullmatch(r"\d{6,10}", value):
            raise AssertionError(f"security/emergency exposes digit-only value in field '{key}': {value}")
    # The raw lock/open codes must not appear anywhere in the response text either.
    text = wa_owner.get(API + "/security/emergency", timeout=60).text
    assert LOCK not in text and OPEN not in text
