"""Phase 2 gap D: section-wise access. A section is ticked for an employee, ONE part is taken away:
that part's API is refused (403) while the sibling part of the same section works; the access is put back exactly."""
from auth_session_helper import BASE_URL, login_session

COMPANY, OWNER, EMPLOYEE = "NI0901", "9111100901", "9111100903"
SECTION, REMOVED_PART, SIBLING_PART = "Receipts & Income", "operations.other_income", "finance.receipt"
REMOVED_API, SIBLING_API = "/api/other-income/entries", "/api/govt-receipts"


def _access(owner, user_id):
    reply = owner.get(f"{BASE_URL}/api/access-control/users/{user_id}", timeout=60)
    assert reply.status_code == 200, reply.text
    return reply.json()


def _save(owner, user_id, role_ids, keys):
    revision = _access(owner, user_id)["access_revision"]
    reply = owner.put(f"{BASE_URL}/api/access-control/users/{user_id}", timeout=60,
                      json={"role_ids": role_ids, "direct_permission_keys": sorted(keys), "expected_revision": revision})
    assert reply.status_code == 200, reply.text


def test_part_removed_from_section_is_denied_and_sibling_works():
    owner, employee = login_session(COMPANY, OWNER), login_session(COMPANY, EMPLOYEE)
    users = owner.get(f"{BASE_URL}/api/access-control/users", params={"limit": 100}, timeout=60).json()["users"]
    user_id = next(u["id"] for u in users if u["phone"] == EMPLOYEE)
    before = _access(owner, user_id)
    assert not before["is_super_admin"] and not before["legacy_access"]
    assert f"{REMOVED_PART}.view" not in before["permission_keys"], "test employee must start without the part"
    layout = owner.get(f"{BASE_URL}/api/access-control/sections", timeout=60).json()["sections"]
    section = next(row for row in layout if row["section"] == SECTION)
    part_keys = {k for part in section["parts"] if part["key"] == REMOVED_PART for keys in part["columns"].values() for k in keys}
    section_view = set(section["columns"]["view"])
    assert f"{REMOVED_PART}.view" in section_view and f"{SIBLING_PART}.view" in section_view
    try:
        # Section ticked (View column), one part taken away.
        _save(owner, user_id, before["role_ids"], set(before["direct_permission_keys"]) | (section_view - part_keys))
        saved = _access(owner, user_id)
        assert f"{SIBLING_PART}.view" in saved["permission_keys"] and f"{REMOVED_PART}.view" not in saved["permission_keys"]
        denied = employee.get(f"{BASE_URL}{REMOVED_API}", timeout=60)
        assert denied.status_code == 403, f"removed part must be refused, got {denied.status_code} {denied.text[:200]}"
        assert employee.get(f"{BASE_URL}{SIBLING_API}", timeout=60).status_code == 200
        # The same part ticked again opens it: the refusal came from the missing part, nothing else.
        _save(owner, user_id, before["role_ids"], set(before["direct_permission_keys"]) | section_view)
        assert employee.get(f"{BASE_URL}{REMOVED_API}", timeout=60).status_code == 200
    finally:
        _save(owner, user_id, before["role_ids"], set(before["direct_permission_keys"]))
    after = _access(owner, user_id)
    assert sorted(after["permission_keys"]) == sorted(before["permission_keys"])
    assert sorted(after["direct_permission_keys"]) == sorted(before["direct_permission_keys"]) and after["role_ids"] == before["role_ids"]
    assert employee.get(f"{BASE_URL}{SIBLING_API}", timeout=60).status_code == 403
