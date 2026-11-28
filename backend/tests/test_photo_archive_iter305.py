"""Pocket 14: the 120-day archive.

Runs on the throwaway company ST7301, on its own active site "TEST P14 Archive Site", through the real app (in-process)
and the real Supabase storage. Only TEST photos that this file uploads are used. The 120 days are not waited for: the
upload time of this file's own TEST photos is set back and their TEST challans are dated in the past; nothing else is faked.
The last test makes the site inactive with the company's photo-delete switch ON (rehearsal, pocket 13 rules) to prove that
an archived photo is deleted from the archive too; at the end the switch is OFF and the site is active. About 5 minutes."""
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
import site_photo_purge as purge  # noqa: E402
from auth import create_access_token  # noqa: E402
from backup_service import KEPT_ON_RESTORE  # noqa: E402
from deps import raw_db  # noqa: E402
from site_inactive_facts import NOT_ENTRIES  # noqa: E402
from tests.inprocess_loop import LOOP  # noqa: E402

NAME, CODE = "TEST P14 Archive Site", "P14AR"
PROJECT = "65302c63-cd5f-47d5-b838-6a5197e52d2f"      # ST7301 · project of S1 Site
PARTY, ITEM = "7fd2ea6c-5663-41f6-bca9-df93fdd64c14", "ff4dd763-09a7-449a-8008-06961232be1b"
COMPANY = "Step One Test Co"
IST_NOW = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
TODAY, OLD_DAY, EDGE_DAY = (str(IST_NOW.date() - timedelta(days=n)) for n in (0, 130, 120))
TAG = uuid.uuid4().hex[:6]
STEPS = ["save", "copy", "delete_working", "opens_from_archive", "tidy"]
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
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=900)
    call = lambda method, path, who_="owner", **kw: run(client.request(method, path, headers=who[who_], **kw))
    yield call
    # however the tests ended: the switch is off and the site is active
    if call("GET", "/api/site-photos/switch").json()["on"]:
        call("POST", "/api/site-photos/switch", json={"on": False})
    if held.get("site") and site()["status"] == "inactive":
        call("POST", f"/api/site-inactive/{held['site']}/reactivate", json={"reason": "TEST pocket 14: back to active"})
    run(client.aclose())


def site():
    return run(raw_db.sites.find_one({"id": held["site"]}, {"_id": 0}))


def row_of(key):
    return run(raw_db.uploaded_files.find_one({"id": held.get(key, key)}))


def shelf_of(key):
    return run(pa.register.find_one({"company_id": held["cid"], "file_id": held.get(key, key)}, {"_id": 0}))


def in_work(path):
    return not run(pa.WORK.gone(path))


def in_archive(path):
    return not run(pa.SHELF.gone(path))


def picture():
    out = io.BytesIO()
    Image.frombytes("RGB", (96, 96), os.urandom(96 * 96 * 3)).save(out, "PNG")
    return out.getvalue()


def upload(app, key, entity, name, data=None, kind="image/png", old=130.0):
    """A TEST photo on a TEST challan; `old` sets its upload time back that many days (None = uploaded just now)."""
    data = data or picture()
    begun = app("POST", f"/api/documents/entries/challans/{entity}/uploads",
                json={"file_name": name, "size": len(data), "content_type": kind, "sha256": hashlib.sha256(data).hexdigest()})
    assert begun.status_code == 200, begun.text
    up = begun.json()
    for index in range(up["total_chunks"]):
        part = data[index * up["chunk_size"]:(index + 1) * up["chunk_size"]]
        assert app("PUT", f"/api/documents/uploads/{up['upload_id']}/chunks/{index}", content=part).status_code == 200
    done = app("POST", f"/api/documents/uploads/{up['upload_id']}/complete")
    assert done.status_code == 200, done.text
    held[key], held[f"{key}:sha"], held[f"{key}:on"] = done.json()["file"]["id"], hashlib.sha256(data).hexdigest(), entity
    if old is not None:
        stamp = (datetime.now(timezone.utc) - timedelta(days=old)).isoformat()
        run(raw_db.uploaded_files.update_one({"id": held[key], "company_id": held["cid"]}, {"$set": {"uploaded_at": stamp}}))
    return held[key]


def get(app, key, variant="original", who="owner", **params):
    return app("GET", f"/api/documents/files/{held[key]}/{variant}", who, params={"module": "challans", "entity_id": held[f"{key}:on"], **params})


def same_bytes(app, key):
    got = get(app, key)
    return got.status_code == 200 and hashlib.sha256(got.content).hexdigest() == held[f"{key}:sha"]


def listed(app, entity):
    return {f["id"]: f for f in app("GET", f"/api/documents/entries/challans/{entity}").json()["files"]}


def entries():
    """Every challan and bill of the site, byte for byte."""
    async def read():
        out = {}
        for name in ("challans", "bills"):
            async for doc in raw_db[name].find({"company_id": held["cid"], "site_id": held["site"]}).sort("_id", 1):
                out[doc["id"]] = bson.encode(doc)
        return out
    return run(read())


def ready(at=None):
    return {r["id"] for r in run(pa.ready_rows(held["cid"], at or datetime.now(timezone.utc)))}


def night(at=None):
    result = run(pa.night(at=at, company_id=held["cid"]))
    assert "off" not in result and len(result["companies"]) == 1, result
    return result["companies"][0]


def usage(app):
    return app("GET", "/api/storage/usage").json()


def status_door(app, to_inactive):
    path = f"/api/site-inactive/{held['site']}/{'deactivate' if to_inactive else 'reactivate'}"
    r = app("POST", path, json={"reason": "TEST pocket 14 archive rehearsal", "confirm_name": NAME})
    assert r.status_code == 200, r.text
    assert site()["status"] == ("inactive" if to_inactive else "active")


def challan(app, label, day):
    r = app("POST", "/api/challans", json={
        "challan_date": day, "site_id": held["site"], "party_id": PARTY, "party_type": "supplier", "company_challan_no": f"P14-{label}-{TAG}",
        "vehicle_no": "UP32 TS 1414", "remarks": f"TEST P14 archive rehearsal {label} {TAG}", "grand_total": 100,
        "line_items": [{"item_id": ITEM, "item_name": "TEST P10 Cement", "unit": "bag", "quantity": 1, "rate": 100, "amount": 100}]})
    assert r.status_code == 200, r.text
    return r.json()["challan"]["id"]


def selftest_only(real):
    """A storage call that fails for every photo but still works for the night's own throwaway test file."""
    async def call(path, *args):
        if "_selftest" in path:
            return await real(path, *args)
        raise HTTPException(503, "Supabase storage is temporarily unavailable")
    return call


def test_00_ground(app):
    cid = held["cid"]
    assert app("GET", "/api/site-photos/switch").json()["on"] is False
    found = run(raw_db.sites.find_one({"company_id": cid, "name": NAME}, {"_id": 0, "id": 1, "status": 1}))
    if not found:
        made = app("POST", "/api/sites", json={"project_id": PROJECT, "name": NAME, "code": CODE})
        assert made.status_code == 200, made.text
        found = run(raw_db.sites.find_one({"company_id": cid, "name": NAME}, {"_id": 0, "id": 1, "status": 1}))
    held["site"] = found["id"]
    if found["status"] == "inactive":
        status_door(app, False)
    assert run(raw_db.site_photo_plans.count_documents({"company_id": cid, "mode": {"$in": ["counting", "deleting"]}})) == 0
    held["old"], held["new"], held["edge"] = challan(app, "OLD", OLD_DAY), challan(app, "NEW", TODAY), challan(app, "EDGE", EDGE_DAY)
    upload(app, "a", held["old"], f"TEST p14 a {TAG}.png")
    upload(app, "pdf", held["old"], f"TEST p14 paper {TAG}.pdf", b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n" + os.urandom(64), "application/pdf")
    upload(app, "off", held["old"], f"TEST p14 taken off {TAG}.png")
    assert app("DELETE", f"/api/documents/entries/challans/{held['old']}/files/{held['off']}").status_code == 200
    upload(app, "fresh", held["old"], f"TEST p14 new upload {TAG}.png", old=None)              # old entry, photo added today
    upload(app, "young", held["new"], f"TEST p14 new entry {TAG}.png")                         # old upload time, entry dated today
    upload(app, "edge_day", held["edge"], f"TEST p14 entry 120 days {TAG}.png")                # entry exactly 120 days old
    upload(app, "edge_up", held["old"], f"TEST p14 upload 120 days {TAG}.png", old=120 - 1 / 24)   # uploaded 1 hour short of 120 days
    assert all(row_of(k)["driver"] == "supabase" and in_work(row_of(k)["storage_path"]) for k in ("a", "pdf", "off", "fresh", "young"))
    assert same_bytes(app, "a") and same_bytes(app, "pdf") and get(app, "a", "thumb").status_code == 200
    assert not any(f.get("archived") for f in listed(app, held["old"]).values())


def test_01_both_dates_must_be_older_than_120_days(app, monkeypatch):
    now = datetime.now(timezone.utc)
    first = ready(now)
    assert {held["a"], held["pdf"], held["off"]} <= first                               # a photo taken off earlier still sits in storage: it goes too
    assert not {held[k] for k in ("fresh", "young", "edge_day", "edge_up")} & first
    later = ready(now + timedelta(hours=2))
    assert held["edge_up"] in later and held["edge_day"] not in later                   # "older than 120 days", to the hour and to the day
    assert held["edge_day"] in ready(now + timedelta(days=1))
    assert pa.cutoffs(datetime(2027, 3, 31, 20, 0, tzinfo=timezone.utc)) == ("2026-12-01T20:00:00+00:00", "2026-12-02")   # the day is the IST day
    # the same file on a bill made later: the latest entry date decides
    assert run(pa.carried_days(held["cid"], [held["a"]])) == {held["a"]: OLD_DAY}

    async def billed_today(_company, ids):
        return dict.fromkeys(ids, TODAY)
    monkeypatch.setattr(pa, "carried_days", billed_today)
    assert not {held["a"], held["pdf"], held["off"]} & ready(now)


def test_02_the_night_moves_them_and_every_photo_still_opens(app):
    before, use = entries(), usage(app)
    assert use["shelves"]["on"] is True and use["shelves"]["days"] == 120
    expect = ready()
    sizes = sum(run(raw_db.uploaded_files.find_one({"id": i}))["size"] for i in expect)
    done = night()
    assert done["test_passed"] is True and [(s["step"], s["ok"]) for s in done["test"]] == [(s, True) for s in STEPS]
    assert done["moved"] == {"files": len(expect), "bytes": sizes} and done["kept_count"] == 0 and done["not_tried"] == 0 and done["twice"] == 0
    for key in ("a", "pdf", "off"):
        row, item = row_of(key), shelf_of(key)
        assert row["driver"] == "supabase_archive" and row["thumb_driver"] == "supabase" and row["archived_at"] and "archive_try" not in row
        assert row["archived_from"] == {"driver": "supabase", "path": row["storage_path"], "erased": True}
        assert item["working"] == "deleted" and item["size"] == row["size"] and item["path"] == row["storage_path"]
        # what the storage itself says: the original is in the archive and nowhere else; the preview did not move
        assert run(pa.SHELF.info(row["storage_path"])) == {"size": row["size"], "etag": item["etag"]} and not in_work(row["storage_path"])
        assert not row.get("thumb_path") or (in_work(row["thumb_path"]) and not in_archive(row["thumb_path"]))
    assert all(row_of(k)["driver"] == "supabase" and in_work(row_of(k)["storage_path"]) and not shelf_of(k) for k in ("fresh", "young", "edge_day", "edge_up"))
    # what people see: the same bytes, the preview, the download, and a small chip
    assert same_bytes(app, "a") and same_bytes(app, "pdf") and same_bytes(app, "fresh")
    assert get(app, "a", "thumb").status_code == 200
    assert "attachment" in get(app, "a", download="true").headers["content-disposition"]
    shown = listed(app, held["old"])
    assert shown[held["a"]]["archived"] is True and shown[held["pdf"]]["archived"] is True
    assert "archived" not in shown[held["fresh"]] and "archived" not in shown[held["edge_up"]] and held["off"] not in shown
    assert app("GET", f"/api/documents/entries/challans/{held['old']}").json()["count"] == 4
    assert entries() == before                                                          # no entry was written
    # the storage strip: Working + Archive = everything in storage, and the site's line moved by exactly these files
    after = usage(app)
    shelves, was = after["shelves"], use["shelves"]
    assert shelves["archive"]["bytes"] - was["archive"]["bytes"] == sizes and shelves["archive"]["files"] - was["archive"]["files"] == len(expect)
    assert was["working"]["bytes"] - shelves["working"]["bytes"] == sizes
    assert shelves["working"]["bytes"] + shelves["archive"]["bytes"] == after["totals"]["stored_bytes"] == use["totals"]["stored_bytes"]
    mine = next(s for s in shelves["by_site"] if s["key"] == held["site"])
    assert mine["name"] == NAME and mine["archive_files"] >= 3 and mine["working_files"] >= 4
    assert shelves["last_run"]["moved"]["files"] == len(expect) and shelves["last_run"]["test_passed"] is True
    assert next(r for r in after["by_driver"] if r["key"] == "supabase_archive")["name"] == "Supabase (Archive)"
    assert run(pa.mail_lines(held["cid"])) == []


def test_03_a_second_night_moves_nothing_twice(app):
    rows = {k: row_of(k) for k in ("a", "pdf", "off", "fresh", "young")}
    done = night()
    assert done["moved"] == {"files": 0, "bytes": 0} and done["kept_count"] == 0 and done["test_passed"] is True
    assert {k: row_of(k) for k in rows} == rows and same_bytes(app, "a")


def test_04_a_move_that_fails_leaves_the_photo_where_it_was(app, monkeypatch):
    for key in ("f1", "f2", "f3"):
        upload(app, key, held["old"], f"TEST p14 {key} {TAG}.png")
    untouched = lambda key: (row_of(key)["driver"] == "supabase" and "archive_try" not in row_of(key) and in_work(row_of(key)["storage_path"])
                             and not in_archive(row_of(key)["storage_path"]) and not shelf_of(key) and same_bytes(app, key))
    # (a) the copy in the archive is not the same file
    target, real_info = row_of("f1")["storage_path"], pa.SHELF.info

    async def wrong(path):
        told = await real_info(path)
        return {**told, "etag": "0" * 32} if path == target else told
    monkeypatch.setattr(pa.SHELF, "info", wrong)
    assert run(pa.move_one(row_of("f1"))) == "The copy in the archive does not match"
    monkeypatch.undo()
    assert untouched("f1")                                                              # the bad copy was taken back, the pointer never moved
    # (b) the storage does not copy
    monkeypatch.setattr(pa.WORK, "copy_to", selftest_only(pa.WORK.copy_to))
    assert run(pa.move_one(row_of("f2"))) == "Supabase storage is temporarily unavailable"
    monkeypatch.undo()
    assert untouched("f2")
    # (c) the file's record changes between the copy and the pointer
    real_copy = pa.WORK.copy_to

    async def copy_then_change(path, shelf):
        await real_copy(path, shelf)
        await raw_db.uploaded_files.update_one({"id": held["f3"]}, {"$set": {"purged_at": "TEST p14"}})
    monkeypatch.setattr(pa.WORK, "copy_to", copy_then_change)
    assert run(pa.move_one(row_of("f3"))) == "The file's record changed meanwhile"
    monkeypatch.undo()
    run(raw_db.uploaded_files.update_one({"id": held["f3"]}, {"$unset": {"purged_at": ""}}))
    assert untouched("f3")
    # (d) a file another run is working on is not touched; a mark left by a run that died is taken over after an hour
    stamp = lambda hours: (datetime.now(timezone.utc) - timedelta(hours=hours)).isoformat()
    run(raw_db.uploaded_files.update_one({"id": held["f3"]}, {"$set": {"archive_try": stamp(0)}}))
    assert run(pa.move_one(row_of("f3"))) == "The file's record changed meanwhile" and not in_archive(row_of("f3")["storage_path"])
    run(raw_db.uploaded_files.update_one({"id": held["f3"]}, {"$set": {"archive_try": stamp(2)}}))
    assert run(pa.move_one(row_of("f3"))) is None
    assert row_of("f3")["driver"] == "supabase_archive" and shelf_of("f3")["working"] == "deleted" and same_bytes(app, "f3")


def test_05_storage_stops_answering_the_night_stops_and_nothing_is_lost(app, monkeypatch):
    for n in range(4):
        upload(app, f"g{n}", held["edge"], f"TEST p14 g{n} {TAG}.png")
        run(raw_db.uploaded_files.update_one({"id": held[f"g{n}"]}, {"$set": {"uploaded_at": row_of("a")["uploaded_at"]}}))
    at = datetime.now(timezone.utc) + timedelta(days=1)      # tomorrow the 120-day-old challan is old enough
    expect = ready(at)
    assert {held[k] for k in ("f1", "f2", "g0", "g1", "g2", "g3", "edge_day")} <= expect and len(expect) >= 7
    monkeypatch.setattr(pa.WORK, "copy_to", selftest_only(pa.WORK.copy_to))
    done = night(at)
    assert done["test_passed"] is True and done["moved"]["files"] == 0
    assert done["kept_count"] == 5 and done["not_tried"] == len(expect) - 5 and len(done["kept"]) == 5
    assert all(k["reason"] == "Supabase storage is temporarily unavailable" and k["name"].startswith("TEST p14") for k in done["kept"])
    assert run(pa.mail_lines(held["cid"])) == [(f"{len(expect)} photo archive me nahi ja saki (wajah Photo Storage screen par)", True)]
    assert all(run(raw_db.uploaded_files.find_one({"id": i}))["driver"] == "supabase" for i in expect)
    assert all(same_bytes(app, k) for k in ("f1", "f2", "g0", "edge_day"))
    assert usage(app)["shelves"]["last_run"]["kept_count"] == 5
    monkeypatch.undo()
    # the working copy cannot be deleted after the move: the photo exists twice and opens from the archive
    monkeypatch.setattr(pa.WORK, "erase", selftest_only(pa.WORK.erase))
    assert run(pa.move_one(row_of("g0"))) is None
    monkeypatch.undo()
    row = row_of("g0")
    assert row["driver"] == "supabase_archive" and row["archived_from"]["erased"] is False and shelf_of("g0")["working"] == "left"
    assert in_work(row["storage_path"]) and in_archive(row["storage_path"]) and same_bytes(app, "g0")
    # the next good night: the left-over copy goes and the rest moves
    done = night(at)
    assert done["moved"]["files"] == len(expect) - 1 and done["kept_count"] == 0 and done["not_tried"] == 0 and done["twice"] == 0
    assert shelf_of("g0")["working"] == "deleted" and row_of("g0")["archived_from"]["erased"] is True and not in_work(row["storage_path"])
    assert all(row_of(k)["driver"] == "supabase_archive" and same_bytes(app, k) for k in ("f1", "f2", "g0", "g1", "g2", "g3", "edge_day"))
    assert run(pa.mail_lines(held["cid"])) == []


def test_06_the_nights_own_test_fails_and_no_photo_is_touched(app, monkeypatch):
    upload(app, "h", held["old"], f"TEST p14 h {TAG}.png")
    real_get = pa.SHELF.get

    async def other_bytes(path):
        return b"not the file" if "_selftest" in path else await real_get(path)
    monkeypatch.setattr(pa.SHELF, "get", other_bytes)
    done = night()
    assert done["test_passed"] is False and [(s["step"], s["ok"]) for s in done["test"]][3] == ("opens_from_archive", False)
    assert done["moved"]["files"] == 0 and done["kept_count"] == 0
    assert row_of("h")["driver"] == "supabase" and "archive_try" not in row_of("h") and not shelf_of("h") and same_bytes(app, "h")
    assert run(pa.mail_lines(held["cid"])) == [("Photo archive ruk gaya: raat ki jaanch pass nahi hui, koi photo nahi hili", True)]
    assert usage(app)["shelves"]["last_run"]["test_passed"] is False
    monkeypatch.undo()
    # Supabase not connected: the archive is off, nothing moves
    monkeypatch.setattr(pa, "supabase_config", lambda: None)
    assert run(pa.night(company_id=held["cid"])) == {"off": "Supabase is not connected", "companies": []}
    assert usage(app)["shelves"]["on"] is False and row_of("h")["driver"] == "supabase"
    monkeypatch.undo()
    done = night()
    assert done["test_passed"] is True and done["moved"]["files"] == 1 and row_of("h")["driver"] == "supabase_archive" and same_bytes(app, "h")


def test_06b_a_photo_that_cannot_go_is_set_aside_once_and_never_holds_up_the_others(app, monkeypatch):
    """A file the working storage does not hold, or whose size differs from the file register, is a fault of that one file."""
    for n in range(6):
        upload(app, f"m{n}", held["old"], f"TEST p14 m{n} {TAG}.png")
    upload(app, "s", held["old"], f"TEST p14 s {TAG}.png")
    upload(app, "ok", held["old"], f"TEST p14 ok {TAG}.png")                             # an ordinary old photo, uploaded after them
    run(raw_db.uploaded_files.update_one({"id": held["s"]}, {"$inc": {"size": 7}}))
    assert app("DELETE", f"/api/documents/entries/challans/{held['old']}/files/{held['m5']}").status_code == 200   # taken off by a user
    run(raw_db.uploaded_files.update_one({"id": held["m4"]}, {"$set": {"archive_try": (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()}}))
    aside, lost, real_info = [f"m{n}" for n in range(6)] + ["s"], {row_of(f"m{n}")["storage_path"] for n in range(6)}, pa.WORK.info

    async def not_there(path):                                                           # the storage says "not there" for these six only
        return None if path in lost else await real_info(path)
    monkeypatch.setattr(pa.WORK, "info", not_there)
    before, was, expect = entries(), usage(app)["shelves"]["parked"], ready()
    assert {held[k] for k in aside + ["ok"]} <= expect
    done = night()
    monkeypatch.undo()
    # six in a row could not go (the night stops after five storage failures): these are not storage failures, the rest moved
    assert done["moved"]["files"] == len(expect) - 7 and done["not_tried"] == 0 and row_of("ok")["driver"] == "supabase_archive" and same_bytes(app, "ok")
    told = sorted((k["name"], k["reason"]) for k in done["kept"] if TAG in k["name"])
    assert told == sorted([(f"TEST p14 m{n} {TAG}.png", pa.MISSING) for n in range(5)] + [(f"TEST p14 s {TAG}.png", pa.MISFIT)])   # the removed one: nothing to tell
    assert run(pa.mail_lines(held["cid"])) == [(f"{done['kept_count']} photo archive me nahi ja saki (wajah Photo Storage screen par)", True)]
    for key in aside:
        row = row_of(key)
        assert row["driver"] == "supabase" and row["archive_parked"]["reason"] == (pa.MISFIT if key == "s" else pa.MISSING) and not shelf_of(key), key
        assert ("archive_try" in row) == (key == "m4") and not in_archive(row["storage_path"]) and in_work(row["storage_path"]), key
    assert same_bytes(app, "s") and same_bytes(app, "m0") and entries() == before        # nothing was touched; the photos open as before
    shelves = usage(app)["shelves"]
    assert shelves["parked"] == was + 6 and {(f["name"], f["reason"]) for f in shelves["parked_files"]} >= set(told[-1:])
    # set aside once: the next night does not try them and has nothing to tell
    assert not {held[k] for k in aside} & ready()
    done = night()
    assert done["moved"]["files"] == 0 and done["kept_count"] == 0 and run(pa.mail_lines(held["cid"])) == []
    run(raw_db.uploaded_files.update_one({"id": held["s"]}, {"$inc": {"size": -7}}))       # the TEST file's own size back


def test_07_an_old_backup_still_finds_the_photo_in_the_archive(app):
    assert {"photo_archive_register", "photo_archive_runs"} <= KEPT_ON_RESTORE and {"photo_archive_register", "photo_archive_runs"} <= NOT_ENTRIES
    source = pathlib.Path("/app/backend/backup_service.py").read_text()
    assert source.index("await restamp(cid)") < source.index("await reshelve(cid)")
    row = row_of("a")
    # the file register as a backup from before the move would bring it back
    run(raw_db.uploaded_files.update_one({"id": held["a"]}, {"$set": {"driver": "supabase"}, "$unset": {"thumb_driver": "", "archived_at": "", "archived_from": ""}}))
    assert get(app, "a").status_code == 404
    run(pa.restamp(held["cid"]))
    assert row_of("a") == row and same_bytes(app, "a") and listed(app, held["old"])[held["a"]]["archived"] is True


def test_08_only_the_same_people_as_before(app):
    assert get(app, "a", who="other").status_code == 404                               # another company's owner
    assert app("GET", "/api/storage/usage", "checker").status_code == 403
    assert app("GET", "/api/storage/usage", "other").json()["shelves"]["by_site"] != usage(app)["shelves"]["by_site"]
    assert get(app, "a", who="checker").status_code == 200                              # Checking opens an archived photo like any other


def test_09_an_inactive_sites_delete_takes_the_archived_photo_too(app, monkeypatch):
    """Pocket 13 on top of the archive: file + preview + every left-over copy, from both shelves."""
    cid, sid = held["cid"], held["site"]
    upload(app, "twice", held["old"], f"TEST p14 twice {TAG}.png")
    monkeypatch.setattr(pa.WORK, "erase", selftest_only(pa.WORK.erase))
    assert run(pa.move_one(row_of("twice"))) is None                                    # archived, working copy left behind
    monkeypatch.undo()
    upload(app, "half", held["old"], f"TEST p14 half {TAG}.png")                         # a move that died after its copy
    run(pa.WORK.copy_to(row_of("half")["storage_path"], pa.SHELF))
    run(raw_db.uploaded_files.update_one({"id": held["half"]}, {"$set": {"archive_try": datetime.now(timezone.utc).isoformat()}}))
    upload(app, "plain", held["old"], f"TEST p14 plain {TAG}.png")
    assert held["plain"] in ready()
    before = entries()
    assert app("POST", "/api/site-photos/switch", json={"on": True, "confirm_name": COMPANY}).status_code == 200
    status_door(app, True)
    plan = run(purge.plans.find_one({"_id": sid}))
    assert plan["mode"] == "counting"
    # while the 7 days run, the site's photos are left alone by the archive
    assert not {held["plain"], held["half"], held["fresh"], held["edge_up"]} & ready(datetime.now(timezone.utc) + timedelta(days=1))
    monkeypatch.setattr(pa.WORK, "erase", selftest_only(pa.WORK.erase))                  # (the left-over copy of "twice" stays for the delete below)
    assert night()["moved"]["files"] == 0 and row_of("plain")["driver"] == "supabase" and shelf_of("twice")["working"] == "left"
    monkeypatch.undo()
    others = run(purge.plans.count_documents({"company_id": cid, "mode": {"$in": ["counting", "deleting"]}, "_id": {"$ne": sid}}))
    assert others == 0, "another site of ST7301 has a photo count running: the rehearsal does not run"
    runs = run(purge.night(at=datetime.fromisoformat(plan["due_at"]) + timedelta(minutes=1), company_id=cid))
    assert runs[0]["run"]["equal"] is True and run(purge.plans.find_one({"_id": sid}))["mode"] == "done"
    gone = {r["key"]: r for r in run(purge.register.find({"company_id": cid, "site_id": sid}).to_list(None))}
    places = lambda key: [(p["place"], p["result"]) for p in gone[held[key]]["places"]]
    assert places("a") == [("Archive: file", "deleted"), ("Supabase: preview", "deleted")]
    assert places("pdf") == [("Archive: file", "deleted")]
    assert places("twice") == [("Archive: file", "deleted"), ("Supabase: preview", "deleted"), ("Supabase: working copy", "deleted")]
    assert places("half") == [("Supabase: file", "deleted"), ("Supabase: preview", "deleted"), ("Archive: unfinished copy", "deleted")]
    assert places("plain") == [("Supabase: file", "deleted"), ("Supabase: preview", "deleted")]
    for key in ("a", "pdf", "off", "twice", "half", "plain", "f1", "g0", "h", "fresh", "young", "edge_day"):
        row = row_of(key)
        assert gone[held[key]]["status"] == "deleted" and row["purged_at"], key
        assert not in_work(row["storage_path"]) and not in_archive(row["storage_path"]), key
        assert not row.get("thumb_path") or not in_work(row["thumb_path"]), key
    assert entries() == before
    assert get(app, "a").status_code == 410 and get(app, "twice").status_code == 410
    shown = listed(app, held["old"])
    assert shown[held["a"]]["gone"]["text"].startswith("Photo hata di gayi") and "archived" not in shown[held["a"]]
    # the archive's own list knows the left-over working copy went with the delete
    assert night()["twice"] == 0 and shelf_of("twice")["working"] == "purged"
    assert app("POST", "/api/site-photos/switch", json={"on": False}).status_code == 200
    status_door(app, False)
    assert run(raw_db.photo_delete_switch.count_documents({"on": True})) == 0 and site()["status"] == "active"


def test_10_in_the_code():
    source = pathlib.Path("/app/backend/photo_archive.py").read_text()
    # no entry is ever written: the only collections written are the file register and the archive's own two lists
    assert set(re.findall(r"raw_db\.(\w+)\.(?:update_one|update_many|insert_one|insert_many|delete_one|delete_many|replace_one)", source)) == {"uploaded_files"}
    assert re.findall(r"raw_db\[.*?\]\.(\w+)\(", source) == ["find", "find"]          # entries are only read (their dates)
    assert set(re.findall(r"\b(register|runs)\.(\w+)\(", source)) == {("register", "create_index"), ("register", "find_one"), ("register", "update_one"),
                                                                      ("register", "find"), ("register", "count_documents"), ("register", "distinct"),
                                                                      ("runs", "update_one"), ("runs", "find_one")}
    # the working copy is deleted in one place only, after the pointer moved and the archive was asked again
    drop = source.split("async def drop_working")[1].split("async def move_one")[0]
    assert source.count("WORK.erase(") == 3 and drop.count("WORK.erase(") == 1 and source.split("async def prove")[1].count("WORK.erase(") == 2
    assert drop.index('!= "supabase_archive"') < drop.index("SHELF.info(") < drop.index("WORK.erase(")
    move = source.split("async def move_one")[1].split("async def prove")[0]
    assert move.index("WORK.copy_to(") < move.index("SHELF.info(") < move.index('"driver": "supabase_archive"') < move.index("drop_working(")
    # an archive copy is taken back only while the working storage still holds the photo
    clear = source.split("async def clear_copy")[1].split("async def drop_working")[0]
    assert source.count("SHELF.erase(") == 2 and clear.index("if await WORK.info(") < clear.index("SHELF.erase(")
    from documents.drivers import DRIVERS
    assert DRIVERS["supabase_archive"].bucket == "sitepe-archive" != DRIVERS["supabase"].bucket
    cron = pathlib.Path("/app/backend/routers/cron_jobs.py").read_text()
    assert cron.index("await run_night(run)") < cron.index("await archive_night(run)")   # after the delete work, never beside it
    assert "archive_lines(cid)" in pathlib.Path("/app/backend/morning_mail.py").read_text()


def test_11_the_night_job_itself_runs():
    from routers import cron_jobs

    async def fire():
        await cron_jobs.start(pa.run_night, f"p14-{TAG}", "photo-night")
        await asyncio.gather(*list(cron_jobs._running))
        return await raw_db.cron_runs.find_one({"run_id": f"p14-{TAG}"})
    row = run(fire())
    assert row["job"] == "photo-night" and row["status"] == "succeeded"
    assert run(raw_db.photo_delete_switch.count_documents({"on": True})) == 0
