"""Iteration 348 retest: names map for bank_account_id/company_id (Fix A), search cap note (Fix D), q regression."""
import pytest
import requests

with open("/app/frontend/.env") as f:
    BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL")).rstrip("/")
API = f"{BASE_URL}/api/global-audit"


@pytest.fixture(scope="module")
def owner():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ST7301", "phone": "9111107301", "pin": "4643"}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


def _ids(events, field):
    vals = set()
    for e in events:
        c = (e.get("changed_fields") or {}).get(field)
        if isinstance(c, dict):
            vals |= {v for v in (c.get("old"), c.get("new")) if isinstance(v, str) and len(v) == 36}
    return vals


# Fix A: FD / BG history names map holds bank account + company names
@pytest.mark.parametrize("module", ["fd_master", "bg_master"])
def test_bank_and_company_names(owner, module):
    d = owner.get(API, params={"module": module, "limit": 100}).json()
    bank, comp = _ids(d["events"], "bank_account_id"), _ids(d["events"], "company_id")
    assert bank and comp
    assert all(d["names"].get(i) for i in bank)
    assert all(d["names"].get(i) == "Step One Test Co" for i in comp)


# Fix D: very common search returns the 200+ note; normal / empty searches do not
@pytest.mark.parametrize("q", ["a", "e"])
def test_cap_note(owner, q):
    d = owner.get(API, params={"q": q}).json()
    assert d["note"] and d["note"].startswith("200 or more records match")


@pytest.mark.parametrize("q", ["bag", "A/118", "zzqqxx"])
def test_no_note_normal(owner, q):
    r = owner.get(API, params={"q": q})
    assert r.status_code == 200 and not r.json().get("note")


# Regression: bag / A/118 search modules
def test_search_regression(owner):
    bag = owner.get(API, params={"q": "bag", "limit": 100}).json()["events"]
    assert bag and {e["module_name"] for e in bag} == {"units"}
    ch = owner.get(API, params={"q": "A/118", "limit": 100}).json()["events"]
    assert ch and all(e["module_name"] == "challans" for e in ch)


# Fix D backend side: cursor paging under q keeps matching q
def test_cap_paging(owner):
    first = owner.get(API, params={"q": "bag", "limit": 25}).json()
    assert first["next_cursor"]
    nxt = owner.get(API, params={"q": "bag", "limit": 25, **first["next_cursor"]}).json()
    assert nxt["events"] and all(e["module_name"] == "units" for e in nxt["events"])
    assert not ({e["id"] for e in first["events"]} & {e["id"] for e in nxt["events"]})
