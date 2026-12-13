"""Iteration 347 retest: Global audit search q (case, literal, paging, filters), names map, checker 403."""
import re

import pytest
import requests

with open("/app/frontend/.env") as f:
    BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL")).rstrip("/")
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")
API = f"{BASE_URL}/api/global-audit"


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


# Search: case-insensitive and same result set
def test_case_insensitive(owner):
    a = owner.get(API, params={"q": "bag", "limit": 100}).json()
    b = owner.get(API, params={"q": "BaG", "limit": 100}).json()
    assert a["events"] and {e["id"] for e in a["events"]} == {e["id"] for e in b["events"]}
    assert {e["module_name"] for e in a["events"]} == {"units"}


# Search: challan number with slash, and fd number fragment
def test_challan_and_fd_numbers(owner):
    d = owner.get(API, params={"q": "A/118", "limit": 100}).json()
    assert d["events"] and all(e["module_name"] == "challans" for e in d["events"])
    fd = owner.get(API, params={"q": "FD-SOON", "limit": 100}).json()
    assert any(e["module_name"] == "fd_master" for e in fd["events"])


# Search: literal regex chars
def test_regex_literal(owner):
    assert owner.get(API, params={"q": "[a-z]"}).json()["events"] == []
    assert owner.get(API, params={"q": ".*"}).status_code == 200
    assert owner.get(API, params={"q": "x" * 60}).status_code == 200
    assert owner.get(API, params={"q": "x" * 61}).status_code == 422


# Search: whole record history, including edits that did not touch the name
def test_whole_history(owner):
    d = owner.get(API, params={"q": "bag", "limit": 100}).json()
    untouched = [e for e in d["events"] if not {"name", "symbol"} & set(e.get("changed_fields") or {})]
    assert untouched


# Search: cursor paging gives every event once
def test_paging(owner):
    full = owner.get(API, params={"q": "bag", "limit": 100}).json()
    d = owner.get(API, params={"q": "bag", "limit": 25}).json()
    ids = [e["id"] for e in d["events"]]
    while d["has_more"]:
        d = owner.get(API, params={"q": "bag", "limit": 25, **d["next_cursor"]}).json()
        ids += [e["id"] for e in d["events"]]
    first = [e["id"] for e in full["events"]]   # more than 100 'bag' events now: pages of 25 start with the same 100, then go on
    assert len(ids) == len(set(ids)) and ids[:len(first)] == first and (full["has_more"] or len(ids) == len(first))


# Search: combines with record_id / module / date / actor filters
def test_combined_filters(owner):
    d = owner.get(API, params={"q": "bag", "limit": 100}).json()
    rid = d["events"][0]["record_id"]
    one = owner.get(API, params={"q": "bag", "record_id": rid, "limit": 100}).json()
    assert one["events"] and {e["record_id"] for e in one["events"]} == {rid}
    assert owner.get(API, params={"q": "bag", "record_id": "nope"}).json()["events"] == []
    assert owner.get(API, params={"q": "bag", "module": "challans"}).json()["events"] == []
    dated = owner.get(API, params={"q": "bag", "from_date": "2026-12-01", "to_date": "2026-12-31", "limit": 100}).json()
    assert all(e["created_at"] >= "2026-12-01" for e in dated["events"])
    assert owner.get(API, params={"q": "bag", "from_date": "2026-12-05", "to_date": "2026-12-01"}).status_code == 400


# Names map on both endpoints
def test_names_on_record_endpoint(owner):
    d = owner.get(API, params={"q": "bag", "limit": 5}).json()
    rid = d["events"][0]["record_id"]
    r = owner.get(f"{API}/record", params={"module": "units", "record_id": rid}).json()
    assert "names" in r and isinstance(r["names"], dict)
    ids = {v for e in r["events"] for c in (e.get("changed_fields") or {}).values() if isinstance(c, dict)
           for side in (c.get("old"), c.get("new")) for v in (side if isinstance(side, list) else [side]) if isinstance(v, str) and UUID.match(v)}
    assert ids and len(ids & set(r["names"])) >= 0.8 * len(ids)


# Access: checker blocked from global audit
def test_checker_403():
    s = _login("9111107303")
    assert s.get(API, params={"q": "bag"}).status_code == 403
