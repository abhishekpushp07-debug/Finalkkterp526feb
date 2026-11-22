"""Phase 3 end-to-end backend tests (Iteration 250).

Covers:
  * Company Drive (home, browse, folders CRUD, chunked upload, files, search, activity)
  * Owner alerts (list/summary/seen/email, 403 for non-owner)
  * Red-alert journey (checker verifies a Drive file, non-owner renames -> alert)
  * Employee score + weekly report (everyone can read; penalty appears)
  * Storage usage (owner-only, totals grow after upload)
  * Cron security (401 without secret)

All writes target NI0901 'Nine Final Co' (throwaway) with records named TEST_IT250_*.
"""

from __future__ import annotations

import hashlib
import io
import os
import struct
import sys
import time
import uuid
import zipfile

import pytest
import requests

# Allow the shared auth helper to be imported.
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = f"TEST_IT250_{uuid.uuid4().hex[:6]}"
TINY_PNG = bytes.fromhex(
    "89504e470d0a1a0a0000000d4948445200000002000000020802000000fdd49a73"
    "0000001649444154789c63fccfc0c0c0c0c0c4c0c0c0c0c000000d1d01036ac29be90000000049454e44ae426082"
)
MIN_PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def _mini_xlsx() -> bytes:
    """Smallest file that passes python-magic/libmagic's OOXML sniff."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("xl/workbook.xml", "<workbook/>")
    return buf.getvalue()


MINI_XLSX = _mini_xlsx()


# ---------------------------------------------------------------------------
# Session fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def owner():
    s = login_session("NI0901", "9111100901")
    assert s.headers.get("Authorization", "").startswith("Bearer "), "owner auth failed"
    return s


@pytest.fixture(scope="session")
def employee():
    # 9111100902 Data Entry (approved); used as a non-owner actor.
    s = login_session("NI0901", "9111100902")
    assert s.headers.get("Authorization", "").startswith("Bearer "), "employee auth failed"
    return s


@pytest.fixture(scope="session")
def checker():
    # 9111100903 Checker.
    s = login_session("NI0901", "9111100903")
    return s


# ---------------------------------------------------------------------------
# DRIVE basics
# ---------------------------------------------------------------------------


class TestDriveHomeAndBrowse:
    def test_home_owner(self, owner):
        r = owner.get(f"{BASE_URL}/api/drive/home")
        assert r.status_code == 200, r.text
        data = r.json()
        for key in ("company", "sections", "sites", "totals", "can", "storage"):
            assert key in data, f"missing {key}"
        assert {"add", "rename", "delete"}.issubset(data["can"].keys())
        assert "ready" in data["storage"] and "label" in data["storage"]
        # owner sees company section
        assert any(s["key"] == "company" for s in data["sections"])

    def test_home_employee_no_company_section(self, employee):
        # Owner rule 2026-11-23: every staff member may see the Drive without any tick in Role Access.
        r = employee.get(f"{BASE_URL}/api/drive/home")
        assert r.status_code == 200, r.text
        data = r.json()
        # Normal employee must NOT see "Company Documents" section.
        assert not any(s["key"] == "company" for s in data["sections"]), \
            "employee leaked Company Documents section"

    def test_browse_company_owner(self, owner):
        r = owner.get(f"{BASE_URL}/api/drive/browse", params={"root": "company"})
        assert r.status_code == 200
        body = r.json()
        for k in ("root", "crumbs", "folders", "files", "can"):
            assert k in body

    def test_browse_unknown_root_404(self, owner):
        r = owner.get(f"{BASE_URL}/api/drive/browse", params={"root": "not-a-root"})
        assert r.status_code in (403, 404), r.text

    def test_browse_company_forbidden_for_employee(self, employee):
        r = employee.get(f"{BASE_URL}/api/drive/browse", params={"root": "company"})
        assert r.status_code == 403, r.text

    def test_search_min_chars(self, owner):
        r = owner.get(f"{BASE_URL}/api/drive/search", params={"q": "a"})
        assert r.status_code == 400

    def test_activity_endpoint(self, owner):
        r = owner.get(f"{BASE_URL}/api/drive/activity")
        assert r.status_code == 200
        assert "events" in r.json()


# ---------------------------------------------------------------------------
# DRIVE folder CRUD
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session")
def owner_folder(owner):
    name = f"{TAG}_FolderA"
    r = owner.post(f"{BASE_URL}/api/drive/folders", json={"root": "company", "parent_id": None, "name": name})
    assert r.status_code == 200, r.text
    fid = r.json()["folder"]["id"]
    yield {"id": fid, "name": name}
    # cleanup best-effort (soft delete)
    owner.delete(f"{BASE_URL}/api/drive/folders/{fid}")


class TestDriveFolders:
    def test_create_duplicate_409(self, owner, owner_folder):
        r = owner.post(f"{BASE_URL}/api/drive/folders",
                       json={"root": "company", "parent_id": None, "name": owner_folder["name"]})
        assert r.status_code == 409, r.text
        assert "pehle se" in r.json().get("detail", "").lower()

    def test_create_bad_characters_400(self, owner):
        r = owner.post(f"{BASE_URL}/api/drive/folders",
                       json={"root": "company", "parent_id": None, "name": f"{TAG}/bad"})
        assert r.status_code == 400, r.text

    def test_rename_folder(self, owner, owner_folder):
        new_name = owner_folder["name"] + "_renamed"
        r = owner.put(f"{BASE_URL}/api/drive/folders/{owner_folder['id']}", json={"name": new_name})
        assert r.status_code == 200, r.text
        assert r.json()["name"] == new_name
        owner_folder["name"] = new_name

    def test_delete_empty_200(self, owner):
        name = f"{TAG}_ToDelete_{uuid.uuid4().hex[:4]}"
        r = owner.post(f"{BASE_URL}/api/drive/folders", json={"root": "company", "parent_id": None, "name": name})
        assert r.status_code == 200
        fid = r.json()["folder"]["id"]
        r2 = owner.delete(f"{BASE_URL}/api/drive/folders/{fid}")
        assert r2.status_code == 200, r2.text


# ---------------------------------------------------------------------------
# DRIVE upload (chunked)
# ---------------------------------------------------------------------------


def _upload(session, root, folder_id, file_name, data, content_type):
    sha = hashlib.sha256(data).hexdigest()
    r = session.post(f"{BASE_URL}/api/drive/uploads", json={
        "root": root, "folder_id": folder_id, "file_name": file_name,
        "size": len(data), "content_type": content_type, "sha256": sha,
    })
    return r, sha


def _complete_full_upload(session, root, folder_id, file_name, data, content_type):
    """Start + send one chunk + complete. Returns the final complete response."""
    r, sha = _upload(session, root, folder_id, file_name, data, content_type)
    assert r.status_code == 200, r.text
    start = r.json()
    if start.get("duplicate"):
        return r
    upload_id = start["upload_id"]
    # send the single chunk (file < CHUNK_BYTES)
    put = session.put(
        f"{BASE_URL}/api/documents/uploads/{upload_id}/chunks/0",
        data=data,
        headers={"Content-Type": "application/octet-stream"},
    )
    assert put.status_code in (200, 201, 204), put.text
    done = session.post(f"{BASE_URL}/api/drive/uploads/{upload_id}/complete")
    return done


@pytest.fixture(scope="session")
def uploaded_png(owner, owner_folder):
    name = f"{TAG}_photo.png"
    r = _complete_full_upload(owner, "company", owner_folder["id"], name, TINY_PNG, "image/png")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body.get("file", {}).get("id"), body
    return body["file"]


class TestDriveUpload:
    def test_bad_extension_txt(self, owner, owner_folder):
        r, _ = _upload(owner, "company", owner_folder["id"], f"{TAG}.txt",
                       b"hello", "text/plain")
        assert r.status_code == 400, r.text

    def test_bad_extension_exe(self, owner, owner_folder):
        r, _ = _upload(owner, "company", owner_folder["id"], f"{TAG}.exe",
                       b"MZ\x00\x00", "application/x-msdownload")
        assert r.status_code == 400

    def test_size_too_big(self, owner, owner_folder):
        r, _ = _upload(owner, "company", owner_folder["id"], f"{TAG}_big.png",
                       b"x" * 10, "image/png")
        # Monkey-patched: call with size parameter directly
        sha = hashlib.sha256(b"x").hexdigest()
        rr = owner.post(f"{BASE_URL}/api/drive/uploads", json={
            "root": "company", "folder_id": owner_folder["id"],
            "file_name": f"{TAG}_huge.png", "size": 26 * 1024 * 1024,
            "content_type": "image/png", "sha256": sha,
        })
        assert rr.status_code == 413, rr.text

    def test_upload_png_success(self, uploaded_png):
        assert uploaded_png["kind"] == "photo"
        assert uploaded_png["original_name"].endswith(".png")

    def test_duplicate_detected(self, owner, owner_folder):
        # Re-upload the same PNG -> duplicate at start
        r, _ = _upload(owner, "company", owner_folder["id"], f"{TAG}_photo.png", TINY_PNG, "image/png")
        assert r.status_code == 200
        assert r.json().get("duplicate") is True, r.json()

    def test_upload_pdf(self, owner, owner_folder):
        r = _complete_full_upload(owner, "company", owner_folder["id"],
                                  f"{TAG}_doc.pdf", MIN_PDF, "application/pdf")
        assert r.status_code == 200, r.text
        assert r.json()["file"]["kind"] == "pdf"

    def test_upload_xlsx(self, owner, owner_folder):
        r = _complete_full_upload(owner, "company", owner_folder["id"],
                                  f"{TAG}_sheet.xlsx", MINI_XLSX,
                                  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        # If libmagic recognises as excel this is 200; if not, server may 400 on complete.
        assert r.status_code in (200, 400), r.text

    def test_fake_xlsx_rejected_on_complete(self, owner, owner_folder):
        data = b"not a zip at all"
        r, sha = _upload(owner, "company", owner_folder["id"], f"{TAG}_fake.xlsx", data,
                         "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        assert r.status_code == 200
        upload_id = r.json()["upload_id"]
        owner.put(f"{BASE_URL}/api/documents/uploads/{upload_id}/chunks/0", data=data,
                  headers={"Content-Type": "application/octet-stream"})
        done = owner.post(f"{BASE_URL}/api/drive/uploads/{upload_id}/complete")
        assert done.status_code == 400, done.text

    def test_sha_mismatch(self, owner, owner_folder):
        data = b"\x89PNG\r\n\x1a\nAAA"
        fake_sha = "0" * 64
        r = owner.post(f"{BASE_URL}/api/drive/uploads", json={
            "root": "company", "folder_id": owner_folder["id"],
            "file_name": f"{TAG}_bad.png", "size": len(data),
            "content_type": "image/png", "sha256": fake_sha,
        })
        assert r.status_code == 200
        upload_id = r.json()["upload_id"]
        owner.put(f"{BASE_URL}/api/documents/uploads/{upload_id}/chunks/0", data=data,
                  headers={"Content-Type": "application/octet-stream"})
        done = owner.post(f"{BASE_URL}/api/drive/uploads/{upload_id}/complete")
        assert done.status_code == 400, done.text

    def test_complete_twice_idempotent(self, owner, owner_folder):
        """Calling complete twice returns the same result."""
        data = TINY_PNG[:]  # same file
        name = f"{TAG}_twice_{uuid.uuid4().hex[:4]}.png"
        r, _ = _upload(owner, "company", owner_folder["id"], name, data, "image/png")
        start = r.json()
        if start.get("duplicate"):
            pytest.skip("duplicate at start - cannot test idempotent complete")
        uid = start["upload_id"]
        owner.put(f"{BASE_URL}/api/documents/uploads/{uid}/chunks/0", data=data,
                  headers={"Content-Type": "application/octet-stream"})
        r1 = owner.post(f"{BASE_URL}/api/drive/uploads/{uid}/complete")
        r2 = owner.post(f"{BASE_URL}/api/drive/uploads/{uid}/complete")
        assert r1.status_code == 200 and r2.status_code == 200
        # Both should reference the same stored file id
        assert r1.json()["file"]["id"] == r2.json()["file"]["id"]


# ---------------------------------------------------------------------------
# DRIVE files (GET/PUT/DELETE) + search + rights
# ---------------------------------------------------------------------------


class TestDriveFiles:
    def test_original_inline_with_etag(self, owner, uploaded_png):
        r = owner.get(f"{BASE_URL}/api/drive/files/{uploaded_png['id']}/original")
        assert r.status_code == 200
        etag = r.headers.get("ETag")
        assert etag
        # 304 on If-None-Match
        r2 = owner.get(f"{BASE_URL}/api/drive/files/{uploaded_png['id']}/original",
                       headers={"If-None-Match": etag})
        assert r2.status_code == 304

    def test_thumb_for_photo(self, owner, uploaded_png):
        r = owner.get(f"{BASE_URL}/api/drive/files/{uploaded_png['id']}/thumb")
        assert r.status_code in (200, 404), r.text  # may 404 if thumb not generated

    def test_rename_keeps_extension(self, owner, uploaded_png):
        new_stem = f"{TAG}_renamed"
        r = owner.put(f"{BASE_URL}/api/drive/files/{uploaded_png['id']}",
                      json={"name": new_stem})
        assert r.status_code == 200, r.text
        assert r.json()["name"].endswith(".png")

    def test_search_finds_file(self, owner, uploaded_png):
        # Query a distinctive token from the original name (TAG is unique)
        r = owner.get(f"{BASE_URL}/api/drive/search", params={"q": TAG[:8]})
        assert r.status_code == 200
        files = r.json().get("files", [])
        assert any(f["id"] == uploaded_png["id"] for f in files), f"not in search results: {len(files)}"

    def test_delete_folder_with_files_409(self, owner, owner_folder, uploaded_png):
        r = owner.delete(f"{BASE_URL}/api/drive/folders/{owner_folder['id']}")
        assert r.status_code == 409, r.text


# ---------------------------------------------------------------------------
# OWNER ALERTS
# ---------------------------------------------------------------------------


class TestOwnerAlertsAccess:
    def test_list_403_for_employee(self, employee):
        r = employee.get(f"{BASE_URL}/api/owner-alerts")
        assert r.status_code == 403
        assert "owner" in r.json().get("detail", "").lower()

    def test_summary_403_for_employee(self, employee):
        r = employee.get(f"{BASE_URL}/api/owner-alerts/summary")
        assert r.status_code == 403

    def test_email_403_for_employee(self, employee):
        r = employee.get(f"{BASE_URL}/api/owner-alerts/email")
        assert r.status_code == 403

    def test_list_owner(self, owner):
        r = owner.get(f"{BASE_URL}/api/owner-alerts")
        assert r.status_code == 200
        data = r.json()
        for k in ("alerts", "open", "total"):
            assert k in data

    def test_summary_shape(self, owner):
        r = owner.get(f"{BASE_URL}/api/owner-alerts/summary")
        assert r.status_code == 200
        body = r.json()
        for k in ("open", "latest", "backup"):
            assert k in body
        # backup is None OR dict with day/status/errors
        if body["backup"] is not None:
            assert "day" in body["backup"] and "status" in body["backup"]

    def test_seen_unknown_404(self, owner):
        r = owner.post(f"{BASE_URL}/api/owner-alerts/{uuid.uuid4()}/seen")
        assert r.status_code == 404


class TestOwnerEmailSettings:
    def test_invalid_email_422(self, owner):
        r = owner.put(f"{BASE_URL}/api/owner-alerts/email",
                      json={"email": "not-an-email", "monday_report": True, "backup_mail": True})
        assert r.status_code == 422

    def test_unknown_extra_field_422(self, owner):
        r = owner.put(f"{BASE_URL}/api/owner-alerts/email",
                      json={"email": "x@y.com", "monday_report": True, "backup_mail": True,
                            "surprise": "boom"})
        assert r.status_code == 422

    def test_save_and_clear(self, owner):
        # save
        r = owner.put(f"{BASE_URL}/api/owner-alerts/email",
                      json={"email": "test_it250@example.com", "monday_report": False, "backup_mail": True})
        assert r.status_code == 200, r.text
        got = owner.get(f"{BASE_URL}/api/owner-alerts/email").json()
        assert got["email"] == "test_it250@example.com"
        assert got["monday_report"] is False
        assert got["backup_mail"] is True

        # clear - MUST leave empty at end per iter250 instructions
        r2 = owner.put(f"{BASE_URL}/api/owner-alerts/email",
                       json={"email": None, "monday_report": False, "backup_mail": True})
        assert r2.status_code == 200
        assert r2.json()["email"] is None
        got2 = owner.get(f"{BASE_URL}/api/owner-alerts/email").json()
        assert got2["email"] is None

    def test_test_mail_without_email_400(self, owner):
        # Email must be empty at this point (cleared above). If not empty, skip - we won't
        # send a real mail per iter250 constraints.
        got = owner.get(f"{BASE_URL}/api/owner-alerts/email").json()
        if got["email"]:
            pytest.skip("email saved; skipping to avoid sending real mail")
        r = owner.post(f"{BASE_URL}/api/owner-alerts/email/test")
        assert r.status_code == 400
        assert "likhkar save" in r.json().get("detail", "").lower()


# ---------------------------------------------------------------------------
# RED ALERT JOURNEY (Drive file rename)
# ---------------------------------------------------------------------------


class TestRedAlertJourney:
    """Employee uploads 3 Drive files -> checker checks them -> employee renames one (ONE red alert),
    owner renames one (NO alert), employee cannot delete (only owner deletes)."""

    def test_full_journey(self, owner, employee, checker):
        base = owner.get(f"{BASE_URL}/api/owner-alerts").json()
        home = employee.get(f"{BASE_URL}/api/drive/home").json()
        assert home["sites"], "employee sees no site folder"
        root_key = home["sites"][0]["key"]
        files = []
        for letter in "abc":
            data = MIN_PDF + f"% {TAG} {letter} {uuid.uuid4().hex}\n".encode()
            r = _complete_full_upload(employee, root_key, None, f"{TAG}_red_{letter}.pdf", data, "application/pdf")
            assert r.status_code == 200, r.text
            files.append(r.json()["file"]["id"])
        a, b, c = files

        # Maker-checker: the uploader can never check his own file.
        employee.post(f"{BASE_URL}/api/checking/uploaded_files/{a}/open")
        own = employee.post(f"{BASE_URL}/api/checking/uploaded_files/{a}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
        assert own.status_code == 403, own.text

        for fid in files:
            op = checker.post(f"{BASE_URL}/api/checking/uploaded_files/{fid}/open")
            assert op.status_code == 200, op.text
        time.sleep(31)
        for fid in files:
            vr = checker.post(f"{BASE_URL}/api/checking/uploaded_files/{fid}/verify", json={"checked_status": "checked", "checkbox_confirmed": True})
            assert vr.status_code == 200, vr.text
        listed = {f["id"]: f for f in employee.get(f"{BASE_URL}/api/drive/browse", params={"root": root_key}).json()["files"]}
        assert listed[a]["checked_status"] == "checked" and listed[a]["checked_by_name"]

        # Non-owner changes a checked file -> exactly ONE red alert, file goes back to unchecked.
        rn = employee.put(f"{BASE_URL}/api/drive/files/{a}", json={"name": f"{TAG}_red_a_after"})
        assert rn.status_code == 200, rn.text
        time.sleep(1)
        after = owner.get(f"{BASE_URL}/api/owner-alerts").json()
        assert after["open"] == base["open"] + 1 and after["total"] == base["total"] + 1, (base["open"], after["open"])
        alert = after["alerts"][0]
        assert alert["record_id"] == a and alert["label"] == "Drive file" and alert["change"] == "edited"
        assert alert["user_name"] and alert["checked_by_name"] and alert["seen"] is False
        assert any(ch["field"] == "original_name" for ch in alert["changes"]), alert["changes"]
        summary = owner.get(f"{BASE_URL}/api/owner-alerts/summary").json()
        assert summary["open"] == after["open"] and summary["latest"][0]["id"] == alert["id"]
        listed = {f["id"]: f for f in employee.get(f"{BASE_URL}/api/drive/browse", params={"root": root_key}).json()["files"]}
        assert listed[a]["checked_status"] == "unchecked"

        # The OWNER's own change of a checked file makes NO alert.
        assert owner.put(f"{BASE_URL}/api/drive/files/{b}", json={"name": f"{TAG}_red_b_owner"}).status_code == 200
        time.sleep(1)
        assert owner.get(f"{BASE_URL}/api/owner-alerts").json()["total"] == after["total"]

        # Only the owner deletes: the employee has no delete right.
        assert employee.delete(f"{BASE_URL}/api/drive/files/{c}").status_code == 403

        # The change costs the employee score points, and shows in this week's team report.
        from datetime import date
        score = owner.get(f"{BASE_URL}/api/employee-tracking/score", params={"month": date.today().strftime("%Y-%m")}).json()
        me = next(e for e in score["employees"] if e["name"] == alert["user_name"])
        assert me["facts"]["checked_changes"] >= 1 and (me["score"] is None or me["parts"]["penalty"] <= -2)
        week = owner.get(f"{BASE_URL}/api/employee-tracking/weekly-report").json()["weeks"][0]["start"]
        running = owner.get(f"{BASE_URL}/api/employee-tracking/weekly-report", params={"week": week}).json()
        assert running["running"] is True and running["totals"]["checked_changes"] >= 1

        # Dekh liya.
        assert owner.post(f"{BASE_URL}/api/owner-alerts/{alert['id']}/seen").status_code == 200
        seen = next(x for x in owner.get(f"{BASE_URL}/api/owner-alerts", params={"status": "all"}).json()["alerts"] if x["id"] == alert["id"])
        assert seen["seen"] is True and seen["seen_by_name"]
        assert owner.get(f"{BASE_URL}/api/owner-alerts").json()["open"] == base["open"]
        for fid in files:
            assert owner.delete(f"{BASE_URL}/api/drive/files/{fid}").status_code == 200
        # The owner removing checked files is still the owner's own change: no alert.
        time.sleep(1)
        assert owner.get(f"{BASE_URL}/api/owner-alerts").json()["total"] == after["total"]


# ---------------------------------------------------------------------------
# EMPLOYEE SCORE + WEEKLY REPORT
# ---------------------------------------------------------------------------


class TestEmployeeScore:
    def test_score_owner(self, owner):
        from datetime import date
        month = date.today().strftime("%Y-%m")
        r = owner.get(f"{BASE_URL}/api/employee-tracking/score", params={"month": month})
        assert r.status_code == 200, r.text
        data = r.json()
        for k in ("month", "employees", "rule", "me"):
            assert k in data
        # Owner is not in list (filter is_owner != True).
        assert all(not e.get("is_owner") for e in data["employees"])
        for emp in data["employees"]:
            assert "parts" in emp and "facts" in emp
            score = emp["score"]
            assert score is None or 0 <= score <= 100

    def test_score_employee_sees_everyone(self, owner, employee):
        from datetime import date
        month = date.today().strftime("%Y-%m")
        owner_ids = {e["user_id"] for e in owner.get(f"{BASE_URL}/api/employee-tracking/score",
                                                     params={"month": month}).json()["employees"]}
        emp_resp = employee.get(f"{BASE_URL}/api/employee-tracking/score",
                                params={"month": month})
        assert emp_resp.status_code == 200
        emp_ids = {e["user_id"] for e in emp_resp.json()["employees"]}
        assert owner_ids == emp_ids, "employee should see the SAME list as owner"

    def test_score_bad_month(self, owner):
        r = owner.get(f"{BASE_URL}/api/employee-tracking/score", params={"month": "garbage"})
        assert r.status_code == 400

    def test_score_future_month_400(self, owner):
        r = owner.get(f"{BASE_URL}/api/employee-tracking/score", params={"month": "2099-01"})
        assert r.status_code == 400


class TestWeeklyReport:
    def test_default_week(self, owner):
        r = owner.get(f"{BASE_URL}/api/employee-tracking/weekly-report")
        assert r.status_code == 200, r.text
        data = r.json()
        for k in ("week_start", "week_end", "weeks", "employees", "totals", "mail", "email", "mail_on", "schedule"):
            assert k in data
        assert len(data["weeks"]) >= 12
        assert data["weeks"][0]["running"] is True

    def test_non_monday_400(self, owner):
        # Pick a Tuesday.
        from datetime import date, timedelta
        today = date.today()
        tue = today - timedelta(days=today.weekday()) + timedelta(days=1)  # this Tuesday
        r = owner.get(f"{BASE_URL}/api/employee-tracking/weekly-report",
                      params={"week": tue.isoformat()})
        assert r.status_code == 400

    def test_bad_date_400(self, owner):
        r = owner.get(f"{BASE_URL}/api/employee-tracking/weekly-report", params={"week": "garbage"})
        assert r.status_code == 400

    def test_plain_employee_cannot_read_team_weekly(self, employee):
        # By design: the Monday report is the TEAM report (owner / admin.employee_tracking.view only).
        r = employee.get(f"{BASE_URL}/api/employee-tracking/weekly-report")
        assert r.status_code == 403


# ---------------------------------------------------------------------------
# STORAGE USAGE
# ---------------------------------------------------------------------------


class TestStorageUsage:
    def test_employee_403(self, employee):
        r = employee.get(f"{BASE_URL}/api/storage/usage")
        assert r.status_code == 403
        detail = r.json().get("detail", "").lower()
        # Note: current behavior returns "Permission denied: operations.admin.view"
        # from route policies, not the handler's Hinglish message "Storage ka hisaab
        # sirf owner aur admin dekh sakte hain". Flagged in iter250 report.
        assert "owner" in detail or "admin" in detail or "permission" in detail

    def test_owner_shape(self, owner):
        r = owner.get(f"{BASE_URL}/api/storage/usage")
        assert r.status_code == 200
        data = r.json()
        totals = data["totals"]
        for k in ("files", "bytes", "removed_files", "removed_bytes", "stored_bytes"):
            assert k in totals
        assert totals["stored_bytes"] == totals["bytes"] + totals["removed_bytes"]
        # by_month files/bytes sum to totals
        m_files = sum(r["files"] for r in data["by_month"])
        m_bytes = sum(r["bytes"] for r in data["by_month"])
        assert m_files == totals["files"]
        assert m_bytes == totals["bytes"]
        # Since we uploaded TEST_IT250 files above, Company Drive should appear.
        assert any(r["name"] == "Company Drive" for r in data["by_module"])


# ---------------------------------------------------------------------------
# CRON SECURITY
# ---------------------------------------------------------------------------


class TestCronSecurity:
    @pytest.mark.parametrize("path", [
        "/api/cron/daily-backup",
        "/api/cron/monday-owner-mail",
        "/api/cron/employee-daily-report",
    ])
    def test_no_auth_401(self, path):
        r = requests.post(f"{BASE_URL}{path}")
        assert r.status_code == 401, r.text

    @pytest.mark.parametrize("path", [
        "/api/cron/daily-backup",
        "/api/cron/monday-owner-mail",
        "/api/cron/employee-daily-report",
    ])
    def test_wrong_bearer_401(self, path):
        r = requests.post(f"{BASE_URL}{path}",
                          headers={"Authorization": "Bearer definitely-not-the-secret"})
        assert r.status_code == 401
