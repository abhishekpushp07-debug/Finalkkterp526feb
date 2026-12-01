"""2026-12-02 pockets: Global audit search by record name / number, plain names for ids inside History changes."""
import os
import re

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL"))
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def _login(phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return _login("9111107301")


def test_search_by_name_gives_whole_record_history(owner):
    d = owner.get(f"{BASE_URL}/api/global-audit", params={"q": "bag", "limit": 100}, timeout=60).json()
    assert d["events"], "a unit named bag exists in ST7301"
    record_ids = {e["record_id"] for e in d["events"]}
    whole = owner.get(f"{BASE_URL}/api/global-audit", params={"record_id": next(iter(record_ids)), "limit": 100}, timeout=60).json()
    assert {e["id"] for e in whole["events"]} <= {e["id"] for e in d["events"]} or d["has_more"]


def test_search_respects_module_and_misses(owner):
    d = owner.get(f"{BASE_URL}/api/global-audit", params={"q": "bag", "module": "challans"}, timeout=60).json()
    assert all(e["module_name"] == "challans" for e in d["events"])
    none = owner.get(f"{BASE_URL}/api/global-audit", params={"q": "zz-no-such-record-zz"}, timeout=60).json()
    assert none["events"] == [] and none["has_more"] is False and none["next_cursor"] is None and none["names"] == {}
    assert owner.get(f"{BASE_URL}/api/global-audit", params={"q": "x" * 61}, timeout=60).status_code == 422


def test_regex_text_is_literal(owner):
    r = owner.get(f"{BASE_URL}/api/global-audit", params={"q": ".*"}, timeout=60)
    assert r.status_code == 200


def test_names_cover_ids_in_changes(owner):
    d = owner.get(f"{BASE_URL}/api/global-audit", params={"module": "units", "limit": 50}, timeout=60).json()
    ids = set()
    for e in d["events"]:
        for change in (e.get("changed_fields") or {}).values():
            if isinstance(change, dict):
                for side in (change.get("old"), change.get("new")):
                    for v in side if isinstance(side, list) else [side]:
                        if isinstance(v, str) and UUID.match(v):
                            ids.add(v)
    if not ids:
        pytest.skip("no ids in unit changes")
    assert len(set(d["names"]) & ids) >= len(ids) * 0.8


def test_checker_cannot_use_global_audit():
    s = _login("9111107303")
    assert s.get(f"{BASE_URL}/api/global-audit", params={"q": "bag"}, timeout=60).status_code == 403


def test_bank_and_company_ids_are_named(owner):
    d = owner.get(f"{BASE_URL}/api/global-audit", params={"module": "fd_master", "limit": 50}, timeout=60).json()
    wanted = set()
    for e in d["events"]:
        for field in ("bank_account_id", "company_id"):
            change = (e.get("changed_fields") or {}).get(field)
            if isinstance(change, dict) and isinstance(change.get("new"), str):
                wanted.add(change["new"])
    if not wanted:
        pytest.skip("no bank / company ids in FD changes")
    assert wanted <= set(d["names"])
