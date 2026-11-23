"""Unit tests for bank write fence middleware + bank cache version behavior."""

from __future__ import annotations

import json

import pytest

import bank_read_cache
from business_commands.context import request_context


class _FakeReportVersions:
    def __init__(self):
        self.state = {"revision": 0, "pending": 0}
        self.updates: list[tuple[int, int]] = []
        self.fail_on_decrement = False

    async def find_one(self, _query, _proj):
        return dict(self.state)

    async def update_one(self, _query, update, upsert=False):
        _ = upsert
        inc = update.get("$inc", {})
        revision_inc = int(inc.get("revision", 0))
        pending_inc = int(inc.get("pending", 0))
        if self.fail_on_decrement and pending_inc < 0:
            raise RuntimeError("simulated decrement failure")
        self.state["revision"] += revision_inc
        self.state["pending"] += pending_inc
        self.updates.append((revision_inc, pending_inc))


class _FakeDb:
    def __init__(self):
        self.report_versions = _FakeReportVersions()


@pytest.mark.asyncio
async def test_cached_bank_book_bypasses_cache_while_pending(monkeypatch):
    fake_db = _FakeDb()
    fake_db.report_versions.state = {"revision": 10, "pending": 1}
    monkeypatch.setattr(bank_read_cache, "db", fake_db)

    calls = {"n": 0}

    async def compute():
        calls["n"] += 1
        return {"v": calls["n"]}

    a = await bank_read_cache.cached_bank_book("co1", "b1", "2026-01-01", "2026-03-31", compute)
    b = await bank_read_cache.cached_bank_book("co1", "b1", "2026-01-01", "2026-03-31", compute)
    assert a["v"] == 1 and b["v"] == 2 and calls["n"] == 2


@pytest.mark.asyncio
async def test_cached_bank_book_uses_revisioned_keys_across_workers(monkeypatch):
    fake_db = _FakeDb()
    fake_db.report_versions.state = {"revision": 1, "pending": 0}
    monkeypatch.setattr(bank_read_cache, "db", fake_db)
    context = request_context.set({"company_id": "co2", "read_revision": 1})

    calls = {"n": 0}

    async def compute():
        calls["n"] += 1
        return {"v": calls["n"]}

    try:
        first = await bank_read_cache.cached_bank_book("co2", "b2", "2026-01-01", "2026-03-31", compute)
        second = await bank_read_cache.cached_bank_book("co2", "b2", "2026-01-01", "2026-03-31", compute)
        assert first == second
        assert calls["n"] == 1

        fake_db.report_versions.state["revision"] = 2
        third = await bank_read_cache.cached_bank_book("co2", "b2", "2026-01-01", "2026-03-31", compute)
        assert third["v"] == 2
        assert calls["n"] == 2
    finally:
        request_context.reset(context)

    uncached = await bank_read_cache.cached_bank_book("co2", "b2", "2026-01-01", "2026-03-31", compute)
    assert uncached["v"] == 3


def _receive_factory(messages):
    it = iter(messages)

    async def _receive():
        return next(it)

    return _receive


@pytest.mark.asyncio
async def test_expense_cash_multichunk_body_replayed_once_and_bypasses_fence(monkeypatch):
    fake_db = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake_db)

    observed = {"body": b"", "calls": 0}

    async def app(scope, receive, send):
        assert scope["path"] == "/api/expenses"
        while True:
            msg = await receive()
            observed["calls"] += 1
            observed["body"] += msg.get("body", b"")
            if not msg.get("more_body", False):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    middleware = bank_read_cache.BankWriteFenceMiddleware(app)
    payload = json.dumps({"is_cash": True, "bank_account_id": None, "amount": 1}).encode()
    cut = len(payload) // 2
    messages = [
        {"type": "http.request", "body": payload[:cut], "more_body": True},
        {"type": "http.request", "body": payload[cut:], "more_body": False},
    ]
    sent = []

    async def _send(msg):
        sent.append(msg)

    await middleware(
        {"type": "http", "method": "POST", "path": "/api/expenses"},
        _receive_factory(messages),
        _send,
    )

    assert observed["body"] == payload
    assert observed["calls"] == 2
    assert fake_db.report_versions.updates == []
    assert sent and sent[0]["type"] == "http.response.start"


@pytest.mark.asyncio
async def test_expense_malformed_json_keeps_fence_and_finishes(monkeypatch):
    fake_db = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake_db)

    async def app(_scope, receive, send):
        # App must still receive the original malformed body exactly once
        got = await receive()
        assert got["body"] == b"{bad-json"
        assert got.get("more_body") is False
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    middleware = bank_read_cache.BankWriteFenceMiddleware(app)
    messages = [{"type": "http.request", "body": b"{bad-json", "more_body": False}]
    await middleware(
        {"type": "http", "method": "POST", "path": "/api/expenses"},
        _receive_factory(messages),
        (lambda _m: _async_noop()),
    )
    assert fake_db.report_versions.updates == [(1, 1), (1, -1)]
    assert fake_db.report_versions.state["pending"] == 0


@pytest.mark.asyncio
async def test_oversized_multichunk_body_replay_and_conservative_fence(monkeypatch):
    fake_db = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake_db)

    observed = {"body": b""}

    async def app(_scope, receive, send):
        while True:
            msg = await receive()
            observed["body"] += msg.get("body", b"")
            if not msg.get("more_body", False):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    middleware = bank_read_cache.BankWriteFenceMiddleware(app)
    first = b"a" * 65537
    second = b"b" * 10
    messages = [
        {"type": "http.request", "body": first, "more_body": True},
        {"type": "http.request", "body": second, "more_body": False},
    ]

    await middleware(
        {"type": "http", "method": "POST", "path": "/api/expenses"},
        _receive_factory(messages),
        (lambda _m: _async_noop()),
    )

    assert observed["body"] == first + second
    assert fake_db.report_versions.updates == [(1, 1), (1, -1)]


@pytest.mark.asyncio
async def test_finish_failure_leaves_pending_and_does_not_crash_request(monkeypatch):
    fake_db = _FakeDb()
    fake_db.report_versions.fail_on_decrement = True
    monkeypatch.setattr(bank_read_cache, "db", fake_db)

    sent = []

    async def app(_scope, _receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    middleware = bank_read_cache.BankWriteFenceMiddleware(app)
    await middleware(
        {"type": "http", "method": "PUT", "path": "/api/payments/x"},
        _receive_factory([{"type": "http.request", "body": b"", "more_body": False}]),
        (lambda m: _capture_send(sent, m)),
    )
    assert sent and sent[0]["type"] == "http.response.start"
    assert fake_db.report_versions.state["pending"] == 1


@pytest.mark.asyncio
async def test_exception_or_cancellation_path_finishes_fence(monkeypatch):
    fake_db = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake_db)

    async def app(_scope, _receive, _send):
        raise RuntimeError("boom")

    middleware = bank_read_cache.BankWriteFenceMiddleware(app)
    with pytest.raises(RuntimeError):
        await middleware(
            {"type": "http", "method": "DELETE", "path": "/api/payments/x"},
            _receive_factory([{"type": "http.request", "body": b"", "more_body": False}]),
            (lambda _m: _async_noop()),
        )

    assert fake_db.report_versions.state["pending"] == 0
    assert fake_db.report_versions.updates == [(1, 1), (1, -1)]


@pytest.mark.asyncio
async def test_success_post_body_delivered_exactly_once(monkeypatch):
    fake_db = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake_db)

    observed = {"chunks": []}

    async def app(_scope, receive, send):
        while True:
            m = await receive()
            observed["chunks"].append(m.get("body", b""))
            if not m.get("more_body", False):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    middleware = bank_read_cache.BankWriteFenceMiddleware(app)
    payload = b'{"x":1}'
    await middleware(
        {"type": "http", "method": "POST", "path": "/api/payments"},
        _receive_factory([{"type": "http.request", "body": payload, "more_body": False}]),
        (lambda _m: _async_noop()),
    )

    assert b"".join(observed["chunks"]) == payload
    assert len(observed["chunks"]) == 1


async def _async_noop():
    return None


async def _capture_send(sink, msg):
    sink.append(msg)
