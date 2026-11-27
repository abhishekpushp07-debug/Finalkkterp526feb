"""Unit tests for bank write fence middleware + bank cache version behavior (A39: expiring, per-company fences)."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

import bank_read_cache
from auth import create_access_token
from business_commands.context import request_context


@pytest.fixture(autouse=True)
def revision_checked_get():
    # The shared cache only serves inside a revision-checked GET of one company (cache._versioned).
    token = request_context.set({"company_id": "co", "read_revision": 1, "method": "GET", "path": "/api/bank-book"})
    yield
    request_context.reset(token)


class _Cursor:
    def __init__(self, rows):
        self.rows = rows

    async def to_list(self, _n):
        return self.rows


class _Versions:
    def __init__(self):
        self.state: dict[str, int] = {}
        self.updates: list[str] = []

    def find(self, query, _proj=None):
        return _Cursor([{"_id": k, "revision": self.state[k]} for k in query["_id"]["$in"] if k in self.state])

    async def update_one(self, query, update, upsert=False):
        self.state[query["_id"]] = self.state.get(query["_id"], 0) + int(update["$inc"]["revision"])
        self.updates.append(query["_id"])


class _Fences:
    def __init__(self):
        self.rows: dict[str, dict] = {}
        self.fail_delete = False

    async def insert_one(self, doc):
        self.rows[doc["_id"]] = doc

    async def delete_one(self, query):
        if self.fail_delete:
            raise RuntimeError("simulated release failure")
        self.rows.pop(query["_id"], None)

    async def find_one(self, query, _proj=None):
        return next((r for r in self.rows.values() if r["scope"] in query["scope"]["$in"] and r["until"] > query["until"]["$gt"]), None)


class _FakeDb:
    def __init__(self):
        self.report_versions = _Versions()
        self.bank_write_fences = _Fences()


def fence(db, scope, seconds=300):
    db.bank_write_fences.rows[scope + str(seconds)] = {"_id": scope, "scope": scope, "until": datetime.now(timezone.utc) + timedelta(seconds=seconds)}


def counter():
    calls = {"n": 0}

    async def compute():
        calls["n"] += 1
        return {"v": calls["n"]}
    return calls, compute


def bearer(company_id, **extra):
    return [(b"authorization", f"Bearer {create_access_token({'user_id': 'u1', 'company_id': company_id, **extra})}".encode())]


@pytest.mark.asyncio
async def test_cached_bank_book_bypasses_cache_while_fenced(monkeypatch):
    fake = _FakeDb()
    fence(fake, "bank-book:co1")
    monkeypatch.setattr(bank_read_cache, "db", fake)
    calls, compute = counter()
    a = await bank_read_cache.cached_bank_book("co1", "b1", "2026-01-01", "2026-03-31", compute)
    b = await bank_read_cache.cached_bank_book("co1", "b1", "2026-01-01", "2026-03-31", compute)
    assert a["v"] == 1 and b["v"] == 2 and calls["n"] == 2


@pytest.mark.asyncio
async def test_other_company_fence_does_not_disable_cache_but_global_does(monkeypatch):
    fake = _FakeDb()
    fence(fake, "bank-book:other")
    monkeypatch.setattr(bank_read_cache, "db", fake)
    calls, compute = counter()
    await bank_read_cache.cached_bank_book("co9", "b1", "2026-01-01", "2026-03-31", compute)
    await bank_read_cache.cached_bank_book("co9", "b1", "2026-01-01", "2026-03-31", compute)
    assert calls["n"] == 1
    fence(fake, "bank-book")
    await bank_read_cache.cached_bank_book("co9", "b1", "2026-01-01", "2026-03-31", compute)
    assert calls["n"] == 2


@pytest.mark.asyncio
async def test_lapsed_fence_of_a_dead_writer_is_ignored(monkeypatch):
    fake = _FakeDb()
    fence(fake, "bank-book:co8", seconds=-1)
    monkeypatch.setattr(bank_read_cache, "db", fake)
    calls, compute = counter()
    await bank_read_cache.cached_bank_book("co8", "b1", "2026-01-01", "2026-03-31", compute)
    await bank_read_cache.cached_bank_book("co8", "b1", "2026-01-01", "2026-03-31", compute)
    assert calls["n"] == 1


@pytest.mark.asyncio
async def test_cached_bank_book_uses_revisioned_keys_across_workers(monkeypatch):
    fake = _FakeDb()
    fake.report_versions.state = {"bank-book": 1, "bank-book:co2": 1}
    monkeypatch.setattr(bank_read_cache, "db", fake)
    calls, compute = counter()
    first = await bank_read_cache.cached_bank_book("co2", "b2", "2026-01-01", "2026-03-31", compute)
    second = await bank_read_cache.cached_bank_book("co2", "b2", "2026-01-01", "2026-03-31", compute)
    assert first == second and calls["n"] == 1
    fake.report_versions.state["bank-book:co2"] = 2
    assert (await bank_read_cache.cached_bank_book("co2", "b2", "2026-01-01", "2026-03-31", compute))["v"] == 2
    fake.report_versions.state["bank-book"] = 2  # platform write (reset / restore) moves every company
    assert (await bank_read_cache.cached_bank_book("co2", "b2", "2026-01-01", "2026-03-31", compute))["v"] == 3


def _receive_factory(messages):
    it = iter(messages)

    async def _receive():
        return next(it)

    return _receive


async def _ok_app(_scope, receive, send):
    while True:
        msg = await receive()
        if not msg.get("more_body", False):
            break
    await send({"type": "http.response.start", "status": 200, "headers": []})
    await send({"type": "http.response.body", "body": b"ok"})


@pytest.mark.asyncio
async def test_company_writer_fences_only_its_company(monkeypatch):
    fake = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake)
    seen = {}

    async def app(scope, receive, send):
        seen["fenced"] = list(fake.bank_write_fences.rows.values())
        await _ok_app(scope, receive, send)

    await bank_read_cache.BankWriteFenceMiddleware(app)(
        {"type": "http", "method": "POST", "path": "/api/payments", "headers": bearer("co1")},
        _receive_factory([{"type": "http.request", "body": b"{}", "more_body": False}]), lambda _m: _async_noop())
    assert [r["scope"] for r in seen["fenced"]] == ["bank-book:co1"]
    assert fake.report_versions.updates == ["bank-book:co1", "bank-book:co1"] and fake.bank_write_fences.rows == {}


@pytest.mark.asyncio
async def test_sign_in_never_fences(monkeypatch):
    fake = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake)
    await bank_read_cache.BankWriteFenceMiddleware(_ok_app)(
        {"type": "http", "method": "POST", "path": "/api/auth/login", "headers": []},
        _receive_factory([{"type": "http.request", "body": b"{}", "more_body": False}]), lambda _m: _async_noop())
    assert fake.report_versions.updates == [] and fake.bank_write_fences.rows == {}


@pytest.mark.asyncio
async def test_ceo_and_cron_writers_use_global_fence(monkeypatch):
    cron = [(b"authorization", b"Bearer cron-secret-not-a-jwt")]
    for path, headers in (("/api/x", bearer("sitepe-platform", is_ceo=True)), ("/api/cron/lender-statements", cron),
                          ("/api/cron/daily-backup", [])):
        fake = _FakeDb()
        monkeypatch.setattr(bank_read_cache, "db", fake)
        await bank_read_cache.BankWriteFenceMiddleware(_ok_app)(
            {"type": "http", "method": "POST", "path": path, "headers": headers},
            _receive_factory([{"type": "http.request", "body": b"", "more_body": False}]), lambda _m: _async_noop())
        assert fake.report_versions.updates == ["bank-book", "bank-book"], path


@pytest.mark.asyncio
async def test_write_without_valid_sign_in_fences_nothing(monkeypatch):
    """Refused (401) before it runs, so it must not switch off any company's bank cache."""
    expired = [(b"authorization", f"Bearer {create_access_token({'user_id': 'u1', 'company_id': 'co1'}, timedelta(seconds=-5))}".encode())]
    for headers in ([], [(b"authorization", b"Bearer not-a-jwt")], [(b"authorization", b"Basic abc")], expired):
        fake = _FakeDb()
        monkeypatch.setattr(bank_read_cache, "db", fake)
        await bank_read_cache.BankWriteFenceMiddleware(_ok_app)(
            {"type": "http", "method": "PUT", "path": "/api/payments/x", "headers": headers},
            _receive_factory([{"type": "http.request", "body": b"", "more_body": False}]), lambda _m: _async_noop())
        assert fake.report_versions.updates == [] and fake.bank_write_fences.rows == {}


@pytest.mark.asyncio
async def test_presence_ping_error_report_and_file_chunks_never_fence(monkeypatch):
    for method, path in (("POST", "/api/employee-tracking/heartbeat"), ("POST", "/api/client-errors"),
                         ("PUT", "/api/documents/uploads/u1/chunks/0"), ("POST", "/api/documents/uploads/u1/complete")):
        fake = _FakeDb()
        monkeypatch.setattr(bank_read_cache, "db", fake)
        await bank_read_cache.BankWriteFenceMiddleware(_ok_app)(
            {"type": "http", "method": method, "path": path, "headers": bearer("co1")},
            _receive_factory([{"type": "http.request", "body": b"{}", "more_body": False}]), lambda _m: _async_noop())
        assert fake.report_versions.updates == [] and fake.bank_write_fences.rows == {}, path


@pytest.mark.asyncio
async def test_expense_cash_multichunk_body_replayed_once_and_bypasses_fence(monkeypatch):
    fake = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake)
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

    payload = json.dumps({"is_cash": True, "bank_account_id": None, "amount": 1}).encode()
    cut = len(payload) // 2
    sent = []

    async def _send(msg):
        sent.append(msg)

    await bank_read_cache.BankWriteFenceMiddleware(app)(
        {"type": "http", "method": "POST", "path": "/api/expenses", "headers": bearer("co")},
        _receive_factory([{"type": "http.request", "body": payload[:cut], "more_body": True},
                          {"type": "http.request", "body": payload[cut:], "more_body": False}]), _send)
    assert observed["body"] == payload and observed["calls"] == 2
    assert fake.report_versions.updates == [] and fake.bank_write_fences.rows == {}
    assert sent and sent[0]["type"] == "http.response.start"


@pytest.mark.asyncio
async def test_expense_malformed_json_keeps_fence_and_finishes(monkeypatch):
    fake = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake)

    async def app(_scope, receive, send):
        got = await receive()
        assert got["body"] == b"{bad-json" and got.get("more_body") is False
        assert len(fake.bank_write_fences.rows) == 1
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    await bank_read_cache.BankWriteFenceMiddleware(app)(
        {"type": "http", "method": "POST", "path": "/api/expenses", "headers": bearer("co")},
        _receive_factory([{"type": "http.request", "body": b"{bad-json", "more_body": False}]), lambda _m: _async_noop())
    assert fake.report_versions.updates == ["bank-book:co", "bank-book:co"] and fake.bank_write_fences.rows == {}


@pytest.mark.asyncio
async def test_oversized_multichunk_body_replay_and_conservative_fence(monkeypatch):
    fake = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake)
    observed = {"body": b""}

    async def app(_scope, receive, send):
        while True:
            msg = await receive()
            observed["body"] += msg.get("body", b"")
            if not msg.get("more_body", False):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    first, second = b"a" * 65537, b"b" * 10
    await bank_read_cache.BankWriteFenceMiddleware(app)(
        {"type": "http", "method": "POST", "path": "/api/expenses", "headers": bearer("co")},
        _receive_factory([{"type": "http.request", "body": first, "more_body": True},
                          {"type": "http.request", "body": second, "more_body": False}]), lambda _m: _async_noop())
    assert observed["body"] == first + second
    assert fake.report_versions.updates == ["bank-book:co", "bank-book:co"]


@pytest.mark.asyncio
async def test_finish_failure_leaves_an_expiring_fence_and_does_not_crash_request(monkeypatch):
    fake = _FakeDb()
    fake.bank_write_fences.fail_delete = True
    monkeypatch.setattr(bank_read_cache, "db", fake)
    sent = []

    async def app(_scope, _receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    await bank_read_cache.BankWriteFenceMiddleware(app)(
        {"type": "http", "method": "PUT", "path": "/api/payments/x", "headers": bearer("co3")},
        _receive_factory([{"type": "http.request", "body": b"", "more_body": False}]), lambda m: _capture_send(sent, m))
    assert sent and sent[0]["type"] == "http.response.start"
    (row,) = fake.bank_write_fences.rows.values()
    assert row["scope"] == "bank-book:co3" and row["until"] <= datetime.now(timezone.utc) + timedelta(seconds=bank_read_cache.FENCE_TTL)


@pytest.mark.asyncio
async def test_exception_or_cancellation_path_finishes_fence(monkeypatch):
    fake = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake)

    async def app(_scope, _receive, _send):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        await bank_read_cache.BankWriteFenceMiddleware(app)(
            {"type": "http", "method": "DELETE", "path": "/api/payments/x", "headers": bearer("co")},
            _receive_factory([{"type": "http.request", "body": b"", "more_body": False}]), lambda _m: _async_noop())
    assert fake.bank_write_fences.rows == {} and fake.report_versions.updates == ["bank-book:co", "bank-book:co"]


@pytest.mark.asyncio
async def test_success_post_body_delivered_exactly_once(monkeypatch):
    fake = _FakeDb()
    monkeypatch.setattr(bank_read_cache, "db", fake)
    observed = {"chunks": []}

    async def app(_scope, receive, send):
        while True:
            m = await receive()
            observed["chunks"].append(m.get("body", b""))
            if not m.get("more_body", False):
                break
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    payload = b'{"x":1}'
    await bank_read_cache.BankWriteFenceMiddleware(app)(
        {"type": "http", "method": "POST", "path": "/api/payments", "headers": bearer("co")},
        _receive_factory([{"type": "http.request", "body": payload, "more_body": False}]), lambda _m: _async_noop())
    assert b"".join(observed["chunks"]) == payload and len(observed["chunks"]) == 1


async def _async_noop():
    return None


async def _capture_send(sink, msg):
    sink.append(msg)
