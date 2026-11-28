"""Pocket 12: the foundation of a real photo delete, tried on throwaway files only (company ST7301, in-process app).

1. Supabase: save -> read -> delete -> read again says "not there".
2. Built-in storage cannot delete: the file is written over with a small note and read back.
3. A delete that did not happen is never called "deleted"; "not there" is never guessed.
4. An old file of the built-in storage moves to Supabase only after its copy matched; it still opens; its entry is untouched;
   the old copy is not touched.
5. Only the owner; erase() is used on the test file only.
The one photo the tests put on a TEST bill is taken off again through the app at the end."""
import asyncio
import hashlib
import os
import pathlib
import sys
import uuid

import bson
import httpx
import pytest
from fastapi import HTTPException
from PIL import Image

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from documents import shelf  # noqa: E402
from documents.drivers import DRIVERS, MARKER, SupabaseDriver  # noqa: E402
from routers import documents as documents_router, storage_shelf  # noqa: E402
from tests.inprocess_loop import LOOP  # noqa: E402

BILL = "8e027d15-24d4-40e1-8293-e0fee119c125"   # ST7301 · Lock Test Site · BILL00023 (unchecked TEST bill)
FILES = f"/api/documents/entries/bills/{BILL}"
held = {}


def run(coro):
    return LOOP.run_until_complete(coro)


class Answer:
    def __init__(self, status, body=None):
        self.status_code, self.body = status, body

    def json(self):
        if not isinstance(self.body, (dict, list)):
            raise ValueError("not json")
        return self.body


@pytest.fixture(scope="module")
def app():
    async def heads(phone):
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        user = await raw_db.users.find_one({"company_id": cid, "phone": phone}, {"_id": 0})
        held["cid"] = cid
        return {"Authorization": "Bearer " + create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})}
    owner, checker = run(heads("9111107301")), run(heads("9111107303"))
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=300)
    yield lambda method, path, who="owner", **kw: run(client.request(method, path, headers=owner if who == "owner" else checker, **kw))
    run(client.aclose())


def photo():
    image = Image.frombytes("RGB", (96, 96), os.urandom(96 * 96 * 3))
    out = pathlib.Path(f"/tmp/p12-{uuid.uuid4()}.png")
    image.save(out, "PNG")
    data = out.read_bytes()
    out.unlink()
    return data


def bill():
    return run(raw_db.bills.find_one({"id": BILL}))


def row(file_id):
    return run(raw_db.uploaded_files.find_one({"id": file_id}))


def wait_for(app, kind):
    for _ in range(600):
        job = app("GET", "/api/storage/foundation").json()[kind]
        if job["status"] != "running":
            return job
        run(asyncio.sleep(0.5))
    raise AssertionError(f"{kind} did not finish")


def test_supabase_really_deletes():
    store, path, data = DRIVERS["supabase"], f"sitepe/_selftest/pytest-{uuid.uuid4()}.png", shelf.sample_file()
    run(store.put(path, data, "image/png"))
    assert run(store.get(path)) == data and run(store.gone(path)) is False
    assert run(store.erase(path)) == "deleted"
    assert run(store.gone(path)) is True
    with pytest.raises(HTTPException) as refused:
        run(store.get(path))
    assert refused.value.status_code == 404


def test_builtin_storage_can_only_be_blanked():
    store, path, data = DRIVERS["emergent"], "sitepe/_selftest/pytest-blank.png", shelf.sample_file()
    run(store.put(path, data, "image/png"))
    assert run(store.get(path)) == data and run(store.gone(path)) is False
    assert run(store.erase(path)) == "blanked"
    assert run(store.get(path)) == MARKER and run(store.gone(path)) is True


def test_a_delete_that_did_not_happen_is_never_called_deleted(monkeypatch):
    store, path, data = DRIVERS["supabase"], f"sitepe/_selftest/pytest-{uuid.uuid4()}.png", shelf.sample_file()
    run(store.put(path, data, "image/png"))
    real = SupabaseDriver._call

    async def deaf(self, method, target, **kw):
        return Answer(200, []) if method == "DELETE" else await real(self, method, target, **kw)
    monkeypatch.setattr(SupabaseDriver, "_call", deaf)
    with pytest.raises(HTTPException) as refused:
        run(store.erase(path))
    assert refused.value.status_code == 503 and "did not delete" in refused.value.detail
    result = run(shelf.prove_delete("supabase", path))
    assert result["result"] == "failed" and result["steps"][-1] == {"step": "stopped", "ok": False, "note": "Supabase did not delete the file"}
    monkeypatch.setattr(SupabaseDriver, "_call", real)
    assert run(store.get(path)) == data            # the file was there all along
    assert run(store.erase(path)) == "deleted"     # tidy up, for real


@pytest.mark.parametrize("answer,expected", [
    (Answer(206), False), (Answer(200), False),
    (Answer(400, {"statusCode": "404", "error": "not_found"}), True), (Answer(404, {"error": "not_found"}), True),
    (Answer(500, {}), None), (Answer(400, {"error": "InvalidKey"}), None), (Answer(400, "<html>"), None), (Answer(429, {}), None),
])
def test_not_there_is_never_guessed(monkeypatch, answer, expected):
    async def fixed(self, method, target, **kw):
        return answer
    monkeypatch.setattr(SupabaseDriver, "_call", fixed)
    if expected is None:
        with pytest.raises(HTTPException) as refused:
            run(DRIVERS["supabase"].gone("sitepe/_selftest/x.png"))
        assert refused.value.status_code == 503
    else:
        assert run(DRIVERS["supabase"].gone("sitepe/_selftest/x.png")) is expected


def test_a_second_save_of_the_same_file_is_not_an_error():
    """A run that stopped after the copy and before the switch must be able to carry on."""
    store, path, data = DRIVERS["supabase"], f"sitepe/_selftest/pytest-{uuid.uuid4()}.png", shelf.sample_file()
    assert run(store.put(path, data, "image/png")) == path
    assert run(store.put(path, data, "image/png")) == path
    with pytest.raises(HTTPException) as refused:      # a kind of file the bucket does not take is still an error
        run(store.put(path.replace(".png", ".txt"), b"hello", "text/plain"))
    assert refused.value.status_code == 503
    assert run(store.erase(path)) == "deleted"


def test_an_old_photo_is_put_in_the_builtin_storage(app, monkeypatch):
    """The app's own upload, with Supabase "not answering": the photo lands in the built-in storage, as old photos did."""
    async def builtin():
        return "emergent"
    monkeypatch.setattr(documents_router, "choose", builtin)
    held["attachments"] = len(bill().get("attachments") or [])
    data = held["data"] = photo()
    begun = app("POST", f"{FILES}/uploads", json={"file_name": "TEST p12 old photo.png", "size": len(data), "content_type": "image/png",
                                                  "sha256": hashlib.sha256(data).hexdigest()})
    assert begun.status_code == 200, begun.text
    up = begun.json()
    for index in range(up["total_chunks"]):
        part = data[index * up["chunk_size"]:(index + 1) * up["chunk_size"]]
        assert app("PUT", f"/api/documents/uploads/{up['upload_id']}/chunks/{index}", content=part).status_code == 200
    done = app("POST", f"/api/documents/uploads/{up['upload_id']}/complete")
    assert done.status_code == 200, done.text
    held["file"] = done.json()["file"]["id"]
    saved = row(held["file"])
    assert saved["driver"] == "emergent" and saved["size"] == len(data) and saved.get("thumb_path")
    assert app("GET", "/api/storage/foundation").json()["register"]["builtin_in_use"] >= 1


def test_a_copy_that_does_not_match_leaves_the_file_where_it_was(monkeypatch):
    before = row(held["file"])
    real = SupabaseDriver.get

    async def other(self, path):
        return b"not the same file"
    monkeypatch.setattr(SupabaseDriver, "get", other)
    assert run(shelf.move_one(before)) == ("The copy in Supabase does not match", 0)
    monkeypatch.setattr(SupabaseDriver, "get", real)
    assert row(held["file"]) == before


def test_a_file_that_differs_from_its_fingerprint_is_not_moved(monkeypatch):
    before = row(held["file"])
    store = DRIVERS["emergent"]

    async def damaged(path):
        return held["data"][:-1] + b"x"
    monkeypatch.setattr(store, "get", damaged)
    assert run(shelf.move_one(before)) == ("The stored file does not match its own fingerprint", 0)
    monkeypatch.undo()
    assert row(held["file"]) == before


def test_only_the_owner(app):
    assert app("GET", "/api/storage/foundation", who="checker").status_code == 403
    for kind in shelf.KINDS:
        assert app("POST", f"/api/storage/jobs/{kind}", who="checker").status_code == 403
    assert app("POST", "/api/storage/jobs/anything").status_code == 404
    assert row(held["file"])["driver"] == "emergent"


def test_without_supabase_nothing_moves(app, monkeypatch):
    monkeypatch.setattr(storage_shelf, "supabase_config", lambda: None)
    refused = app("POST", "/api/storage/jobs/move")
    assert refused.status_code == 409 and "Supabase juda nahi hai" in refused.json()["detail"]
    monkeypatch.setattr(shelf, "supabase_config", lambda: None)
    result = run(shelf.run_delete_test({"id": "pytest", "company_id": held["cid"]}))
    assert result["passed"] is False and result["results"][0]["result"] == "not_connected"
    assert row(held["file"])["driver"] == "emergent"


def test_the_old_photo_moves_and_still_opens(app):
    before, entry = row(held["file"]), bson.encode(bill())
    old_numbers = app("GET", "/api/storage/foundation").json()["register"]
    started = app("POST", "/api/storage/jobs/move")
    assert started.status_code == 200, started.text
    assert app("POST", "/api/storage/jobs/move").status_code == 409        # one run at a time
    job = wait_for(app, "move")
    assert job["status"] == "done" and job["equal"] is True, job
    assert job["left"] == {"files": 0, "bytes": 0} and job["kept"] == []
    assert job["moved"] == job["before"] and job["moved"]["files"] >= 1
    assert job["before"] == {"files": old_numbers["builtin_files"], "bytes": old_numbers["builtin_bytes"]}
    after, numbers = row(held["file"]), app("GET", "/api/storage/foundation").json()["register"]
    assert after["driver"] == "supabase" and after["storage_path"] == before["storage_path"] and after["sha256"] == before["sha256"]
    assert after["moved_from"]["driver"] == "emergent" and after["moved_from"]["path"] == before["storage_path"]
    assert {k: v for k, v in after.items() if k not in ("driver", "moved_from")} == {k: v for k, v in before.items() if k != "driver"}
    assert numbers["builtin_files"] == 0 and (numbers["files"], numbers["bytes"]) == (old_numbers["files"], old_numbers["bytes"])
    assert job["register_after"] == numbers
    opened = app("GET", f"/api/documents/files/{held['file']}/original", params={"module": "bills", "entity_id": BILL})
    assert opened.status_code == 200 and opened.content == held["data"]
    small = app("GET", f"/api/documents/files/{held['file']}/thumb", params={"module": "bills", "entity_id": BILL})
    assert small.status_code == 200 and small.headers["content-type"] == "image/webp"
    assert bson.encode(bill()) == entry                                          # the entry itself was not touched
    assert run(DRIVERS["emergent"].get(before["storage_path"])) == held["data"]  # the old copy was not touched
    again = app("POST", "/api/storage/jobs/move")
    assert again.status_code == 409 and "koi purani file nahi" in again.json()["detail"]


def test_the_delete_test_of_the_screen(app):
    assert app("POST", "/api/storage/jobs/delete_test").status_code == 200
    job = wait_for(app, "delete_test")
    assert job["status"] == "done" and job["passed"] is True, job
    cloud, builtin = job["results"]
    assert (cloud["storage"], cloud["result"]) == ("supabase", "deleted") and (builtin["storage"], builtin["result"]) == ("emergent", "blanked")
    for result in job["results"]:
        assert [(s["step"], s["ok"]) for s in result["steps"]] == [("save", True), ("read", True), ("delete", True), ("read_again", True)]
    assert run(DRIVERS["supabase"].gone(f"sitepe/{held['cid']}/_selftest/{job['id']}.png")) is True


def test_in_the_code_erase_is_used_in_three_files_only():
    """The delete test (pocket 12), the inactive-site photo delete (pocket 13, behind the company switch) and the 120-day archive
    (pocket 14: its throwaway test file, a copy taken back, and the working copy after the photo opens from the archive). Nothing else may delete."""
    calls = {}
    for path in pathlib.Path("/app/backend").rglob("*.py"):
        if "tests" in path.parts or "__pycache__" in path.parts:
            continue
        found = path.read_text().count(".erase(")
        if found:
            calls[str(path.relative_to("/app/backend"))] = found
    assert calls == {"documents/shelf.py": 1, "site_photo_purge.py": 1, "photo_archive.py": 5}
    source = pathlib.Path("/app/backend/documents/shelf.py").read_text()
    assert source.index("async def prove_delete") < source.index(".erase(") < source.index("async def run_delete_test")
    purge = pathlib.Path("/app/backend/site_photo_purge.py").read_text()
    assert purge.index("async def erase_at") < purge.index(".erase(") < purge.index("def places_of")
    assert purge.count("erase_at(") == 2 and purge.index("async def purge_row") < purge.rindex("erase_at(") < purge.index("async def run_site")
    assert purge.count("os.remove(") == 1 and purge.count("purge_row(") == 2      # one caller: the night run of one site


def test_the_test_photo_is_taken_off_again(app):
    removed = app("DELETE", f"{FILES}/files/{held['file']}")
    assert removed.status_code == 200, removed.text
    assert len(bill().get("attachments") or []) == held["attachments"]
    assert row(held["file"])["is_deleted"] is True
