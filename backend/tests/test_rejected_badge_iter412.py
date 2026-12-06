# Rejected badge (GET /api/rejected-counts) - read-only checks over the PUBLIC URL, ST7301 Owner + site-limited person + checker.
import sys
from datetime import datetime, timedelta, timezone

import pytest
import requests

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import database, people  # noqa: E402
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
LISTS = {"bills": ("/bills", "total"), "payments": ("/payments", "total"), "challans": ("/challans", "total"),
         "expenses": ("/expenses", "total"), "govt_receipts": ("/govt-receipts-summary", "summary.count")}


def pick(d, path):
    for p in path.split("."):
        d = (d or {}).get(p)
    return d


@pytest.fixture(scope="module")
def actors():
    db = database()
    owner = people(db, ["ST7301"], owners=True)
    limited = people(db, ["ST7301"], limited_only=True)
    others = [p for p in people(db, ["ST7301"]) if not p[1].get("assigned_site_ids")]
    if not owner:
        pytest.skip("no ST7301 owner sign-in-able")
    return {"owner": owner[0], "limited": limited[0] if limited else None, "other": others[0] if others else None}


def sess(pair):
    return login_session(pair[0]["code"], pair[1]["phone"])


def counts(s):
    r = s.get(f"{API}/rejected-counts", timeout=60)
    assert r.status_code == 200, r.text
    return r.json()


# Auth: endpoint needs sign-in
def test_unauthenticated_401():
    r = requests.get(f"{API}/rejected-counts", timeout=30)
    assert r.status_code in (401, 403)


# Shape + IST window
def test_owner_shape_and_window(actors):
    d = counts(sess(actors["owner"]))
    ist = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date()
    assert d["days"] == 30
    assert d["to"] == ist.isoformat()
    assert d["from"] == (ist - timedelta(days=30)).isoformat()
    keys = {m["key"] for m in d["modules"]}
    assert {"bills", "payments", "challans", "expenses", "govt_receipts"} <= keys
    for m in d["modules"]:
        assert isinstance(m["count"], int) and m["count"] >= 0 and isinstance(m["label"], str)
    print({m["key"]: m["count"] for m in d["modules"]})


# Owner: badge = list total for same filter
def test_owner_parity_with_lists(actors):
    s = sess(actors["owner"])
    d = counts(s)
    w = {"checked_status": "rejected", "from_date": d["from"], "to_date": d["to"], "limit": 1}
    for m in d["modules"]:
        if m["key"] in LISTS:
            path, f = LISTS[m["key"]]
            r = s.get(API + path, params=w, timeout=60)
            assert r.status_code == 200
            assert pick(r.json(), f) == m["count"], m


# Site-limited person: only his site, challans visible, bills/payments not
def test_limited_person_scope(actors):
    if not actors["limited"]:
        pytest.skip("no site-limited person")
    s = sess(actors["limited"])
    d = counts(s)
    keys = {m["key"] for m in d["modules"]}
    print("limited keys", keys)
    assert "challans" in keys
    assert "bills" not in keys and "payments" not in keys
    ch = next(m for m in d["modules"] if m["key"] == "challans")
    r = s.get(f"{API}/challans", params={"checked_status": "rejected", "from_date": d["from"], "to_date": d["to"], "limit": 1}, timeout=60)
    assert r.status_code == 200 and r.json()["total"] == ch["count"]
    owner_ch = next(m for m in counts(sess(actors["owner"]))["modules"] if m["key"] == "challans")
    assert ch["count"] <= owner_ch["count"]


# Non-owner (checker): only modules he can view, each matching list
def test_other_person_view_rights(actors):
    if not actors["other"]:
        pytest.skip("no other non-limited person")
    s = sess(actors["other"])
    d = counts(s)
    print("other keys", {m["key"]: m["count"] for m in d["modules"]})
    w = {"checked_status": "rejected", "from_date": d["from"], "to_date": d["to"], "limit": 1}
    for m in d["modules"]:
        if m["key"] in LISTS:
            path, f = LISTS[m["key"]]
            r = s.get(API + path, params=w, timeout=60)
            assert r.status_code == 200, (m, r.status_code)
            assert pick(r.json(), f) == m["count"]
    # a module he cannot list must not be in badges
    for key, (path, _) in LISTS.items():
        if key not in {m["key"] for m in d["modules"]}:
            r = s.get(API + path, params={"limit": 1}, timeout=60)
            assert r.status_code in (401, 403) or pick(r.json(), "total") in (0, None), (key, r.status_code)
