# Checking order toggle (iter428): GET /api/checking/pending oldest-first default vs newest=true; read-only.
import os, re
import pytest
from tests.auth_session_helper import login_session, BASE_URL


def _owner_phone():
    txt = open("/app/memory/test_credentials.md").read()
    m = re.search(r"\|\s*Step1 Owner\s*\|\s*ST7301\s*\|\s*(\d+)\s*\|", txt)
    return m.group(1)


@pytest.fixture(scope="module")
def s():
    return login_session("ST7301", _owner_phone())


def _get(s, **params):
    r = s.get(f"{BASE_URL}/api/checking/pending", params={"light": "true", **params}, timeout=120)
    assert r.status_code == 200, r.text[:300]
    return r.json()


def _payments(d):
    # flagged payments are always listed in full beside the window; the window itself is the unchecked ones
    return [e for e in d.get("entries", []) if e.get("_module") == "payments" and e.get("checked_status") != "flagged"]


def test_shape_and_order(s):
    old = _get(s)
    new = _get(s, newest="true")
    print("keys", list(old.keys()), "capped", old.get("capped"), new.get("capped"))
    assert old.get("capped", {}).get("payments") == new.get("capped", {}).get("payments")
    assert (new.get("capped") or {}).get("payments", 0) > 500
    po, pn = _payments(old), _payments(new)
    print("counts", len(po), len(pn))
    assert len(po) == 500 and len(pn) == 500
    co = sorted(e["created_at"] for e in po)
    cn = sorted(e["created_at"] for e in pn)
    # 809 pending, 500 per window -> windows overlap by 809-1000 = 191 entries at most
    assert cn[-1] > co[-1] and cn[0] > co[0], "newest window must reach later dates"
    overlap = len({e["id"] for e in po} & {e["id"] for e in pn})
    print("overlap", overlap, "capped", old["capped"])
    flagged = sum(e.get("_module") == "payments" and e.get("checked_status") == "flagged" for e in old.get("entries", []))
    assert overlap == max(0, 1000 - (old["capped"]["payments"] - flagged))
    assert old["total"] == new["total"]
    print("oldest window", co[0][:19], co[-1][:19], "newest window", cn[0][:19], cn[-1][:19], "total", old["total"])


def test_search_newest(s):
    d = _get(s, newest="true", search="zzzz_nomatch_TEST")
    assert len(_payments(d)) == 0
