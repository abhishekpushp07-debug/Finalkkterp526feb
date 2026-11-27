"""Pocket 5: the Dues & Advance Book right through the public URL, on the throwaway company ST7301.
A site-limited employee is refused until the Owner ticks the new right; with the tick he reads only his own sites; the tick is taken back and all is as before."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

COMPANY, OWNER, EMPLOYEE = "ST7301", "9111107301", "9111107302"
KEY, API = "reports.dues_advance_book.view", "/api/dues-advance-book"


def _access(owner, user_id):
    reply = owner.get(f"{BASE_URL}/api/access-control/users/{user_id}", timeout=60)
    assert reply.status_code == 200, reply.text
    return reply.json()


def _save(owner, user_id, role_ids, keys):
    revision = _access(owner, user_id)["access_revision"]
    reply = owner.put(f"{BASE_URL}/api/access-control/users/{user_id}", timeout=60,
                      json={"role_ids": role_ids, "direct_permission_keys": sorted(keys), "expected_revision": revision})
    assert reply.status_code == 200, reply.text


def _people(book):
    return [p for t in book["types"] for p in t["parties"]]


def test_new_right_is_given_by_name_and_shows_only_own_sites():
    owner, employee = login_session(COMPANY, OWNER), login_session(COMPANY, EMPLOYEE)
    whole = owner.get(f"{BASE_URL}{API}", timeout=120)
    assert whole.status_code == 200, whole.text
    whole = whole.json()
    assert whole["first_line"] == "All sites" and _people(whole)

    layout = owner.get(f"{BASE_URL}/api/access-control/sections", timeout=60).json()["sections"]
    section = next(row for row in layout if row["section"] == "Dues & Advance Book")
    assert section["columns"]["view"] == [KEY]

    users = owner.get(f"{BASE_URL}/api/access-control/users", params={"limit": 100}, timeout=60).json()["users"]
    user_id = next(u["id"] for u in users if u["phone"] == EMPLOYEE)
    before = _access(owner, user_id)
    assert not before["is_super_admin"] and KEY not in before["permission_keys"], "no old role may carry the new right"
    assert employee.get(f"{BASE_URL}{API}", timeout=60).status_code == 403
    assert employee.get(f"{BASE_URL}{API}/options", timeout=60).status_code == 403
    try:
        _save(owner, user_id, before["role_ids"], set(before["direct_permission_keys"]) | {KEY})
        assert KEY in _access(owner, user_id)["permission_keys"]
        options = employee.get(f"{BASE_URL}{API}/options", timeout=60)
        assert options.status_code == 200, options.text
        options = options.json()
        allowed = {s["id"] for s in options["sites"]}
        assert options["site_limited"] and allowed
        mine = employee.get(f"{BASE_URL}{API}", timeout=120)
        assert mine.status_code == 200, mine.text
        mine = mine.json()
        assert mine["first_line"] == "Aapki sites"
        everybody = {p["id"]: p for p in _people(whole)}
        for person in _people(mine):
            assert {s["site_id"] for s in person["sites"]} <= allowed, person["name"]
            theirs = [s for s in everybody[person["id"]]["sites"] if s["site_id"] in allowed]
            assert round(person["balance"], 2) == round(sum(s["balance"] for s in theirs), 2), person["name"]
        assert mine["summary"]["billed"] <= whole["summary"]["billed"]
        # asking for a site that is not his changes nothing: he still gets only his own
        other = next((s["site_id"] for p in _people(whole) for s in p["sites"] if s["site_id"] and s["site_id"] not in allowed), None)
        if other:
            sneaky = employee.get(f"{BASE_URL}{API}", params={"site_ids": other}, timeout=120)
            assert sneaky.status_code in (200, 403), sneaky.text
            if sneaky.status_code == 200:
                assert all(s["site_id"] in allowed for p in _people(sneaky.json()) for s in p["sites"])
    finally:
        _save(owner, user_id, before["role_ids"], set(before["direct_permission_keys"]))
    after = _access(owner, user_id)
    assert sorted(after["permission_keys"]) == sorted(before["permission_keys"]) and after["role_ids"] == before["role_ids"]
    assert employee.get(f"{BASE_URL}{API}", timeout=60).status_code == 403
