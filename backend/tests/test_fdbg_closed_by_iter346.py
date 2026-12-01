"""Iter346 retest: FD/BG Checking 'More details' shows person names (users lookup scoped by company)."""
import os
import re

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
PIN = "4643"
UUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-")


def _login(code, phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": code, "phone": phone, "pin": PIN}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return _login("ST7301", "9111107301")


@pytest.fixture(scope="module")
def checker():
    return _login("ST7301", "9111107303")


# BG detail: every "... by" row in More details is a name, not a uuid
@pytest.mark.parametrize("module,listpath", [("bg_master", "bg"), ("fd_master", "fd")])
def test_more_details_people_are_names(owner, checker, module, listpath):
    ids = []
    for path in (f"/api/fd-bg/{listpath}", f"/api/{listpath}-master", f"/api/fdbg/{listpath}"):
        r = owner.get(f"{BASE_URL}{path}", timeout=60)
        if r.status_code == 200:
            body = r.json()
            rows = body if isinstance(body, list) else next((v for v in body.values() if isinstance(v, list)), [])
            ids = [x["id"] for x in rows if isinstance(x, dict) and x.get("id")]
            if ids:
                break
    if not ids:
        rows = checker.get(f"{BASE_URL}/api/checking/pending?module={module}", timeout=60).json().get("entries", [])
        ids = [e.get("record_id") or e.get("id") for e in rows]
    if not ids:
        pytest.skip("no records")
    seen_by = 0
    for rid in ids[:40]:
        r = checker.get(f"{BASE_URL}/api/checking/{module}/{rid}/detail", timeout=60)
        if r.status_code != 200:
            continue
        for row in r.json().get("more", []):
            if row["label"].lower().endswith(" by"):
                seen_by += 1
                assert not UUID.match(str(row["value"])), f"{rid} {row}"
                if row["label"].lower() == "closed by":
                    print("CLOSED BY", rid, row["value"])
    print("by-rows checked:", seen_by)
    assert seen_by > 0
