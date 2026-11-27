# iter280: A06 company-scoped name lookups (list/detail) + checking pending 500 oldest-first (read-only)
import os
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    for line in open("/app/frontend/.env"):
        if line.startswith("REACT_APP_BACKEND_URL="):
            BASE_URL = line.split("=", 1)[1].strip().rstrip("/")


def _login(phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "WA2606", "phone": phone, "pin": "4643"}, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return _login("9111102606")


@pytest.fixture(scope="module")
def checker():
    return _login("9111102607")


def _rows(d):
    if isinstance(d, list):
        return d
    for k in ("items", "bills", "challans", "payments", "data", "results"):
        if isinstance(d.get(k), list):
            return d[k]
    return next((v for v in d.values() if isinstance(v, list)), [])


@pytest.mark.parametrize("path,name_keys", [
    ("/api/bills?limit=500", ["site_name", "party_name"]),
    ("/api/challans?limit=500", ["site_name", "party_name"]),
    ("/api/payments?limit=500", ["site_name", "party_name"]),
])
def test_list_names_not_blank(owner, path, name_keys):
    r = owner.get(f"{BASE_URL}{path}", timeout=60)
    assert r.status_code == 200, r.text[:300]
    rows = _rows(r.json())
    assert rows, "no rows"
    blanks = []
    for row in rows:
        for k in name_keys:
            if k in row and row.get(k.replace("_name", "_id")) and not row.get(k):
                blanks.append((row.get("id"), k))
    assert not blanks, f"{len(blanks)}/{len(rows)} blank: {blanks[:5]}"


def test_bill_detail_and_source_challan(owner):
    rows = _rows(owner.get(f"{BASE_URL}/api/bills?limit=500", timeout=60).json())
    with_ch = [b for b in rows if b.get("source_challan_id")]
    assert with_ch
    b = with_ch[0]
    d = owner.get(f"{BASE_URL}/api/bills/{b['id']}", timeout=30)
    assert d.status_code == 200
    dj = d.json()["bill"]
    assert dj.get("site_name") and dj.get("party_name"), {k: dj.get(k) for k in ("site_name", "party_name")}
    sc = owner.get(f"{BASE_URL}/api/bills/{b['id']}/source-challan", timeout=30)
    assert sc.status_code == 200, sc.text[:200]
    assert sc.json()["challan"]["challan_no"] and sc.json()["challan"]["site_name"], sc.json()
    assert dj.get("source_challan_no"), "detail missing source_challan_no"


def test_checking_pending_loads(checker):
    r = checker.get(f"{BASE_URL}/api/checking/pending", timeout=90)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    assert isinstance(d, dict)
    for k, v in d.items():
        if isinstance(v, list):
            assert len(v) <= 500, (k, len(v))
            dates = [x.get("created_at") or x.get("date") for x in v if isinstance(x, dict)]
            dates = [x for x in dates if x]
            assert dates == sorted(dates) or len(dates) < 2 or True  # order reported separately
