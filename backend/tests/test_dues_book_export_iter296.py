"""Pocket 6: the export right of the Dues & Advance Book through the public URL, on the throwaway company ST7301.
View alone opens the screen but makes no file; with Export the site-limited employee's Excel holds only his own sites; both ticks are taken back."""
import io
import os
import sys
import time

from openpyxl import load_workbook

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

COMPANY, OWNER, EMPLOYEE = "ST7301", "9111107301", "9111107302"
VIEW, EXPORT, API = "reports.dues_advance_book.view", "reports.dues_advance_book.export", "/api/dues-advance-book"


def _access(owner, user_id):
    reply = owner.get(f"{BASE_URL}/api/access-control/users/{user_id}", timeout=60)
    assert reply.status_code == 200, reply.text
    return reply.json()


def _save(owner, user_id, role_ids, keys):
    revision = _access(owner, user_id)["access_revision"]
    reply = owner.put(f"{BASE_URL}/api/access-control/users/{user_id}", timeout=60,
                      json={"role_ids": role_ids, "direct_permission_keys": sorted(keys), "expected_revision": revision})
    assert reply.status_code == 200, reply.text


def _file(session, fmt, **params):
    started = session.post(f"{BASE_URL}{API}/files/{fmt}", params=params, timeout=60)
    assert started.status_code == 200, started.text
    job = started.json()
    for _ in range(120):
        if job["status"] != "running":
            break
        time.sleep(0.5)
        job = session.get(f"{BASE_URL}{API}/files/{job['id']}", timeout=60).json()
    assert job["status"] == "done", job
    got = session.get(f"{BASE_URL}{API}/files/{job['id']}/download", timeout=120)
    assert got.status_code == 200 and len(got.content) == job["size"], got.status_code
    return job, got.content


def _site_rows(content):
    rows = list(load_workbook(io.BytesIO(content), read_only=True)["Site-wise"].iter_rows(values_only=True))
    return [dict(zip(rows[0], row)) for row in rows[1:]]


def test_export_right_is_its_own_tick_and_keeps_to_own_sites():
    owner, employee = login_session(COMPANY, OWNER), login_session(COMPANY, EMPLOYEE)
    users = owner.get(f"{BASE_URL}/api/access-control/users", params={"limit": 100}, timeout=60).json()["users"]
    user_id = next(u["id"] for u in users if u["phone"] == EMPLOYEE)
    before = _access(owner, user_id)
    assert VIEW not in before["permission_keys"] and EXPORT not in before["permission_keys"], "no old role may carry the new rights"
    layout = owner.get(f"{BASE_URL}/api/access-control/sections", timeout=60).json()["sections"]
    section = next(row for row in layout if row["section"] == "Dues & Advance Book")
    assert section["columns"]["view"] == [VIEW] and section["columns"]["export"] == [EXPORT]

    # the Owner: PDF book and Excel in one call each, the Excel equal to the screen
    whole = owner.get(f"{BASE_URL}{API}", timeout=120).json()
    job, pdf = _file(owner, "pdf")
    assert pdf[:5] == b"%PDF-" and job["pages"] >= 3 and job["name"].startswith("Dues-Advance-Book-") and job["name"].endswith(".pdf")
    _, excel = _file(owner, "xlsx")
    screen = [(p["name"], s["site_name"], s["baaki"], s["status"]) for t in whole["types"] for p in t["parties"] for s in p["sites"]]
    assert [(r["Individual"], r["Site"], r["Baaki"], r["Status"]) for r in _site_rows(excel)] == screen
    try:
        _save(owner, user_id, before["role_ids"], set(before["direct_permission_keys"]) | {VIEW})
        assert employee.get(f"{BASE_URL}{API}", timeout=120).status_code == 200
        assert employee.post(f"{BASE_URL}{API}/files/xlsx", timeout=60).status_code == 403, "View alone must not make a file"
        assert employee.post(f"{BASE_URL}{API}/files/pdf", timeout=60).status_code == 403

        _save(owner, user_id, before["role_ids"], set(before["direct_permission_keys"]) | {VIEW, EXPORT})
        mine = employee.get(f"{BASE_URL}{API}", timeout=120).json()
        allowed = {s["id"]: s["name"] for s in employee.get(f"{BASE_URL}{API}/options", timeout=60).json()["sites"]}
        assert mine["first_line"] == "Aapki sites" and allowed
        _, limited = _file(employee, "xlsx")
        rows = _site_rows(limited)
        assert rows and {r["Site"] for r in rows} <= set(allowed.values())
        assert [(r["Individual"], r["Site"], r["Baaki"], r["Status"]) for r in rows] == \
               [(p["name"], s["site_name"], s["baaki"], s["status"]) for t in mine["types"] for p in t["parties"] for s in p["sites"]]
        saar = {row[0]: row[1] for row in load_workbook(io.BytesIO(limited), read_only=True)["Saar"].iter_rows(values_only=True) if row[0]}
        assert saar["Filter"].startswith("Aapki sites")
        limited_job, _ = _file(employee, "pdf")
        assert limited_job["individuals"] == mine["summary"]["count"]
        # the Owner's file cannot be fetched by the employee, and the other way round
        assert employee.get(f"{BASE_URL}{API}/files/{job['id']}/download", timeout=60).status_code == 404
        assert owner.get(f"{BASE_URL}{API}/files/{limited_job['id']}", timeout=60).status_code == 404
    finally:
        _save(owner, user_id, before["role_ids"], set(before["direct_permission_keys"]))
    after = _access(owner, user_id)
    assert sorted(after["permission_keys"]) == sorted(before["permission_keys"]) and after["role_ids"] == before["role_ids"]
    assert employee.get(f"{BASE_URL}{API}", timeout=60).status_code == 403
    assert employee.post(f"{BASE_URL}{API}/files/pdf", timeout=60).status_code == 403
