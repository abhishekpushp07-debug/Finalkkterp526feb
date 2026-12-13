"""Phase 7 masters — pipeline contract checks (read-only + refusals; no rows saved).
Tokens: /tmp/ot (owner phone token), /tmp/ct (checker phone token) from phone/open."""
import os, uuid, httpx, pytest

B = "https://kkt-construction-erp--0j3lwram.preview.emergentagent.com/api/owner-app/v1"


def tok(p):
    if not os.path.exists(p):
        pytest.skip("token missing")
    return {"Authorization": "Bearer " + open(p).read().strip()}


OWN = lambda: tok("/tmp/ot")
CHK = lambda: tok("/tmp/ct")


def test_masters_home_17_in_order():
    r = httpx.get(B + "/masters", headers=OWN(), timeout=30)
    assert r.status_code == 200
    keys = [m["key"] for m in r.json()["masters"]]
    assert len(keys) == 17 and keys[:4] == ["unit", "item-category", "service", "item"]


def test_items_cursor_paging_no_duplicates():
    h = OWN(); ids = []; nxt = None
    for _ in range(3):
        p = {"limit": 50, "q": "TES"}
        if nxt: p["cursor"] = nxt
        d = httpx.get(B + "/masters/item", headers=h, params=p, timeout=30).json()
        ids += [x["id"] for x in d["rows"]]
        nxt = d.get("next")
        if not nxt: break
    assert ids and len(ids) == len(set(ids))


def test_units_no_status_405():
    r = httpx.post(B + "/masters/unit/x/status", headers={**OWN(), "Idempotency-Key": "tscheck-" + uuid.uuid4().hex},
                   json={"status": "inactive", "stamp": "x"}, timeout=30)
    assert r.status_code == 405


def test_empty_name_refused_nothing_saved():
    r = httpx.post(B + "/masters/item", headers={**OWN(), "Idempotency-Key": "tscheck-" + uuid.uuid4().hex},
                   json={"name": ""}, timeout=30)
    body = r.json()
    assert r.status_code == 400 or body.get("ok") is False, r.text
    assert "id" not in body


def test_post_without_key_400():
    r = httpx.post(B + "/masters/item", headers=OWN(), json={"name": ""}, timeout=30)
    assert r.status_code == 400


def test_checker_no_master_rights():
    d = httpx.get(B + "/masters", headers=CHK(), timeout=30).json()
    assert not [m for m in d["masters"] if m["can"].get("see")]
