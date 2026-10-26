import json
import os
import time
from pathlib import Path

import pymongo
import pytest
import requests
from dotenv import dotenv_values


# Iteration 107: backup safety boundary, authorization guardrails, and fail-closed destructive endpoints.
BASE_URL = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")

JO_CODE = "JO2026"
JO_OWNER_PHONE = "9000000201"
JO_AUDITOR_PHONE = "9000000208"
JO_MEERA_PHONE = "9000000202"
XX_CODE = "XX0000"
XX_OWNER_PHONE = "1"


def _session() -> requests.Session:
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    return s


def _login(company_code: str, phone: str) -> requests.Session:
    s = _session()
    resp = None
    for _ in range(4):
        resp = s.post(
            f"{BASE_URL}/api/auth/login",
            json={"company_code": company_code, "phone": phone},
            timeout=30,
        )
        if resp.status_code != 429:
            break
        retry_after = resp.headers.get("Retry-After")
        wait_s = int(retry_after) if retry_after and retry_after.isdigit() else 12
        time.sleep(wait_s)
    assert resp is not None
    assert resp.status_code == 200, f"login failed for {company_code}/{phone}: {resp.status_code}"
    token = resp.json()["token"]
    s.headers.update({"Authorization": f"Bearer {token}"})
    return s


def _backend_env() -> dict:
    return dotenv_values("/app/backend/.env")


def _backup_logs_count() -> int:
    env = _backend_env()
    client = pymongo.MongoClient(env["MONGO_URL"])
    try:
        return int(client[env["DB_NAME"]].backup_logs.count_documents({}))
    finally:
        client.close()


@pytest.fixture(scope="module")
def sessions() -> dict:
    return {
        "jo_owner": _login(JO_CODE, JO_OWNER_PHONE),
        "jo_auditor": _login(JO_CODE, JO_AUDITOR_PHONE),
        "jo_meera": _login(JO_CODE, JO_MEERA_PHONE),
        "xx_owner": _login(XX_CODE, XX_OWNER_PHONE),
        "anon": _session(),
    }


def test_source_guards_present_before_post_calls():
    backup_src = Path("/app/backend/routers/backup.py").read_text(encoding="utf-8")
    admin_src = Path("/app/backend/routers/admin.py").read_text(encoding="utf-8")

    # Guard presence checks before any endpoint probing
    assert "@router.post(\"/run\")" in backup_src
    assert "@router.post(\"/cleanup\")" in backup_src
    assert "@router.post(\"/restore\")" in backup_src
    assert "@router.post(\"/restore-yesterday\")" in backup_src
    assert "@router.post(\"/wipe\")" in backup_src
    assert "Depends(require_ceo)" in backup_src
    assert "@router.post(\"/admin/factory-reset\")" in admin_src
    assert "@router.get(\"/admin/factory-reset/preview\")" in admin_src
    assert "Depends(require_ceo)" in admin_src


def test_readyz_remains_200():
    resp = requests.get(f"{BASE_URL}/api/readyz", timeout=30)
    assert resp.status_code == 200
    payload = resp.json()
    assert payload.get("ready") is True


def test_backup_health_owner_gets_only_typed_redacted_payload(sessions):
    resp = sessions["jo_owner"].get(f"{BASE_URL}/api/admin/backups", timeout=30)
    assert resp.status_code == 200
    data = resp.json()

    expected_keys = {
        "status",
        "automated_daily_backup",
        "off_server_verified",
        "recovery_verified",
        "can_run_backup",
        "can_restore",
        "message",
    }
    assert set(data.keys()) == expected_keys
    assert data["status"] == "blocked"
    assert data["automated_daily_backup"] is False
    assert data["off_server_verified"] is False
    assert data["recovery_verified"] is False
    assert data["can_run_backup"] is False
    assert data["can_restore"] is False
    assert isinstance(data["message"], str) and len(data["message"]) > 10

    body_l = json.dumps(data).lower()
    for forbidden in [
        "backup_name",
        "filename",
        "path",
        "db_name",
        "count",
        "started_at",
        "logs",
        "archive",
    ]:
        assert forbidden not in body_l


def test_backup_health_auditor_is_403_and_unauth_is_401(sessions):
    forbidden = sessions["jo_auditor"].get(f"{BASE_URL}/api/admin/backups", timeout=30)
    assert forbidden.status_code == 403

    unauth = sessions["anon"].get(f"{BASE_URL}/api/admin/backups", timeout=30)
    assert unauth.status_code == 401


def test_destructive_and_history_endpoints_block_tenant_roles_before_execution(sessions):
    guarded_paths = [
        ("GET", "/api/admin/backups/history"),
        ("POST", "/api/admin/backups/run"),
        ("POST", "/api/admin/backups/cleanup"),
        ("POST", "/api/admin/backups/restore"),
        ("POST", "/api/admin/backups/restore-yesterday"),
        ("POST", "/api/admin/backups/wipe"),
        ("POST", "/api/admin/factory-reset"),
        ("GET", "/api/admin/factory-reset/preview"),
    ]
    for actor in ["jo_owner", "jo_auditor", "jo_meera", "xx_owner"]:
        client = sessions[actor]
        for method, path in guarded_paths:
            if method == "GET":
                resp = client.get(f"{BASE_URL}{path}", timeout=30)
            else:
                resp = client.post(f"{BASE_URL}{path}", json={}, timeout=30)
            assert resp.status_code == 403, f"{actor} {method} {path} => {resp.status_code}"


def test_destructive_and_history_endpoints_unauth_is_401(sessions):
    anon = sessions["anon"]
    guarded_paths = [
        ("GET", "/api/admin/backups/history"),
        ("POST", "/api/admin/backups/run"),
        ("POST", "/api/admin/backups/cleanup"),
        ("POST", "/api/admin/backups/restore"),
        ("POST", "/api/admin/backups/restore-yesterday"),
        ("POST", "/api/admin/backups/wipe"),
        ("POST", "/api/admin/factory-reset"),
        ("GET", "/api/admin/factory-reset/preview"),
    ]
    for method, path in guarded_paths:
        if method == "GET":
            resp = anon.get(f"{BASE_URL}{path}", timeout=30)
        else:
            resp = anon.post(f"{BASE_URL}{path}", json={}, timeout=30)
        assert resp.status_code == 401, f"anon {method} {path} => {resp.status_code}"


def test_ceo_endpoints_fail_closed_history_typed_and_no_backup_log_mutation():
    env = _backend_env()
    ceo_code = env.get("CEO_CODE")
    ceo_phone = env.get("CEO_PHONE")
    if not ceo_code or not ceo_phone:
        pytest.skip("CEO credentials not present in backend env")

    ceo = _login(ceo_code, ceo_phone)

    before_count = _backup_logs_count()

    history = ceo.get(f"{BASE_URL}/api/admin/backups/history", timeout=30)
    assert history.status_code == 200
    h = history.json()
    assert set(h.keys()) == {"logs", "legacy_only"}
    assert h["legacy_only"] is True
    assert isinstance(h["logs"], list)
    assert len(h["logs"]) <= 50
    for row in h["logs"]:
        assert set(row.keys()) == {"backup_name", "status", "started_at", "size_mb"}
        assert row["status"] == "LEGACY_UNVERIFIED"
        assert isinstance(row["backup_name"], str)
        assert isinstance(row["size_mb"], (int, float))

    history_text = json.dumps(h).lower()
    for forbidden in ["objectid(", "/app/", "traceback", "exception", "mongo_url"]:
        assert forbidden not in history_text

    run_resp = ceo.post(f"{BASE_URL}/api/admin/backups/run", json={}, timeout=30)
    assert run_resp.status_code == 503

    for path in [
        "/api/admin/backups/cleanup",
        "/api/admin/backups/restore",
        "/api/admin/backups/restore-yesterday",
        "/api/admin/backups/wipe",
        "/api/admin/factory-reset",
    ]:
        resp = ceo.post(f"{BASE_URL}{path}", json={}, timeout=30)
        assert resp.status_code == 409, f"CEO POST {path} => {resp.status_code}"

    preview = ceo.get(f"{BASE_URL}/api/admin/factory-reset/preview", timeout=30)
    assert preview.status_code == 409

    after_count = _backup_logs_count()
    assert after_count == before_count
