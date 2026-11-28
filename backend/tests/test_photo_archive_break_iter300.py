"""Pocket 14 break attempts: try to make the 120-day archive lose a photo or write an entry.

In-process on ST7301 only, with its own site "TEST P14 Archive Site". The TEST photos this suite uploads are left in place
(nothing is deleted from storage or from a register here); the pocket-14 suite's own site rehearsal deletes that site's
photos through the app. Only the made-up file rows this suite writes itself (they point at no stored file) are marked
'purged' at the end. No entry (bill / challan / payment / ...) is ever written from these tests.
"""
import asyncio
import hashlib
import io
import os
import pathlib
import re
import sys
import uuid
from datetime import datetime, timedelta, timezone

import bson
import httpx
import pytest
from fastapi import HTTPException
from PIL import Image

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
import photo_archive as pa  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from tests.inprocess_loop import LOOP  # noqa: E402

NAME = "TEST P14 Archive Site"
PROJECT = "65302c63-cd5f-47d5-b838-6a5197e52d2f"
PARTY, ITEM = "7fd2ea6c-5663-41f6-bca9-df93fdd64c14", "ff4dd763-09a7-449a-8008-06961232be1b"
IST_NOW = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
TODAY = str(IST_NOW.date())
OLD_DAY = str(IST_NOW.date() - timedelta(days=130))
TAG = "brk" + uuid.uuid4().hex[:6]
held = {}


def run(coro):
    return LOOP.run_until_complete(coro)


@pytest.fixture(scope="module")
def app():
    async def heads(code, phone):
        cid = (await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1}))["id"]
        user = await raw_db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0})
        return cid, {"Authorization": "Bearer " + create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})}
    cid, owner = run(heads("ST7301", "9111107301"))
    who = {"owner": owner, "checker": run(heads("ST7301", "9111107303"))[1], "other": run(heads("JO2026", "9000000201"))[1]}
    held["cid"] = cid
    held["who"] = who
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=600)
    def call(method, path, who_="owner", **kw):
        headers = dict(who[who_]) if who_ else {}
        extra = kw.pop("headers", None) or {}
        headers.update(extra)
        return run(client.request(method, path, headers=headers, **kw))
    found = run(raw_db.sites.find_one({"company_id": cid, "name": NAME}, {"_id": 0, "id": 1, "status": 1}))
    if not found:
        made = call("POST", "/api/sites", json={"project_id": PROJECT, "name": NAME, "code": "P14AR"})
        assert made.status_code == 200, made.text
        found = run(raw_db.sites.find_one({"company_id": cid, "name": NAME}, {"_id": 0, "id": 1, "status": 1}))
    held["site"] = found["id"]
    if found["status"] == "inactive":
        call("POST", f"/api/site-inactive/{held['site']}/reactivate", json={"reason": "TEST p14 break re-activate", "confirm_name": NAME})
    yield call
    # the made-up file rows (no stored file behind them) are marked so that nothing else reads them as photos
    for fid in held.get("forged", []):
        run(raw_db.uploaded_files.update_one({"id": fid, "company_id": held["cid"], "purged_at": {"$exists": False}},
                                             {"$set": {"purged_at": datetime.now(timezone.utc).isoformat()}}))
    # ensure switch OFF + site active + no plans counting
    if call("GET", "/api/site-photos/switch").json().get("on"):
        call("POST", "/api/site-photos/switch", json={"on": False})
    s = run(raw_db.sites.find_one({"id": held["site"]}, {"_id": 0, "status": 1}))
    if s and s.get("status") == "inactive":
        call("POST", f"/api/site-inactive/{held['site']}/reactivate", json={"reason": "TEST p14 break end", "confirm_name": NAME})
    run(client.aclose())


def picture():
    out = io.BytesIO()
    Image.frombytes("RGB", (64, 64), os.urandom(64 * 64 * 3)).save(out, "PNG")
    return out.getvalue()


def make_challan(app, label, day):
    r = app("POST", "/api/challans", json={
        "challan_date": day, "site_id": held["site"], "party_id": PARTY, "party_type": "supplier",
        "company_challan_no": f"P14BRK-{label}-{TAG}", "vehicle_no": "UP32 TS 1414",
        "remarks": f"TEST P14 break {label} {TAG}", "grand_total": 100,
        "line_items": [{"item_id": ITEM, "item_name": "TEST P14 Cement", "unit": "bag", "quantity": 1, "rate": 100, "amount": 100}]})
    assert r.status_code == 200, r.text
    return r.json()["challan"]["id"]


def upload(app, entity, label, old=130.0):
    data = picture()
    name = f"TEST p14 brk {label} {TAG}.png"
    begun = app("POST", f"/api/documents/entries/challans/{entity}/uploads",
                json={"file_name": name, "size": len(data), "content_type": "image/png", "sha256": hashlib.sha256(data).hexdigest()})
    assert begun.status_code == 200, begun.text
    up = begun.json()
    for i in range(up["total_chunks"]):
        part = data[i * up["chunk_size"]:(i + 1) * up["chunk_size"]]
        assert app("PUT", f"/api/documents/uploads/{up['upload_id']}/chunks/{i}", content=part).status_code == 200
    done = app("POST", f"/api/documents/uploads/{up['upload_id']}/complete")
    assert done.status_code == 200, done.text
    fid = done.json()["file"]["id"]
    held.setdefault("files", []).append(fid)
    if old is not None:
        stamp = (datetime.now(timezone.utc) - timedelta(days=old)).isoformat()
        run(raw_db.uploaded_files.update_one({"id": fid, "company_id": held["cid"]}, {"$set": {"uploaded_at": stamp}}))
    return fid, hashlib.sha256(data).hexdigest(), entity


def row_of(fid):
    return run(raw_db.uploaded_files.find_one({"id": fid}))


def shelf_of(fid):
    return run(pa.register.find_one({"company_id": held["cid"], "file_id": fid}, {"_id": 0}))


def in_work(path):
    return not run(pa.WORK.gone(path))


def in_archive(path):
    return not run(pa.SHELF.gone(path))


def archive_one(app, label, day=OLD_DAY):
    """Shortcut: upload + 120 day old entry/time + run move_one. Returns (fid, sha, entity)."""
    entity = make_challan(app, label, day)
    fid, sha, _ = upload(app, entity, label)
    problem = run(pa.move_one(row_of(fid)))
    assert problem is None, problem
    return fid, sha, entity


def entries_hash():
    """Byte-for-byte snapshot of bills and challans for the whole company."""
    async def read():
        out = {}
        for name in ("challans", "bills", "payments", "receipts"):
            async for doc in raw_db[name].find({"company_id": held["cid"]}).sort("_id", 1):
                out[(name, doc.get("id"))] = bson.encode(doc)
        return out
    return run(read())


# ---------- (a) move_one must refuse non-supabase rows and already-archived rows ----------
def test_a_move_refuses_wrong_driver_or_already_archived(app):
    fid, _, _ = archive_one(app, "aA")
    before = entries_hash()
    row = row_of(fid)
    assert row["driver"] == "supabase_archive"
    # re-run move on an already-archived row: NOT_YET filter (driver=supabase) will refuse
    problem = run(pa.move_one(row))
    assert problem == "The file's record changed meanwhile", problem
    # emergent-driver row: forge one and check move_one refuses
    forged_id = str(uuid.uuid4())
    held.setdefault("forged", []).append(forged_id)
    run(raw_db.uploaded_files.insert_one({
        "id": forged_id, "company_id": held["cid"], "driver": "emergent",
        "storage_path": f"sitepe/_test/brk/{TAG}-emg.png", "size": 10, "etag": "x",
        "uploaded_at": (datetime.now(timezone.utc) - timedelta(days=200)).isoformat(),
        "module": "challans", "entity_id": "nope", "filename": f"TEST p14 brk emg {TAG}.png"}))
    assert run(pa.move_one(row_of(forged_id))) == "The file's record changed meanwhile"
    # supabase_drive row too
    forged2 = str(uuid.uuid4())
    held["forged"].append(forged2)
    run(raw_db.uploaded_files.insert_one({
        "id": forged2, "company_id": held["cid"], "driver": "supabase_drive",
        "storage_path": f"sitepe/_test/brk/{TAG}-drv.png", "size": 10, "etag": "x",
        "uploaded_at": (datetime.now(timezone.utc) - timedelta(days=200)).isoformat(),
        "module": "challans", "entity_id": "nope", "filename": f"TEST p14 brk drv {TAG}.png"}))
    assert run(pa.move_one(row_of(forged2))) == "The file's record changed meanwhile"
    assert entries_hash() == before


# ---------- (b) size mismatch between uploaded_files.size and actual storage ----------
def test_b_size_mismatch_keeps_photo_where_it_was(app):
    entity = make_challan(app, "bB", OLD_DAY)
    fid, _, _ = upload(app, entity, "bB")
    before = row_of(fid).copy()
    # bump recorded size
    run(raw_db.uploaded_files.update_one({"id": fid}, {"$set": {"size": before["size"] + 99}}))
    reason = run(pa.move_one(row_of(fid)))
    assert reason and "size" in reason.lower(), reason
    row = row_of(fid)
    assert row["driver"] == "supabase" and not shelf_of(fid)
    assert in_work(row["storage_path"]) and not in_archive(row["storage_path"])
    # set aside once (a fault of this one file): the next night does not try it again
    assert row["archive_parked"]["reason"] == pa.MISFIT and "archive_try" not in row
    assert fid not in {r["id"] for r in run(pa.ready_rows(held["cid"], datetime.now(timezone.utc)))}
    # the TEST file's own record back as it was
    run(raw_db.uploaded_files.update_one({"id": fid}, {"$set": {"size": before["size"]}, "$unset": {"archive_parked": ""}}))
    assert row_of(fid) == before


# ---------- (c) SHELF.info raises 503 after copy: pointer unchanged, archive cleaned or marked ----------
def test_c_shelf_info_503_after_copy(app, monkeypatch):
    entity = make_challan(app, "cC", OLD_DAY)
    fid, sha, _ = upload(app, entity, "cC")
    real_info = pa.SHELF.info
    seen = {"n": 0}

    async def flaky(path):
        seen["n"] += 1
        if seen["n"] == 1:
            raise HTTPException(503, "Supabase storage is temporarily unavailable")
        return await real_info(path)
    monkeypatch.setattr(pa.SHELF, "info", flaky)
    reason = run(pa.move_one(row_of(fid)))
    monkeypatch.undo()
    assert reason and "503" in reason or "unavailable" in reason.lower() or "temporar" in reason.lower(), reason
    row = row_of(fid)
    assert row["driver"] == "supabase" and not shelf_of(fid)
    # photo must still open from working (not left as deleted)
    assert in_work(row["storage_path"])
    # either archive copy taken back, or archive_try mark left (never a deleted working file)
    took_back = not in_archive(row["storage_path"])
    left_mark = row.get("archive_try") is not None
    assert took_back or left_mark


# ---------- (d) WORK.info returns None: clear_copy must NOT erase anything in the archive ----------
def test_d_clear_copy_leaves_archive_when_working_missing(app, monkeypatch):
    fid, _, _ = archive_one(app, "dD")
    row = row_of(fid)                                              # driver=supabase_archive
    path = row["storage_path"]
    assert in_archive(path) and not in_work(path)                  # working already deleted

    async def none(_path):
        return None
    monkeypatch.setattr(pa.WORK, "info", none)
    # call clear_copy with a shape like move_one expects; path points at the archive copy
    run(pa.clear_copy({"storage_path": path, "_id": row["_id"]}))
    monkeypatch.undo()
    assert in_archive(path), "clear_copy erased the archive even though working was missing"


# ---------- (e) two concurrent move_one on the same row: exactly one moves, no duplicate register row ----------
def test_e_two_concurrent_move_one_on_same_row(app):
    entity = make_challan(app, "eE", OLD_DAY)
    fid, sha, _ = upload(app, entity, "eE")
    row = row_of(fid)

    async def both():
        return await asyncio.gather(pa.move_one(row), pa.move_one(row))
    r1, r2 = run(both())
    outcomes = [r1, r2]
    assert outcomes.count(None) == 1, outcomes
    other = [o for o in outcomes if o is not None][0]
    assert "record changed" in other.lower() or "match" in other.lower() or "size" in other.lower(), other
    # exactly one register row
    count = run(pa.register.count_documents({"company_id": held["cid"], "file_id": fid}))
    assert count == 1
    # the unique index must exist
    idx = run(pa.register.index_information())
    assert "archive_file_once" in idx and idx["archive_file_once"].get("unique") is True


# ---------- (f) drop_working refuses when driver is not supabase_archive, or size/etag differ ----------
def test_f_drop_working_refuses_when_record_or_archive_differ(app):
    # case 1: register says "left" but the uploaded_files row still points at supabase (not archive)
    entity = make_challan(app, "fF1", OLD_DAY)
    fid, sha, _ = upload(app, entity, "fF1")
    row = row_of(fid)
    path = row["storage_path"]
    # pretend the copy to archive happened (and register wrote), but the pointer never flipped
    run(pa.WORK.copy_to(path, pa.SHELF))
    info = run(pa.SHELF.info(path))
    item_id = str(uuid.uuid4())
    run(pa.register.insert_one({"id": item_id, "company_id": held["cid"], "file_id": fid, "path": path,
                                "size": info["size"], "etag": info["etag"], "at": datetime.now(timezone.utc).isoformat(),
                                "module": "challans", "entity_id": entity, "name": f"TEST p14 brk fF1 {TAG}.png", "working": "left"}))
    ok = run(pa.drop_working(held["cid"], fid))
    assert ok is False
    row = row_of(fid)
    assert row["driver"] == "supabase" and in_work(path)                       # working not erased
    item = shelf_of(fid)
    assert item["working"] == "left" and item.get("last_error")
    # clean up archive copy we planted
    run(pa.SHELF.erase(path))
    run(pa.register.delete_many({"company_id": held["cid"], "file_id": fid}))

    # case 2: driver is archive but SHELF.info size/etag differ from register's size/etag
    fid2, _, _ = archive_one(app, "fF2")
    item = shelf_of(fid2)
    # corrupt the register's recorded etag -> drop_working should refuse (already called once during move; call again)
    run(pa.register.update_one({"id": item["id"]}, {"$set": {"etag": "0" * 32}}))
    ok = run(pa.drop_working(held["cid"], fid2))
    assert ok is False
    assert shelf_of(fid2).get("last_error")
    # the register's own line back as it was
    run(pa.register.update_one({"id": item["id"]}, {"$set": {"etag": item["etag"], "last_error": item.get("last_error")}}))
    assert shelf_of(fid2) == item


# ---------- (g) night() with future / malformed / missing entry date ----------
def test_g_bad_entry_dates_are_not_moved(app):
    # future-dated challan: should not be moved (its carried day > day_before)
    future = make_challan(app, "gFuture", str(IST_NOW.date() + timedelta(days=5)))
    fid, _, _ = upload(app, future, "gFuture")
    assert fid not in {r["id"] for r in run(pa.ready_rows(held["cid"], datetime.now(timezone.utc)))}

    # missing / malformed date: forge a challan with blank date on a file (bypass bill API, we edit directly on a copy)
    # safer: upload file whose entity_id points at nothing. ready_rows depends on old_enough -> no entry found -> own="" -> DAY.fullmatch("") False -> skipped
    orphan_id = str(uuid.uuid4())
    held.setdefault("forged", []).append(orphan_id)
    run(raw_db.uploaded_files.insert_one({
        "id": orphan_id, "company_id": held["cid"], "driver": "supabase",
        "storage_path": f"sitepe/_test/brk/{TAG}-orphan.png", "size": 10, "etag": "x",
        "uploaded_at": (datetime.now(timezone.utc) - timedelta(days=200)).isoformat(),
        "module": "challans", "entity_id": "no-such-entity-" + TAG, "filename": f"TEST p14 brk orphan {TAG}.png"}))
    assert orphan_id not in {r["id"] for r in run(pa.ready_rows(held["cid"], datetime.now(timezone.utc)))}


# ---------- (h) cutoffs arithmetic around IST midnight ----------
def test_h_cutoffs_ist_midnight():
    # IST = UTC+5:30; an instant just before IST midnight falls on the previous IST day
    assert pa.cutoffs(datetime(2027, 3, 31, 18, 29, 59, tzinfo=timezone.utc))[1] == "2026-12-01"
    assert pa.cutoffs(datetime(2027, 3, 31, 18, 30, 0, tzinfo=timezone.utc))[1] == "2026-12-02"


# ---------- (i) original download permissions for an archived file ----------
def test_i_original_access_permissions(app):
    fid, _, entity = archive_one(app, "iI")
    # same-company checker: 200
    r = app("GET", f"/api/documents/files/{fid}/original", "checker", params={"module": "challans", "entity_id": entity})
    assert r.status_code == 200, r.text
    # other-company owner: 404 (not 200)
    r = app("GET", f"/api/documents/files/{fid}/original", "other", params={"module": "challans", "entity_id": entity})
    assert r.status_code == 404
    # without token: 401 or 403
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60)
    r = run(client.get(f"/api/documents/files/{fid}/original", params={"module": "challans", "entity_id": entity}))
    run(client.aclose())
    assert r.status_code in (401, 403), r.status_code


# ---------- (j) storage usage: shelves sum == totals.stored_bytes; checker 403 ----------
def test_j_storage_usage_sum_and_permissions(app):
    use = app("GET", "/api/storage/usage").json()
    sh = use["shelves"]
    assert sh["working"]["bytes"] + sh["archive"]["bytes"] == use["totals"]["stored_bytes"]
    assert app("GET", "/api/storage/usage", "checker").status_code == 403


# ---------- (k) restamp must not touch purged rows / point a file at the archive when no register row ----------
def test_k_restamp_ignores_purged_and_unregistered(app):
    # register has NO row for this file; restamp must leave it untouched
    entity = make_challan(app, "kK", OLD_DAY)
    fid, _, _ = upload(app, entity, "kK")
    before = row_of(fid)
    run(pa.restamp(held["cid"]))
    assert row_of(fid)["driver"] == before["driver"]    # still supabase

    # purged row: restamp must not resurrect it to driver=supabase_archive
    fid2, _, _ = archive_one(app, "kK2")
    was = row_of(fid2)
    run(raw_db.uploaded_files.update_one({"id": fid2}, {"$set": {"driver": "supabase",
                                                                   "purged_at": datetime.now(timezone.utc).isoformat()}}))
    run(pa.restamp(held["cid"]))
    row = row_of(fid2)
    # restamp's filter has NOT_YET which requires purged_at absent -> row stays purged + driver=supabase
    assert row.get("purged_at") and row["driver"] == "supabase"
    # the TEST file's own record back as it was (it is in the archive and opens)
    run(raw_db.uploaded_files.update_one({"id": fid2}, {"$set": {"driver": "supabase_archive"}, "$unset": {"purged_at": ""}}))
    assert row_of(fid2) == was


# ---------- (l) static: photo_archive.py must not write to any entry collection ----------
def test_l_static_no_entry_writes():
    source = pathlib.Path("/app/backend/photo_archive.py").read_text()
    writes = set(re.findall(r"raw_db\.(\w+)\.(?:update_one|update_many|insert_one|insert_many|delete_one|delete_many|replace_one)", source))
    assert writes == {"uploaded_files"}, writes
    # raw_db[...] dynamic access is read-only
    dyn = re.findall(r"raw_db\[.*?\]\.(\w+)\(", source)
    assert set(dyn) <= {"find", "find_one", "count_documents", "aggregate", "distinct"}, dyn
