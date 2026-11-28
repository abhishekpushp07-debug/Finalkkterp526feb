"""Pocket 13: an inactive site's photos: 7 days to Restore, then deleted for ever from every place.

The whole rehearsal runs on the throwaway company ST7301, on its own site "TEST P13 Photo Site", through the real app
(in-process) and the real storages. Only TEST photos that this file uploads are ever deleted.
The 7 days are not waited for: the night run is told to stand on a later day (`night(at=...)`), nothing else is faked.
At the end the company's switch is OFF and the site is active. About 6 minutes."""
import asyncio
import hashlib
import io
import os
import pathlib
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
import site_photo_purge as purge  # noqa: E402
from auth import create_access_token  # noqa: E402
from backup_service import KEPT_ON_RESTORE  # noqa: E402
from deps import raw_db  # noqa: E402
from documents import shelf  # noqa: E402
from documents.drivers import DRIVERS, MARKER  # noqa: E402
from documents.service import thumbs  # noqa: E402
from routers import documents as documents_router, site_photos  # noqa: E402
from tests.inprocess_loop import LOOP  # noqa: E402

NAME, CODE = "TEST P13 Photo Site", "P13PH"
PROJECT = "65302c63-cd5f-47d5-b838-6a5197e52d2f"      # ST7301 · project of S1 Site
OTHER_SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # ST7301 · S1 Site
PARTY, ITEM = "7fd2ea6c-5663-41f6-bca9-df93fdd64c14", "ff4dd763-09a7-449a-8008-06961232be1b"
COMPANY = "Step One Test Co"
TODAY = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).strftime("%Y-%m-%d")
TAG = uuid.uuid4().hex[:6]
held = {}


def run(coro):
    return LOOP.run_until_complete(coro)


def days(n):
    return datetime.now(timezone.utc) + timedelta(days=n)


@pytest.fixture(scope="module")
def app():
    async def heads(code, phone):
        cid = (await raw_db.companies.find_one({"code": code}, {"_id": 0, "id": 1}))["id"]
        user = await raw_db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0})
        return cid, {"Authorization": "Bearer " + create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})}
    cid, owner = run(heads("ST7301", "9111107301"))
    held["owner"] = run(raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0}))
    who = {"owner": owner, "checker": run(heads("ST7301", "9111107303"))[1], "other": run(heads("JO2026", "9000000201"))[1],
           "untested": run(heads("WA2606", "9111102606"))[1]}
    held["cid"] = cid
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=900)
    call = lambda method, path, who_="owner", **kw: run(client.request(method, path, headers=who[who_], **kw))
    yield call
    # however the tests ended: the switch is off and the site is active
    if call("GET", "/api/site-photos/switch").json()["on"]:
        call("POST", "/api/site-photos/switch", json={"on": False})
    if held.get("site") and site()["status"] == "inactive":
        call("POST", f"/api/site-inactive/{held['site']}/reactivate", json={"reason": "TEST pocket 13: back to active"})
    run(client.aclose())


def site():
    return run(raw_db.sites.find_one({"id": held["site"]}, {"_id": 0}))


def plan():
    return run(raw_db.site_photo_plans.find_one({"_id": held["site"]}))


def reg(key=None):
    rows = run(purge.register.find({"company_id": held["cid"], "site_id": held["site"]}, {"_id": 0}).to_list(None))
    return {r["key"]: r for r in rows} if key is None else next(r for r in rows if r["key"] == key)


def file_row(file_id):
    return run(raw_db.uploaded_files.find_one({"id": file_id}))


def gone_now():
    return sum(r["status"] in purge.GONE for r in reg().values())


def events(kind):
    return run(raw_db.site_status_events.count_documents({"company_id": held["cid"], "kind": kind,
                                                          "$or": [{"site_id": held["site"]}, {"site_id": None}]}))


def picture():
    image = Image.frombytes("RGB", (96, 96), os.urandom(96 * 96 * 3))
    out = io.BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def upload(app, module, entity, name, data=None, kind="image/png"):
    data = data or picture()
    begun = app("POST", f"/api/documents/entries/{module}/{entity}/uploads",
                json={"file_name": name, "size": len(data), "content_type": kind, "sha256": hashlib.sha256(data).hexdigest()})
    assert begun.status_code == 200, begun.text
    up = begun.json()
    for index in range(up["total_chunks"]):
        part = data[index * up["chunk_size"]:(index + 1) * up["chunk_size"]]
        assert app("PUT", f"/api/documents/uploads/{up['upload_id']}/chunks/{index}", content=part).status_code == 200
    done = app("POST", f"/api/documents/uploads/{up['upload_id']}/complete")
    assert done.status_code == 200, done.text
    return done.json()["file"]["id"]


def opens(app, file_id, entity=None, module="challans", variant="original"):
    return app("GET", f"/api/documents/files/{file_id}/{variant}", params={"module": module, "entity_id": entity or held["c1"]}).status_code


def in_storage(file_id):
    """What the storages themselves say about every place of one photo: True = still there."""
    row = file_row(file_id)
    places = [(row["driver"], row["storage_path"])] + ([(row["driver"], row["thumb_path"])] if row.get("thumb_path") else [])
    old = row.get("moved_from") or {}
    places += [("emergent", p) for p in (old.get("path"), old.get("thumb_path")) if p]
    return [not run(DRIVERS[name].gone(path)) for name, path in places]


def entries():
    """Every entry of the site, byte for byte."""
    async def read():
        out = {}
        for name in ("challans", "bills"):
            async for doc in raw_db[name].find({"company_id": held["cid"], "site_id": held["site"]}).sort("_id", 1):
                out[doc["id"]] = bson.encode(doc)
        return out
    return run(read())


def night(at):
    others = run(raw_db.site_photo_plans.count_documents({"company_id": held["cid"], "mode": {"$in": ["counting", "deleting"]},
                                                          "_id": {"$ne": held["site"]}}))
    assert others == 0, "another site of ST7301 has a photo count running: the rehearsal does not run"
    return run(purge.night(at=at, company_id=held["cid"]))


def status_door(app, to_inactive):
    path = f"/api/site-inactive/{held['site']}/{'deactivate' if to_inactive else 'reactivate'}"
    r = app("POST", path, json={"reason": "TEST pocket 13 photo rehearsal", "confirm_name": NAME})
    assert r.status_code == 200, r.text
    assert site()["status"] == ("inactive" if to_inactive else "active")


def challan(app, label):
    r = app("POST", "/api/challans", json={
        "challan_date": TODAY, "site_id": held["site"], "party_id": PARTY, "party_type": "supplier", "company_challan_no": f"P13-{label}-{TAG}",
        "vehicle_no": "UP32 TS 1313", "remarks": f"TEST P13 photo rehearsal {label} {TAG}", "grand_total": 100,
        "line_items": [{"item_id": ITEM, "item_name": "TEST P10 Cement", "unit": "bag", "quantity": 1, "rate": 100, "amount": 100}]})
    assert r.status_code == 200, r.text
    return r.json()["challan"]["id"]


def test_00_ground(app, monkeypatch):
    """The rehearsal's own site, two TEST challans and their TEST photos (one PDF, one photo taken off earlier,
    one photo in the built-in storage, one moved from the built-in storage, two whose tag names another site)."""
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
    # what earlier runs of this file left on the site (their photos are gone or kept): everything below is measured from here
    held["old"] = reg()
    held["old_gone"], held["old_blank"] = gone_now(), sum(r["status"] == "blanked" for r in held["old"].values())
    held["old_photos"] = next(s for s in app("GET", "/api/site-inactive/overview").json()["sites"] if s["id"] == held["site"])["photos"]["count"]
    assert (plan() or {}).get("mode") not in ("counting", "deleting")
    held["c1"], held["c2"] = challan(app, "A"), challan(app, "B")
    held["a"] = upload(app, "challans", held["c1"], f"TEST p13 a {TAG}.png")
    held["pdf"] = upload(app, "challans", held["c1"], f"TEST p13 paper {TAG}.pdf",
                         b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n" + os.urandom(64), "application/pdf")
    held["tag1"] = upload(app, "challans", held["c1"], f"TEST p13 tag one {TAG}.png")
    held["tag2"] = upload(app, "challans", held["c1"], f"TEST p13 tag two {TAG}.png")
    held["e"] = upload(app, "challans", held["c2"], f"TEST p13 e {TAG}.png")
    held["off"] = upload(app, "challans", held["c2"], f"TEST p13 taken off {TAG}.png")
    assert app("DELETE", f"/api/documents/entries/challans/{held['c2']}/files/{held['off']}").status_code == 200

    async def builtin():
        return "emergent"
    monkeypatch.setattr(documents_router, "choose", builtin)
    held["blank"] = upload(app, "challans", held["c2"], f"TEST p13 builtin {TAG}.png")
    held["moved"] = upload(app, "challans", held["c2"], f"TEST p13 moved {TAG}.png")
    assert run(shelf.move_one(file_row(held["moved"])))[0] is None
    assert file_row(held["blank"])["driver"] == "emergent" and file_row(held["moved"])["moved_from"]["path"]
    # the tag of two photos names another site (what an entry moved to another site leaves behind)
    run(raw_db.uploaded_files.update_many({"id": {"$in": [held["tag1"], held["tag2"]]}}, {"$set": {"tags.site_id": OTHER_SITE}}))
    held["all"] = [held[k] for k in ("a", "pdf", "tag1", "tag2", "e", "off", "blank", "moved")]
    assert all(all(in_storage(f)) for f in held["all"])
    assert opens(app, held["a"], variant="thumb") == 200 and thumbs.get(file_row(held["a"])["thumb_path"]) is not None


def test_01_switch_off_nothing_is_ever_deleted(app):
    status_door(app, True)
    quiet = lambda: (plan() or {}).get("mode") not in ("counting", "deleting") and reg() == held["old"]
    assert quiet()
    seen = app("GET", "/api/site-inactive/overview").json()
    mine = next(s for s in seen["sites"] if s["id"] == held["site"])
    assert seen["photo_switch_on"] is False and mine["photos"]["count"] == held["old_photos"] + 7
    assert (mine["photo_plan"] or {}).get("mode") not in ("counting", "deleting")
    check = app("GET", f"/api/site-inactive/{held['site']}/precheck").json()
    assert check["photo_switch_on"] is False
    r = app("POST", f"/api/site-photos/{held['site']}/delete", json={"confirm_name": NAME})
    assert r.status_code == 409 and "switch" in r.json()["detail"]
    assert night(days(60)) == [] and quiet()
    assert all(all(in_storage(f)) for f in held["all"])
    look = app("GET", f"/api/site-photos/{held['site']}/photos").json()   # a look only: nothing is saved
    assert look["switch_on"] is False and quiet()
    assert look["totals"]["pending"]["files"] == 6 and look["totals"]["held"]["files"] == 2


def test_02_only_the_owner_and_only_his_own_company(app):
    sid = held["site"]
    for method, path, body in (("GET", "/api/site-photos/switch", None), ("POST", "/api/site-photos/switch", {"on": True, "confirm_name": COMPANY}),
                               ("GET", f"/api/site-photos/{sid}/photos", None), ("POST", f"/api/site-photos/{sid}/delete", {"confirm_name": NAME}),
                               ("POST", f"/api/site-photos/{sid}/restore", None), ("POST", f"/api/site-photos/{sid}/stop", None),
                               ("POST", f"/api/site-photos/{sid}/retry", None), ("POST", f"/api/site-photos/{sid}/held/x", {"delete": True}),
                               ("GET", f"/api/site-photos/{sid}/certificate", None)):
        assert app(method, path, "checker", json=body).status_code == 403, path
        if "switch" not in path:
            assert app(method, path, "other", json=body).status_code == 404, path
    assert app("GET", "/api/site-photos/switch").json()["on"] is False and reg() == held["old"]


def test_03_the_switch_is_the_owners_and_one_company_at_a_time(app, monkeypatch):
    wrong = app("POST", "/api/site-photos/switch", json={"on": True, "confirm_name": "Step One"})
    assert wrong.status_code == 400 and "company name" in wrong.json()["detail"]
    # a company that never passed the delete test cannot turn it on
    name = run(raw_db.companies.find_one({"code": "WA2606"}, {"_id": 0, "name": 1}))["name"]
    untested = app("POST", "/api/site-photos/switch", "untested", json={"on": True, "confirm_name": name})
    assert untested.status_code == 409 and "delete test" in untested.json()["detail"]

    async def down(_name):
        return False
    monkeypatch.setattr(site_photos, "healthy", down)
    offline = app("POST", "/api/site-photos/switch", json={"on": True, "confirm_name": COMPANY})
    assert offline.status_code == 409 and "Supabase" in offline.json()["detail"]
    monkeypatch.undo()
    assert run(raw_db.photo_delete_switch.count_documents({"on": True})) == 0
    on = app("POST", "/api/site-photos/switch", json={"on": True, "confirm_name": " step one test co "})
    assert on.status_code == 200 and on.json()["on"] is True and on.json()["by_name"] == "Step1 Owner"
    assert app("POST", "/api/site-photos/switch", json={"on": True, "confirm_name": COMPANY}).status_code == 409
    switches = run(raw_db.photo_delete_switch.find({"on": True}).to_list(None))
    assert [s["_id"] for s in switches] == [held["cid"]]          # this company only
    assert app("GET", "/api/site-photos/switch", "other").json()["on"] is False
    # a site that was already inactive does not start by itself
    assert night(days(60)) == [] and reg() == held["old"]


def test_04_delete_photos_starts_seven_days_and_restore_keeps(app):
    sid = held["site"]
    assert app("POST", f"/api/site-photos/{sid}/delete", json={"confirm_name": "wrong"}).status_code == 400
    began = app("POST", f"/api/site-photos/{sid}/delete", json={"confirm_name": NAME})
    assert began.status_code == 200, began.text
    due = datetime.fromisoformat(began.json()["due_at"])
    assert timedelta(days=7) - timedelta(minutes=2) < due - datetime.now(timezone.utc) <= timedelta(days=7)
    assert app("POST", f"/api/site-photos/{sid}/delete", json={"confirm_name": NAME}).status_code == 409
    rows = reg()
    assert {k: rows[held[k]]["status"] for k in ("a", "pdf", "e", "off", "blank", "moved")} == dict.fromkeys(("a", "pdf", "e", "off", "blank", "moved"), "pending")
    assert rows[held["off"]]["removed_earlier"] is True and rows[held["a"]]["entry_no"] and rows[held["a"]]["sha256"]
    assert all(rows[held[k]]["status"] == "held" and rows[held[k]]["soft"] and "tag" in rows[held[k]]["hold_reason"] for k in ("tag1", "tag2"))
    listed = app("GET", f"/api/documents/entries/challans/{held['c1']}").json()
    assert listed["purge_due"] == began.json()["due_at"] and listed["gone_count"] == 0 and listed["count"] == 4
    mine = next(s for s in app("GET", "/api/site-inactive/overview").json()["sites"] if s["id"] == sid)
    assert mine["photo_plan"]["mode"] == "counting" and mine["photo_plan"]["days_left"] == 7 and mine["photo_plan"]["counts"]["pending"]["files"] == 6
    assert any("7 din me hat jayengi" in text and not red for text, red in run(purge.mail_lines(held["cid"])))
    night(days(6.9))                                    # the 7th day is not over: nothing goes
    assert plan()["mode"] == "counting" and all(all(in_storage(f)) for f in held["all"])
    assert app("POST", f"/api/site-photos/{sid}/restore").status_code == 200
    assert plan()["mode"] == "kept" and events("photos_restored") >= 1
    assert app("POST", f"/api/site-photos/{sid}/restore").status_code == 409
    night(days(60))
    assert all(all(in_storage(f)) for f in held["all"]) and opens(app, held["a"]) == 200
    assert app("GET", f"/api/documents/entries/challans/{held['c1']}").json()["purge_due"] is None
    assert site()["status"] == "inactive"               # Restore keeps the site inactive


def test_05_reactivation_cancels_and_a_new_inactivation_starts_the_count(app):
    sid = held["site"]
    assert app("POST", f"/api/site-photos/{sid}/delete", json={"confirm_name": NAME}).status_code == 200
    status_door(app, False)
    assert plan()["mode"] == "kept" and plan()["stopped_reason"] == "reactivated" and events("photos_countdown_cancelled") >= 1
    night(days(60))
    assert all(all(in_storage(f)) for f in held["all"])
    r = app("POST", f"/api/site-photos/{sid}/delete", json={"confirm_name": NAME})
    assert r.status_code == 409 and "active" in r.json()["detail"]      # an active site's photos stay
    status_door(app, True)
    assert plan()["mode"] == "counting" and plan()["source"] == "inactivated"
    assert app("GET", f"/api/site-inactive/{sid}/precheck").json()["photo_switch_on"] is True


def test_06_a_delete_that_did_not_happen_is_never_called_deleted(app, monkeypatch):
    real = DRIVERS["supabase"].erase

    async def broken(path):
        raise HTTPException(503, "Supabase did not delete the file")
    monkeypatch.setattr(DRIVERS["supabase"], "erase", broken)
    start = datetime.fromisoformat(plan()["started_at"])
    night(start + timedelta(days=7, minutes=1))
    assert plan()["mode"] == "deleting" and events("photos_delete_began") >= 1
    rows = reg()
    for k in ("a", "pdf", "e", "off", "moved"):
        assert rows[held[k]]["status"] == "pending" and rows[held[k]]["tries"] == 1 and "Supabase" in rows[held[k]]["last_error"]
        assert all(in_storage(held[k])) and not file_row(held[k]).get("purged_at")
    assert rows[held["blank"]]["status"] == "blanked"    # the built-in storage answered: that one photo is gone
    night(start + timedelta(days=7, minutes=2))          # the same night again: nothing is tried twice
    assert reg()[held["a"]]["tries"] == 1
    assert opens(app, held["a"]) == 200

    async def no_preview(path):                          # the photo goes, its preview does not: still not "deleted"
        if path.endswith("_t.webp"):
            raise HTTPException(503, "Supabase did not delete the file")
        return await real(path)
    monkeypatch.setattr(DRIVERS["supabase"], "erase", no_preview)
    run(purge.register.update_one({"id": reg()[held["e"]]["id"]}, {"$set": {"tried_night": None}}))
    night(start + timedelta(days=7, minutes=3))
    half = reg()[held["e"]]
    assert half["status"] == "pending" and half["tries"] == 2 and half["places"] == [{"place": "Supabase: file", "result": "deleted"}]
    assert in_storage(held["e"]) == [False, True]
    monkeypatch.setattr(DRIVERS["supabase"], "erase", broken)
    night(start + timedelta(days=8, minutes=1))
    night(start + timedelta(days=9, minutes=1))
    rows = reg()
    assert all(rows[held[k]]["status"] == "failed" for k in ("a", "pdf", "e", "off", "moved"))
    assert plan()["mode"] == "done" and plan()["last_run"]["equal"] is True
    assert any("photo nahi mit saki" in text and red for text, red in run(purge.mail_lines(held["cid"])))
    assert all(in_storage(held["a"])) and opens(app, held["a"]) == 200
    monkeypatch.undo()
    again = app("POST", f"/api/site-photos/{held['site']}/retry")
    assert again.status_code == 200 and again.json()["files"] == 5 and plan()["mode"] == "deleting"
    assert app("POST", f"/api/site-photos/{held['site']}/restore").status_code == 409   # deleting has begun: only Stop


def test_07_stop_keeps_what_is_still_there(app, monkeypatch):
    real, sid = purge.purge_row, held["site"]

    async def one_then_stop(row, night_):
        result = await real(row, night_)
        await site_photos.stop_delete(sid, user=held["owner"])     # the owner presses Stop while the night run is at work
        return result
    monkeypatch.setattr(purge, "purge_row", one_then_stop)
    night(days(20))
    monkeypatch.undo()
    rows = reg()
    gone = [k for k in ("a", "pdf", "e", "off", "moved") if rows[held[k]]["status"] == "deleted"]
    assert len(gone) == 1 and plan()["mode"] == "stopped" and plan()["stopped_reason"] == "owner" and events("photos_stopped") >= 1
    assert gone_now() == held["old_gone"] + 2            # that one and the built-in one of the night before
    held["first_gone"] = gone[0]
    for k in ("a", "pdf", "off", "moved"):
        if k != gone[0]:
            assert rows[held[k]]["status"] == "pending" and all(in_storage(held[k]))
    assert not any(in_storage(held[gone[0]])) and file_row(held[gone[0]])["purged_at"]
    assert app("POST", f"/api/site-photos/{sid}/stop").status_code == 409
    night(days(40))                                      # stopped: nothing more goes
    assert gone_now() == held["old_gone"] + 2


def test_08_one_moved_number_stops_the_cleaning(app, monkeypatch):
    sid, real, calls, alarms = held["site"], purge.site_ledger, [], events("photos_stopped_numbers_moved")
    assert app("POST", f"/api/site-photos/{sid}/delete", json={"confirm_name": NAME}).status_code == 200

    async def moved(cid, site_id, fingerprint=False):
        rows = await real(cid, site_id, fingerprint=fingerprint)
        calls.append(1)
        if len(calls) > 1:
            rows[0] = {**rows[0], "fingerprint": "someone changed an entry"}
        return rows
    monkeypatch.setattr(purge, "site_ledger", moved)
    monkeypatch.setattr(purge, "CHUNK", 1)
    before = gone_now()
    night(datetime.fromisoformat(plan()["due_at"]) + timedelta(minutes=1))
    monkeypatch.undo()
    now = plan()
    assert now["mode"] == "stopped" and now["stopped_reason"] == "numbers_moved" and now["moved"] and now["last_run"]["equal"] is False
    assert gone_now() == before + 1                      # it stopped after the very next photo
    assert events("photos_stopped_numbers_moved") == alarms + 1
    assert any("hisaab badla" in text and red for text, red in run(purge.mail_lines(held["cid"])))
    night(days(60))
    assert gone_now() == before + 1


def test_09_everything_goes_and_no_entry_changes(app):
    sid = held["site"]
    before, usage = entries(), app("GET", "/api/storage/usage").json()["totals"]
    assert app("POST", f"/api/site-photos/{sid}/delete", json={"confirm_name": NAME}).status_code == 200
    runs = night(datetime.fromisoformat(plan()["due_at"]) + timedelta(minutes=1))
    assert runs[0]["run"]["equal"] is True
    rows, now = reg(), plan()
    assert now["mode"] == "done" and now["done_at"] and now["last_run"]["equal"] is True and events("photos_deleted") >= 1
    for k in ("a", "pdf", "e", "off", "moved"):
        row = rows[held[k]]
        assert row["status"] == "deleted" and row["done_at"] and not any(in_storage(held[k])), k
        assert file_row(held[k])["purged_at"] and row["places"][0] == {"place": "Supabase: file", "result": "deleted"}
    assert rows[held["blank"]]["status"] == "blanked" and run(DRIVERS["emergent"].get(file_row(held["blank"])["storage_path"])) == MARKER
    assert [p["place"] for p in rows[held["moved"]]["places"]] == ["Supabase: file", "Supabase: preview", "Built-in storage: old copy", "Built-in storage: old preview"]
    assert [p["result"] for p in rows[held["moved"]]["places"]] == ["deleted", "deleted", "blanked", "blanked"]
    assert entries() == before                               # every entry byte for byte what it was
    # the two photos whose tag names another site were not touched
    assert all(rows[held[k]]["status"] == "held" and all(in_storage(held[k])) and opens(app, held[k]) == 200 for k in ("tag1", "tag2"))
    # what people see now
    assert opens(app, held["a"]) == 410 and opens(app, held["a"], variant="thumb") == 410 and opens(app, held["e"], held["c2"]) == 410
    assert thumbs.get(file_row(held["a"])["thumb_path"]) is None
    listed = app("GET", f"/api/documents/entries/challans/{held['c1']}").json()
    notes = {f["id"]: f.get("gone") for f in listed["files"]}
    assert listed["count"] == 2 and listed["gone_count"] == 2 and listed["purge_due"] is None
    assert notes[held["a"]]["text"].startswith("Photo hata di gayi — site inactive · ") and notes[held["tag1"]] is None
    mine = next(s for s in app("GET", "/api/site-inactive/overview").json()["sites"] if s["id"] == sid)
    assert mine["photos"]["count"] == held["old_photos"] + 2 and mine["photo_plan"]["counts"]["gone"]["files"] == held["old_gone"] + 6
    after = app("GET", "/api/storage/usage").json()["totals"]
    assert after["files"] + after["removed_files"] < usage["files"] + usage["removed_files"]
    night(days(90))                                          # nothing is counted twice
    assert reg() == rows


def test_10_certificate_has_a_line_for_every_photo(app):
    from openpyxl import load_workbook
    sid = held["site"]
    book = app("GET", f"/api/site-photos/{sid}/certificate", params={"fmt": "xlsx"})
    assert book.status_code == 200 and "certificate.xlsx" in book.headers["content-disposition"]
    lines = [[c.value for c in row] for row in load_workbook(io.BytesIO(book.content)).active.iter_rows()]
    top = {line[0]: line[1] for line in lines if line[0] and line[0] != "#"}
    assert top["Site"] == NAME and top["Photos and documents gone for ever"].startswith(f"{held['old_gone'] + 6} files")
    assert top["Of these, only blanked"] == held["old_blank"] + 1 and top["Entries before = after"].startswith("Yes")
    table = lines[next(i for i, line in enumerate(lines) if line[0] == "#") + 1:]
    assert len(table) == len(held["old"]) + 8
    by_name = {line[5]: line for line in table}
    assert by_name[f"TEST p13 a {TAG}.png"][9] == "Deleted for ever" and by_name[f"TEST p13 a {TAG}.png"][7] == file_row(held["a"])["sha256"]
    assert by_name[f"TEST p13 builtin {TAG}.png"][9].startswith("Blanked") and by_name[f"TEST p13 tag one {TAG}.png"][9].startswith("Held")
    assert by_name[f"TEST p13 taken off {TAG}.png (taken off earlier)"][9] == "Deleted for ever"
    moved = by_name[f"TEST p13 moved {TAG}.png"][11]
    assert "Supabase: file = deleted" in moved and "Built-in storage: old copy = blanked" in moved
    paper = app("GET", f"/api/site-photos/{sid}/certificate", params={"fmt": "pdf"})
    assert paper.status_code == 200 and paper.content.startswith(b"%PDF")
    assert app("GET", f"/api/site-photos/{sid}/certificate", params={"fmt": "doc"}).status_code == 400


def test_11_a_held_photo_waits_for_the_owner(app, monkeypatch):
    sid, rows = held["site"], reg()
    keep = app("POST", f"/api/site-photos/{sid}/held/{rows[held['tag1']]['id']}", json={"delete": False})
    assert keep.status_code == 200 and keep.json()["status"] == "kept"
    assert app("POST", f"/api/site-photos/{sid}/held/{rows[held['tag1']]['id']}", json={"delete": True}).status_code == 404   # decided once
    go = app("POST", f"/api/site-photos/{sid}/held/{rows[held['tag2']]['id']}", json={"delete": True})
    assert go.status_code == 200 and go.json()["status"] == "pending" and plan()["mode"] == "deleting"
    assert all(in_storage(held["tag2"]))                     # only the night run deletes

    async def elsewhere(cfg, company_id, entry):             # the entry went to another site after the owner's tap
        return OTHER_SITE
    monkeypatch.setattr(purge, "owner_site", elsewhere)
    night(days(1))
    monkeypatch.undo()
    moved = reg()[held["tag2"]]
    assert moved["status"] == "held" and moved["soft"] is False and "not found on this site" in moved["hold_reason"]
    assert all(in_storage(held["tag2"])) and opens(app, held["tag2"]) == 200 and plan()["mode"] == "done"
    assert app("POST", f"/api/site-photos/{sid}/held/{moved['id']}", json={"delete": True}).status_code == 409
    # the entry is on this site after all: the next Delete photos looks at it afresh
    assert app("POST", f"/api/site-photos/{sid}/delete", json={"confirm_name": NAME}).status_code == 200
    night(datetime.fromisoformat(plan()["due_at"]) + timedelta(minutes=1))
    rows = reg()
    assert rows[held["tag2"]]["status"] == "deleted" and not any(in_storage(held["tag2"])) and plan()["mode"] == "done"
    assert rows[held["tag1"]]["status"] == "kept" and all(in_storage(held["tag1"])) and opens(app, held["tag1"]) == 200
    # a photo that cannot go from here stays held whatever is pressed
    run(purge.register.update_one({"id": rows[held["tag1"]]["id"]}, {"$set": {"status": "held", "soft": False, "hold_reason": "This photo is not in the file register"}}))
    hard = app("POST", f"/api/site-photos/{sid}/held/{rows[held['tag1']]['id']}", json={"delete": True})
    assert hard.status_code == 409 and all(in_storage(held["tag1"]))
    run(purge.register.update_one({"id": rows[held["tag1"]]["id"]}, {"$set": {"status": "kept", "hold_reason": "The owner chose to keep it"}}))


def test_12_the_rules_that_decide_one_photo():
    site_id, entry, row = "s1", {"id": "e", "site_id": "s1"}, {"tags": {"site_id": "s1"}}
    assert purge.verdict(site_id, entry, row, True, {"s1"})[0] == "pending"
    assert purge.verdict(site_id, entry, row, True, {"s1", "s2"})[0] == "kept_shared"                 # also on another site's bill
    assert purge.verdict(site_id, entry, None, True, set())[:1] + purge.verdict(site_id, entry, None, True, set())[2:] == ("held", False)
    assert purge.verdict(site_id, entry, None, False, set())[0] == "pending"                           # first-generation file on the disk
    assert purge.verdict(site_id, entry, {"tags": {"site_id": "s2"}}, True, set())[::2] == ("held", True)
    assert purge.verdict(site_id, {**entry, "destination_site_id": "s2"}, row, True, set())[::2] == ("held", True)
    assert purge.verdict(site_id, {**entry, "destination_site_id": "s2"}, row, True, set(), "delete")[0] == "pending"
    assert purge.verdict(site_id, entry, row, True, set(), "keep")[0] == "kept"
    assert purge.verdict(site_id, entry, row, True, {"s2"}, "delete")[0] == "kept_shared"              # the owner's tap never beats this


def test_12b_a_first_generation_file_on_the_server_disk(app):
    folder = purge.UPLOAD_DIR / held["cid"]
    folder.mkdir(parents=True, exist_ok=True)
    name = f"test-p13-{TAG}.png"
    (folder / name).write_bytes(picture())
    row = {"company_id": held["cid"], "filename": name}
    assert purge.places_of(row, None) == [("Server disk: file", "disk", str(folder / name))]
    assert run(purge.erase_at("disk", str(folder / name))) == "deleted" and not (folder / name).exists()
    assert run(purge.erase_at("disk", str(folder / name))) == "missing"


def test_12c_an_entry_without_its_own_site_follows_its_parent():
    """Read only, on whatever loan drawdown without a site the preview data holds."""
    from documents.service import MODULES
    cfg = MODULES["loan_disbursements_v2"]

    async def read():
        async for child in raw_db.loan_disbursements_v2.find({"site_id": {"$in": [None, ""]}}, {"_id": 0, "id": 1, "company_id": 1, "loan_id": 1}):
            loan = await raw_db.loans_v2.find_one({"id": child["loan_id"], "company_id": child["company_id"]}, {"_id": 0, "site_id": 1})
            if loan and loan.get("site_id"):
                found = await purge.entries_of(cfg, child["company_id"], loan["site_id"], {"_id": 0, "id": 1, "site_id": 1, "loan_id": 1})
                other = await purge.entries_of(cfg, child["company_id"], "no-such-site", {"_id": 0, "id": 1})
                return child["id"] in found, await purge.owner_site(cfg, child["company_id"], found[child["id"]]) == loan["site_id"], other
        return None
    seen = run(read())
    assert seen == (True, True, {}), seen


def test_13_an_old_backup_does_not_bring_a_photo_back(app):
    assert {"photo_purge_register", "site_photo_plans", "photo_delete_switch"} <= KEPT_ON_RESTORE
    run(raw_db.uploaded_files.update_one({"id": held["a"]}, {"$unset": {"purged_at": "", "purged_how": ""}}))   # the file register of an older backup
    assert opens(app, held["a"]) == 410
    assert app("GET", f"/api/documents/entries/challans/{held['c1']}").json()["gone_count"] == 3
    run(purge.restamp(held["cid"]))
    assert file_row(held["a"])["purged_at"] == reg()[held["a"]]["done_at"]


def test_14_switch_off_stops_every_count(app):
    sid = held["site"]
    assert app("POST", f"/api/site-photos/{sid}/delete", json={"confirm_name": NAME}).status_code == 200
    off = app("POST", "/api/site-photos/switch", json={"on": False})
    assert off.status_code == 200 and off.json()["on"] is False
    assert plan()["mode"] == "kept" and plan()["stopped_reason"] == "switch_off" and events("photos_switch_stopped") >= 1
    assert app("POST", f"/api/site-photos/{sid}/delete", json={"confirm_name": NAME}).status_code == 409
    assert night(days(60)) == []
    status_door(app, False)
    assert site()["status"] == "active" and run(raw_db.photo_delete_switch.count_documents({"on": True})) == 0


def test_15_the_night_job_runs_with_every_switch_off_and_deletes_nothing():
    from routers import cron_jobs
    before = run(purge.register.count_documents({"status": {"$in": list(purge.GONE)}}))

    async def fire():
        await cron_jobs.start(purge.run_night, f"p13-{TAG}", "photo-night")
        await asyncio.gather(*list(cron_jobs._running))
        return await raw_db.cron_runs.find_one({"run_id": f"p13-{TAG}"})
    row = run(fire())
    assert row["job"] == "photo-night" and row["status"] == "succeeded"
    assert run(purge.register.count_documents({"status": {"$in": list(purge.GONE)}})) == before
