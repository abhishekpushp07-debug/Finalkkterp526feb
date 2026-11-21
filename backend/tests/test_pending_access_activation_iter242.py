# EG9708 incident: granting access in Access Control to a pending sign-up must approve it (NI0901 only).
import random
import time

import pytest
import requests
from dotenv import dotenv_values

BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
CODE, OWNER = "NI0901", "9111100901"
PACE = 9.5
_last = [0.0]
CREATED = []


def auth_post(path, body):
    """Every auth call (signup + login) shares the per-IP limiter; pace them."""
    wait = _last[0] + PACE - time.monotonic()
    if wait > 0: time.sleep(wait)
    _last[0] = time.monotonic()
    for _ in range(3):
        r = requests.post(f"{BASE}/api/auth/{path}", json=body, timeout=60)
        if r.status_code != 429: return r
        time.sleep(30)
    return r


def signup(tag):
    phone = "98" + "".join(random.choice("0123456789") for _ in range(8))
    r = auth_post("signup/employee", {"company_code": CODE, "phone": phone, "name": f"TEST_{tag}"})
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "pending"
    CREATED.append(r.json()["user_id"])
    return r.json()["user_id"], phone


@pytest.fixture(scope="module")
def owner():
    r = auth_post("login", {"company_code": CODE, "phone": OWNER})
    assert r.status_code == 200, r.text
    s = requests.Session()
    s.headers.update({"Authorization": f"Bearer {r.json()['token']}"})
    yield s
    for uid in CREATED:  # reject only the sign-ups this module created
        s.post(f"{BASE}/api/users/{uid}/reject", timeout=30)


@pytest.fixture(scope="module")
def roles(owner):
    rows = owner.get(f"{BASE}/api/access-control/roles", timeout=30).json()["roles"]
    sa = next(r for r in rows if r.get("protected"))
    normal = next(r for r in rows if not r.get("protected") and r.get("active", True))
    return {"super": sa["id"], "normal": normal["id"]}


def rev(owner, uid):
    r = owner.get(f"{BASE}/api/access-control/users/{uid}", timeout=30)
    assert r.status_code == 200, r.text
    raw = r.json()
    return raw.get("access_revision", raw.get("user", {}).get("access_revision", 0)), raw


def status_of(owner, uid):
    users = owner.get(f"{BASE}/api/users", timeout=30).json()["users"]
    return next(u for u in users if u["id"] == uid)


def test_normal_role_grant_approves_and_login_works(owner, roles):
    uid, phone = signup("acc_normal")
    assert auth_post("login", {"company_code": CODE, "phone": phone}).status_code == 403
    r = owner.put(f"{BASE}/api/access-control/users/{uid}", json={"role_ids": [roles["normal"]], "direct_permission_keys": [], "expected_revision": 0}, timeout=30)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "approved" and r.json()["access_revision"] == 1
    u = status_of(owner, uid)
    assert u["status"] == "approved" and u.get("approved_by") and u.get("approved_at")
    lr = auth_post("login", {"company_code": CODE, "phone": phone})
    assert lr.status_code == 200, lr.text
    assert lr.json().get("token")


def test_super_admin_grant_needs_confirm_then_approves(owner, roles):
    uid, phone = signup("acc_super")
    r = owner.put(f"{BASE}/api/access-control/users/{uid}", json={"role_ids": [roles["super"]], "expected_revision": 0}, timeout=30)
    assert r.status_code == 409
    assert status_of(owner, uid)["status"] == "pending"
    r = owner.put(f"{BASE}/api/access-control/users/{uid}", json={"role_ids": [roles["super"]], "expected_revision": 0, "confirm_super_admin": True}, timeout=30)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "approved"
    lr = auth_post("login", {"company_code": CODE, "phone": phone})
    assert lr.status_code == 200, lr.text
    me = requests.get(f"{BASE}/api/auth/me", headers={"Authorization": f"Bearer {lr.json()['token']}"}, timeout=30)
    assert me.status_code == 200
    _, acc = rev(owner, uid)
    assert acc.get("is_super_admin") is True
    CREATED.remove(uid)  # super admin is protected; cannot be rejected by cleanup
    CREATED.append(("super", uid))


def test_direct_key_grant_approves(owner):
    uid, _ = signup("acc_direct")
    cat = owner.get(f"{BASE}/api/access-control/catalog", timeout=30)
    keys = []
    if cat.status_code == 200:
        body = cat.json()
        items = body.get("permissions") or body.get("catalog") or body.get("keys") or []
        keys = [k if isinstance(k, str) else k.get("key") for k in items][:1]
    if not keys: pytest.skip(f"no catalog endpoint ({cat.status_code})")
    r = owner.put(f"{BASE}/api/access-control/users/{uid}", json={"role_ids": [], "direct_permission_keys": keys, "expected_revision": 0}, timeout=30)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "approved"


def test_empty_save_keeps_pending(owner):
    uid, phone = signup("acc_empty")
    r = owner.put(f"{BASE}/api/access-control/users/{uid}", json={"role_ids": [], "direct_permission_keys": [], "expected_revision": 0}, timeout=30)
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "pending"
    assert status_of(owner, uid)["status"] == "pending"
    assert auth_post("login", {"company_code": CODE, "phone": phone}).status_code == 403


def test_stale_revision_rejected(owner, roles):
    uid, _ = signup("acc_stale")
    r = owner.put(f"{BASE}/api/access-control/users/{uid}", json={"role_ids": [roles["normal"]], "expected_revision": 5}, timeout=30)
    assert r.status_code == 409
    assert status_of(owner, uid)["status"] == "pending"


def test_approve_endpoint_normal_and_privileged(owner):
    desigs = owner.get(f"{BASE}/api/designations", timeout=30).json()
    desigs = desigs.get("designations", desigs) if isinstance(desigs, dict) else desigs
    priv = next(d for d in desigs if d.get("is_admin") or d["name"].lower() == "super admin")
    normal = next(d for d in desigs if not d.get("is_admin") and d["name"].lower() != "super admin")
    uid, phone = signup("approve_reg")
    r = owner.post(f"{BASE}/api/users/approve", json={"user_id": uid, "designation_id": priv["id"]}, timeout=30)
    assert r.status_code == 409, r.text
    assert status_of(owner, uid)["status"] == "pending"
    r = owner.post(f"{BASE}/api/users/approve", json={"user_id": uid, "designation_id": normal["id"]}, timeout=30)
    assert r.status_code == 200, r.text
    assert status_of(owner, uid)["status"] == "approved"
    assert auth_post("login", {"company_code": CODE, "phone": phone}).status_code == 200
