"""Pocket 12 break tests (iter298). In-process; TEST data only in ST7301 and WA2606.

Attacks the foundation of a real photo delete:
- erase paths that must raise, never silently say "deleted"/"blanked"
- move_one edge cases: 404 source, thumb mismatch, record changed meanwhile, forbidden content type
- run_move stops after 5 failures in a row
- job guards: one running at a time (409), stale sweep, cross-company leak
- route guards: non-owner 403, unknown kind 404, no token 401/403
"""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi import HTTPException

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from documents import drivers as drivers_mod, shelf  # noqa: E402
from documents.drivers import DRIVERS, MARKER, SupabaseDriver  # noqa: E402
from routers import storage_shelf  # noqa: E402
from tests.inprocess_loop import LOOP  # noqa: E402


def run(coro):
    return LOOP.run_until_complete(coro)


class Answer:
    def __init__(self, status, body=None, text=""):
        self.status_code, self.body, self.text = status, body, text
        self.content = b""

    def json(self):
        if not isinstance(self.body, (dict, list)):
            raise ValueError("not json")
        return self.body


def _mint(cid, user):
    return "Bearer " + create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})


@pytest.fixture(scope="module")
def ctx():
    async def setup():
        st = await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1})
        wa = await raw_db.companies.find_one({"code": "WA2606"}, {"_id": 0, "id": 1})
        owner_st = await raw_db.users.find_one({"company_id": st["id"], "phone": "9111107301"}, {"_id": 0})
        checker_st = await raw_db.users.find_one({"company_id": st["id"], "phone": "9111107303"}, {"_id": 0})
        site_sup_st = await raw_db.users.find_one({"company_id": st["id"], "phone": "9111107302"}, {"_id": 0})
        owner_wa = await raw_db.users.find_one({"company_id": wa["id"], "phone": "9111102606"}, {"_id": 0})
        return {
            "st_cid": st["id"], "wa_cid": wa["id"],
            "owner_st": {"Authorization": _mint(st["id"], owner_st)},
            "checker_st": {"Authorization": _mint(st["id"], checker_st)},
            "site_sup_st": {"Authorization": _mint(st["id"], site_sup_st)},
            "owner_wa": {"Authorization": _mint(wa["id"], owner_wa)},
        }
    info = run(setup())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=300)

    def call(method, path, headers=None, **kw):
        return run(client.request(method, path, headers=headers, **kw))
    info["call"] = call
    yield info
    run(client.aclose())


# ---------- erase() must raise, never silently succeed ----------

def test_supabase_erase_raises_when_delete_500(monkeypatch):
    path = f"sitepe/_selftest/break-{uuid.uuid4()}.png"
    run(DRIVERS["supabase"].put(path, shelf.sample_file(), "image/png"))
    real = SupabaseDriver._call

    async def broken(self, method, target, **kw):
        return Answer(500, {}) if method == "DELETE" else await real(self, method, target, **kw)
    monkeypatch.setattr(SupabaseDriver, "_call", broken)
    with pytest.raises(HTTPException) as exc:
        run(DRIVERS["supabase"].erase(path))
    assert exc.value.status_code == 503 and "did not delete" in exc.value.detail
    monkeypatch.setattr(SupabaseDriver, "_call", real)
    assert run(DRIVERS["supabase"].erase(path)) == "deleted"


def test_supabase_erase_raises_when_delete_raises(monkeypatch):
    path = f"sitepe/_selftest/break-{uuid.uuid4()}.png"
    run(DRIVERS["supabase"].put(path, shelf.sample_file(), "image/png"))
    real = SupabaseDriver._call

    async def broken(self, method, target, **kw):
        if method == "DELETE":
            raise HTTPException(503, "Supabase storage is temporarily unavailable")
        return await real(self, method, target, **kw)
    monkeypatch.setattr(SupabaseDriver, "_call", broken)
    with pytest.raises(HTTPException) as exc:
        run(DRIVERS["supabase"].erase(path))
    assert exc.value.status_code == 503
    monkeypatch.setattr(SupabaseDriver, "_call", real)
    run(DRIVERS["supabase"].erase(path))


def test_supabase_erase_raises_when_file_still_readable(monkeypatch):
    """DELETE answers 200 but the read-back says the file is still there."""
    path = f"sitepe/_selftest/break-{uuid.uuid4()}.png"
    run(DRIVERS["supabase"].put(path, shelf.sample_file(), "image/png"))
    real = SupabaseDriver._call

    async def pretend(self, method, target, **kw):
        if method == "DELETE":
            return Answer(200, [])
        # Keep returning 200 for the read-back (file "still there")
        return await real(self, method, target, **kw)
    monkeypatch.setattr(SupabaseDriver, "_call", pretend)
    with pytest.raises(HTTPException) as exc:
        run(DRIVERS["supabase"].erase(path))
    assert exc.value.status_code == 503 and "did not delete" in exc.value.detail
    monkeypatch.setattr(SupabaseDriver, "_call", real)
    run(DRIVERS["supabase"].erase(path))


def test_builtin_erase_raises_when_readback_not_marker(monkeypatch):
    import object_storage
    path = "sitepe/_selftest/break-builtin.png"
    data = shelf.sample_file()
    run(DRIVERS["emergent"].put(path, data, "image/png"))
    real_get = object_storage.get_object

    async def different(p):
        return data   # readback returns the original bytes, not the marker
    monkeypatch.setattr(object_storage, "get_object", different)
    with pytest.raises(HTTPException) as exc:
        run(DRIVERS["emergent"].erase(path))
    assert exc.value.status_code == 503
    monkeypatch.setattr(object_storage, "get_object", real_get)
    # tidy up: real blanking
    assert run(DRIVERS["emergent"].erase(path)) == "blanked"


# ---------- move_one edges ----------

def test_move_one_source_404_keeps_the_file(monkeypatch):
    """If the source read raises 404, the row must not change."""
    emergent = DRIVERS["emergent"]
    real_get = emergent.get

    async def four04(path):
        raise HTTPException(404, "File not found in storage")
    monkeypatch.setattr(emergent, "get", four04)
    fake_row = {"_id": "x", "company_id": "none", "storage_path": "sitepe/missing.png",
                "content_type": "image/png", "size": 10, "sha256": "a" * 64, "driver": "emergent"}
    with pytest.raises(HTTPException) as exc:
        run(shelf.move_one(fake_row))
    assert exc.value.status_code == 404
    monkeypatch.setattr(emergent, "get", real_get)


def test_move_one_record_changed_meanwhile_keeps_row(monkeypatch):
    """Pass a copy of the row whose storage_path no longer matches the DB row -> update_one modifies 0."""
    import hashlib
    path = f"sitepe/_selftest/break-{uuid.uuid4()}.png"
    data = shelf.sample_file()
    run(DRIVERS["emergent"].put(path, data, "image/png"))
    sha = hashlib.sha256(data).hexdigest()
    row = {"_id": f"nonexistent-{uuid.uuid4()}", "company_id": "none", "storage_path": path,
           "content_type": "image/png", "size": len(data), "sha256": sha, "driver": "emergent"}
    # _id does not exist in uploaded_files, so update_one modifies 0 rows -> "record changed meanwhile"
    problem, _ = run(shelf.move_one(row))
    assert problem == "The file's record changed meanwhile"
    # tidy: remove the Supabase copy that put() made
    try:
        run(DRIVERS["supabase"].erase(path))
    except Exception:
        pass


def test_move_one_rejects_text_plain():
    row = {"_id": "x", "company_id": "none", "storage_path": "x.txt", "content_type": "text/plain", "size": 1}
    assert run(shelf.move_one(row)) == ("Supabase does not take this kind of file", 0)


def test_move_one_rejects_fingerprint_mismatch(monkeypatch):
    emergent = DRIVERS["emergent"]
    real_get = emergent.get

    async def bad(path):
        return b"different bytes"
    monkeypatch.setattr(emergent, "get", bad)
    row = {"_id": "x", "company_id": "none", "storage_path": "p.png",
           "content_type": "image/png", "size": 999, "sha256": "a" * 64, "driver": "emergent"}
    assert run(shelf.move_one(row)) == ("The stored file does not match its own fingerprint", 0)
    monkeypatch.setattr(emergent, "get", real_get)


# ---------- run_move stop-after-5 ----------

def _ret(value):
    async def f(*a, **kw):
        return value
    return f()


def test_run_move_stops_after_five_failures_in_a_row(monkeypatch, ctx):
    """When move_one raises 5 times in a row the rest are 'Not tried'."""
    cid = ctx["st_cid"]

    rows = [{"id": f"r{i}", "_id": f"r{i}", "company_id": cid, "driver": "emergent",
             "storage_path": f"p{i}", "size": 10, "content_type": "image/png",
             "uploaded_at": "2026-01-01", "original_name": f"f{i}.png"} for i in range(8)]

    class Cursor:
        def sort(self, *a, **kw):
            return self

        async def to_list(self, n):
            return rows

    class FakeColl:
        def find(self, *a, **kw):
            return Cursor()

    class FakeDb:
        uploaded_files = FakeColl()
    monkeypatch.setattr(shelf, "raw_db", FakeDb)

    async def fake_register(c):
        return {"files": 0, "bytes": 0, "builtin_files": 0, "builtin_bytes": 0, "builtin_in_use": 0, "builtin_removed": 0}
    monkeypatch.setattr(shelf, "register", fake_register)

    async def always_fail(row):
        raise HTTPException(503, "Supabase down")
    monkeypatch.setattr(shelf, "move_one", always_fail)

    async def no_beat(job, **fields):
        job.update(fields)
    monkeypatch.setattr(shelf, "beat", no_beat)

    job = {"id": "break-move", "company_id": cid, "kind": "move"}
    result = run(shelf.run_move(job))
    reasons = [k["reason"] for k in result["kept"]]
    assert reasons[:5] == ["Supabase down"] * 5
    assert all(r == "Not tried: the storage stopped answering" for r in reasons[5:])
    assert len(reasons) == 8
    assert result["moved"] == {"files": 0, "bytes": 0}
    assert result["left"]["files"] == 8
    assert result["equal"] is True   # moved+left == before, by count and bytes


# ---------- Job claim / sweep ----------

def test_duplicate_start_is_409(ctx, monkeypatch):
    """Two starts of the same kind for the same company at once -> second 409."""
    cid = ctx["st_cid"]
    # Keep run_move pending so the first job stays "running"
    held = asyncio.Event()

    async def hold(job):
        await held.wait()
        return {"moved": {"files": 0, "bytes": 0}, "left": {"files": 0, "bytes": 0}, "kept": [],
                "register_after": {}, "equal": True}
    monkeypatch.setattr(shelf, "run_move", hold)

    async def doit():
        owner = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
        j1 = await shelf.start(cid, "move", owner)
        with pytest.raises(HTTPException) as exc:
            await shelf.start(cid, "move", owner)
        assert exc.value.status_code == 409
        held.set()
        # wait for the background task to finish and mark the first job done
        for _ in range(60):
            await asyncio.sleep(0.2)
            fresh = await raw_db.storage_jobs.find_one({"id": j1["id"]}, {"_id": 0})
            if fresh and fresh["status"] != "running":
                return
        raise AssertionError("first job did not finish")
    run(doit())


def test_sweep_closes_stale_running_job(ctx):
    """A running job whose beat_at is older than 10 minutes is closed by sweep."""
    cid = ctx["st_cid"]
    stale = (datetime.now(timezone.utc) - timedelta(minutes=20)).isoformat()
    fake = {"id": f"break-stale-{uuid.uuid4()}", "company_id": cid, "kind": "move",
            "status": "running", "beat_at": stale, "started_at": stale,
            "by": "pytest", "by_name": "pytest"}
    run(raw_db.storage_jobs.insert_one(dict(fake)))
    latest = run(shelf.latest(cid, "move"))
    # After sweep, the stale one is "stopped"; latest may be a newer one, so query by id
    fresh = run(raw_db.storage_jobs.find_one({"id": fake["id"]}, {"_id": 0}))
    assert fresh["status"] == "stopped" and "server restarted" in fresh["error"]
    # A new start must work now
    async def doit():
        owner = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
        try:
            j = await shelf.start(cid, "delete_test", owner)
            for _ in range(60):
                await asyncio.sleep(0.2)
                fresh = await raw_db.storage_jobs.find_one({"id": j["id"]}, {"_id": 0})
                if fresh and fresh["status"] != "running":
                    break
        except HTTPException as exc:
            # If an unrelated running delete_test exists it is 409 - acceptable for this check
            assert exc.status_code == 409
    run(doit())


def test_no_cross_company_leak(ctx):
    """WA2606 owner must not see ST7301 jobs in GET /api/storage/foundation."""
    resp = ctx["call"]("GET", "/api/storage/foundation", headers=ctx["owner_wa"])
    assert resp.status_code == 200
    body = resp.json()
    move = body.get("move")
    delete_test = body.get("delete_test")
    # If present, these must belong to WA2606 - we assert they are either None or carry WA2606 id
    if move:
        assert move["company_id"] == ctx["wa_cid"]
    if delete_test:
        assert delete_test["company_id"] == ctx["wa_cid"]


# ---------- Route guards ----------

def test_checker_is_403_on_all_shelves(ctx):
    r = ctx["call"]("GET", "/api/storage/foundation", headers=ctx["checker_st"])
    assert r.status_code == 403
    for kind in shelf.KINDS:
        r = ctx["call"]("POST", f"/api/storage/jobs/{kind}", headers=ctx["checker_st"])
        assert r.status_code == 403


def test_site_supervisor_is_403(ctx):
    r = ctx["call"]("GET", "/api/storage/foundation", headers=ctx["site_sup_st"])
    assert r.status_code == 403
    for kind in shelf.KINDS:
        r = ctx["call"]("POST", f"/api/storage/jobs/{kind}", headers=ctx["site_sup_st"])
        assert r.status_code == 403


def test_unknown_kind_is_404(ctx):
    r = ctx["call"]("POST", "/api/storage/jobs/anything", headers=ctx["owner_st"])
    assert r.status_code == 404


def test_no_token_is_rejected(ctx):
    r = ctx["call"]("GET", "/api/storage/foundation")
    assert r.status_code in (401, 403)
    r = ctx["call"]("POST", "/api/storage/jobs/move")
    assert r.status_code in (401, 403)
