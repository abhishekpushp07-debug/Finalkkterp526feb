# Iter 443: Checking queue (new *_checking_queue index) + Owner app report checks (Dues Book read once)
import time
import pytest
from tests.auth_session_helper import BASE_URL, login_session

OWNER = ("ST7301", "9111107301")


@pytest.fixture(scope="module")
def owner():
    return login_session(*OWNER)


# Checking pending queue: loads fast, entries present, counts consistent
def test_checking_pending_all(owner):
    t = time.time()
    r = owner.get(f"{BASE_URL}/api/checking/pending", params={"light": "true"}, timeout=60)
    took = time.time() - t
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    print("pending total", d["total"], "entries", len(d["entries"]), "took", round(took, 2))
    assert isinstance(d["entries"], list) and d["total"] >= len(d["entries"])
    assert sum(t["count"] for t in d["types"]) >= len(d["entries"])
    assert took < 5


# Each module filter returns only that module
@pytest.mark.parametrize("module", ["bills", "payments", "challans"])
def test_checking_pending_module(owner, module):
    r = owner.get(f"{BASE_URL}/api/checking/pending", params={"module": module}, timeout=60)
    assert r.status_code == 200
    ents = r.json()["entries"]
    assert all(e["_module"] == module for e in ents)
    print(module, len(ents))


# newest flag returns same set as default
def test_checking_newest_same_set(owner):
    a = owner.get(f"{BASE_URL}/api/checking/pending", timeout=60).json()
    b = owner.get(f"{BASE_URL}/api/checking/pending", params={"newest": "true"}, timeout=60).json()
    assert a["total"] == b["total"]
    print("capped", a["capped"])
    # capped types (500 per type) legitimately show oldest-500 vs newest-500; compare only un-capped modules
    for side in (a, b):
        side["entries"] = [e for e in side["entries"] if e["_module"] not in a["capped"]]
    assert {e.get("id") for e in a["entries"]} == {e.get("id") for e in b["entries"]}


# Owner app checks
@pytest.mark.parametrize("path", ["/check", "/check/dues-advance-book", "/check/total-party-dues"])
def test_owner_app_check(owner, path):
    t = time.time()
    r = owner.get(f"{BASE_URL}/api/owner-app/v1{path}", timeout=120)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    print(path, "ok", d.get("ok"), round(time.time() - t, 2), "s")
    if not d.get("ok"):
        print(str(d)[:1500])
    assert d.get("ok") is True
