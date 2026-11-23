"""Backup upload size checks using only local ASGI messages and mocked storage."""

from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException, Request


OWNER = {"company_id": "local-test", "id": "owner", "is_owner": True}


@pytest.fixture
def backup_import(monkeypatch):
    monkeypatch.setenv("MONGO_URL", "mongodb://127.0.0.1:27017")
    monkeypatch.setenv("DB_NAME", "sitepe_audit_unit")
    monkeypatch.setenv("JWT_SECRET_KEY", "local-backup-upload-test")
    from routers import backup

    monkeypatch.setattr(backup.svc, "MAX_UPLOAD_BYTES", 8)
    save = AsyncMock(return_value={"status": "ready", "kind": "uploaded", "id": "one", "total_records": 0})
    monkeypatch.setattr(backup.svc, "import_file", save)
    monkeypatch.setattr(backup.svc, "apply_retention", AsyncMock())
    monkeypatch.setattr(backup, "create_audit_log", AsyncMock())
    return backup.import_backup_file, save


def request_with_chunks(chunks, content_length=None, *, more=False):
    pending = iter(chunks)
    headers = [] if content_length is None else [(b"content-length", content_length)]

    async def receive():
        body = next(pending) if more else next(pending, None)
        return {"type": "http.request", "body": body or b"", "more_body": body is not None}

    return Request({"type": "http", "headers": headers}, receive)


@pytest.mark.asyncio
@pytest.mark.parametrize("content_length", [None, b"8"])
async def test_import_accepts_raw_body_at_the_limit(backup_import, content_length):
    handler, save = backup_import
    request = request_with_chunks([b"abcd", b"efgh"], content_length)

    result = await handler(request, OWNER)

    assert result["backup"]["id"] == "one"
    save.assert_awaited_once_with("local-test", b"abcdefgh", OWNER)


@pytest.mark.asyncio
@pytest.mark.parametrize("content_length", [None, b"8"])
async def test_import_rejects_body_larger_than_limit_while_reading(backup_import, content_length):
    handler, save = backup_import
    request = request_with_chunks([b"abcd", b"efghi"], content_length, more=True)

    with pytest.raises(HTTPException) as exc:
        await handler(request, OWNER)

    assert exc.value.status_code == 413
    save.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(("content_length", "status"), [(b"9", 413), (b"invalid", 400), (b"-1", 400)])
async def test_import_rejects_invalid_length_before_reading(backup_import, content_length, status):
    handler, save = backup_import
    request = request_with_chunks([], content_length, more=True)

    with pytest.raises(HTTPException) as exc:
        await handler(request, OWNER)

    assert exc.value.status_code == status
    save.assert_not_awaited()
