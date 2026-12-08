# Entry photos & documents pipeline (/api/documents): status, list, chunked upload, dedupe, sniffing,
# thumb/original with ETag/304, permissions, cross-company, checked-lock removal. Cleans up everything it adds.
import hashlib
import io
import os
import sys

import pytest
from PIL import Image

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402

# 2026-12-08: it writes (uploads, backups, statements) into FU1750 / JO2026, which are read-only now; re-base to ST7301 / WA2606 before running.
pytestmark = pytest.mark.skip(reason="writes into read-only companies FU1750 / JO2026")

API = f"{BASE_URL}/api/documents"
FU_BILL = "617106be-fad0-44d8-acec-04723497606d"
CREATED = []  # (session, module, entity_id, file_id)


def png(w, h, noise=False):
    img = Image.frombytes("RGB", (w, h), os.urandom(w * h * 3)) if noise else Image.new("RGB", (w, h), (20, 120, 200))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def upload(s, module, eid, data, name, ctype, with_sha=True):
    body = {"file_name": name, "size": len(data), "content_type": ctype}
    if with_sha:
        body["sha256"] = hashlib.sha256(data).hexdigest()
    st = s.post(f"{API}/entries/{module}/{eid}/uploads", json=body)
    if st.status_code != 200:
        return st, None
    j = st.json()
    if j.get("duplicate"):
        return st, j
    cs = j["chunk_size"]
    for i in range(j["total_chunks"]):
        r = s.put(f"{API}/uploads/{j['upload_id']}/chunks/{i}", data=data[i * cs:(i + 1) * cs],
                  headers={"Content-Type": "application/octet-stream"})
        assert r.status_code == 200, r.text
    r = s.post(f"{API}/uploads/{j['upload_id']}/complete")
    return r, j


@pytest.fixture(scope="module")
def S():
    return {"fu": login_session("FU1750", "9017532522"), "ro": login_session("FU1750", "9017532604"),
            "jo": login_session("JO2026", "9000000201"), "acct": login_session("JO2026", "9000000202")}


@pytest.fixture(scope="module", autouse=True)
def cleanup(S):
    yield
    for sess, module, eid, fid in CREATED:
        r = sess.delete(f"{API}/entries/{module}/{eid}/files/{fid}")
        print("cleanup", module, eid, fid, r.status_code)


def jo_bills(s):
    j = s.get(f"{BASE_URL}/api/bills", params={"limit": 100}).json()
    return j.get("bills") or j.get("items") or []


def test_status(S):
    r = S["fu"].get(f"{API}/status")
    assert r.status_code == 200
    j = r.json()
    assert j["ready"] is True and j["driver"] in ("supabase", "emergent") and j["max_mb"] == 15 and j["per_entry"] == 30


def test_choose_picks_supabase_first(monkeypatch):
    import asyncio
    sys.path.insert(0, "/app/backend")
    from documents import drivers

    async def answers(_name):
        return True
    monkeypatch.setattr(drivers, "healthy", answers)
    monkeypatch.setattr(drivers, "supabase_config", lambda: ("https://x.supabase.co", "k"))
    assert asyncio.run(drivers.choose()) == "supabase"
    monkeypatch.setattr(drivers, "supabase_config", lambda: None)
    monkeypatch.setenv("EMERGENT_LLM_KEY", "x")
    assert asyncio.run(drivers.choose()) == "emergent"


def test_list_shape(S):
    r = S["fu"].get(f"{API}/entries/bills/{FU_BILL}")
    assert r.status_code == 200
    j = r.json()
    for k in ("files", "can_add", "can_remove", "locked", "lock_note", "storage"):
        assert k in j
    assert j["can_add"] and j["can_remove"] and j["locked"] is False


@pytest.mark.parametrize("module,path,key", [("challans", "challans", "challans"), ("payments", "payments", "payments")])
def test_list_other_modules(S, module, path, key):
    j = S["fu"].get(f"{BASE_URL}/api/{path}", params={"limit": 5}).json()
    rows = j if isinstance(j, list) else (j.get(key) or j.get("items") or [])
    if not rows:
        pytest.skip(f"no {module}")
    r = S["fu"].get(f"{API}/entries/{module}/{rows[0]['id']}")
    assert r.status_code == 200, r.text
    assert "files" in r.json()


def test_bad_module(S):
    assert S["fu"].get(f"{API}/entries/sites/{FU_BILL}").status_code == 400


def test_read_only_403(S):
    assert S["ro"].get(f"{API}/entries/bills/{FU_BILL}").status_code == 403


def test_upload_dedupe_view_etag_delete(S):
    s = S["fu"]
    data = png(1300, 700, noise=True)  # ~2.7MB -> multiple chunks
    r, st = upload(s, "bills", FU_BILL, data, "TEST_tester photo.png", "image/png")
    assert r.status_code == 200, r.text
    assert st["chunk_size"] == 524288 and st["total_chunks"] == -(-len(data) // 524288)
    f = r.json()["file"]
    CREATED.append((s, "bills", FU_BILL, f["id"]))
    assert r.json()["duplicate"] is False and f["kind"] == "photo" and f["has_thumb"]
    assert (f["width"], f["height"]) == (1300, 700) and f["sha256"] == hashlib.sha256(data).hexdigest()
    # idempotent complete
    r2 = s.post(f"{API}/uploads/{st['upload_id']}/complete")
    assert r2.status_code == 200 and r2.json()["file"]["id"] == f["id"]
    # duplicate at start
    d = s.post(f"{API}/entries/bills/{FU_BILL}/uploads", json={"file_name": "x.png", "size": len(data),
               "content_type": "image/png", "sha256": f["sha256"]})
    assert d.json().get("duplicate") is True and d.json()["file"]["id"] == f["id"]
    # duplicate detected at complete without sha
    r3, _ = upload(s, "bills", FU_BILL, data, "again.png", "image/png", with_sha=False)
    assert r3.status_code == 200 and r3.json()["duplicate"] is True
    # original bytes hash
    q = {"module": "bills", "entity_id": FU_BILL}
    o = s.get(f"{API}/files/{f['id']}/original", params=q)
    assert o.status_code == 200 and hashlib.sha256(o.content).hexdigest() == f["sha256"]
    etag = o.headers["ETag"]
    assert s.get(f"{API}/files/{f['id']}/original", params=q, headers={"If-None-Match": etag}).status_code == 304
    t = s.get(f"{API}/files/{f['id']}/thumb", params=q)
    assert t.status_code == 200 and t.headers["content-type"] == "image/webp" and t.content[8:12] == b"WEBP"
    assert s.get(f"{API}/files/{f['id']}/thumb", params=q, headers={"If-None-Match": t.headers["ETag"]}).status_code == 304
    dl = s.get(f"{API}/files/{f['id']}/original", params={**q, "download": "true"})
    assert dl.headers["content-disposition"].startswith("attachment")
    # read_only cannot fetch bytes
    assert S["ro"].get(f"{API}/files/{f['id']}/thumb", params=q).status_code == 403
    # cross-company: JO owner cannot see FU file
    assert S["jo"].get(f"{API}/files/{f['id']}/thumb", params=q).status_code == 404
    # delete -> gone
    rm = s.delete(f"{API}/entries/bills/{FU_BILL}/files/{f['id']}")
    assert rm.status_code == 200
    CREATED.pop()
    ids = [x.get("id") for x in s.get(f"{API}/entries/bills/{FU_BILL}").json()["files"]]
    assert f["id"] not in ids
    assert s.get(f"{API}/files/{f['id']}/original", params=q).status_code == 404


def test_reject_fake_jpg_and_bad_chunk_and_cancel(S):
    s = S["fu"]
    fake = b"MZ" + os.urandom(3000)
    r, _ = upload(s, "bills", FU_BILL, fake, "evil.jpg", "image/jpeg")
    assert r.status_code == 400
    bad = s.post(f"{API}/entries/bills/{FU_BILL}/uploads", json={"file_name": "a.exe", "size": 10, "content_type": "application/x-msdownload"})
    assert bad.status_code == 400
    big = s.post(f"{API}/entries/bills/{FU_BILL}/uploads", json={"file_name": "a.png", "size": 16 * 1024 * 1024, "content_type": "image/png"})
    assert big.status_code == 413
    st = s.post(f"{API}/entries/bills/{FU_BILL}/uploads", json={"file_name": "a.png", "size": 1000, "content_type": "image/png"}).json()
    assert s.put(f"{API}/uploads/{st['upload_id']}/chunks/0", data=b"x" * 999,
                 headers={"Content-Type": "application/octet-stream"}).status_code == 400
    assert s.put(f"{API}/uploads/{st['upload_id']}/chunks/5", data=b"x" * 1000,
                 headers={"Content-Type": "application/octet-stream"}).status_code == 400
    assert s.post(f"{API}/uploads/{st['upload_id']}/complete").status_code == 400  # missing parts
    assert s.delete(f"{API}/uploads/{st['upload_id']}").status_code == 200
    # another user cannot touch my upload session
    assert S["jo"].delete(f"{API}/uploads/{st['upload_id']}").status_code == 404
    # sha mismatch
    data = png(50, 50)
    st2 = s.post(f"{API}/entries/bills/{FU_BILL}/uploads", json={"file_name": "a.png", "size": len(data),
                 "content_type": "image/png", "sha256": "0" * 64}).json()
    s.put(f"{API}/uploads/{st2['upload_id']}/chunks/0", data=data, headers={"Content-Type": "application/octet-stream"})
    assert s.post(f"{API}/uploads/{st2['upload_id']}/complete").status_code == 400
    s.delete(f"{API}/uploads/{st2['upload_id']}")


def test_cross_company_list(S):
    checked = next((b for b in jo_bills(S["jo"]) if b.get("checked_status") == "checked"), None)
    assert checked
    assert S["fu"].get(f"{API}/entries/bills/{checked['id']}").status_code == 404


def test_checked_lock(S):
    checked = next(b for b in jo_bills(S["jo"]) if b.get("checked_status") == "checked")
    eid = checked["id"]
    pdf = b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj 2 0 obj<</Type/Pages/Kids[]/Count 0>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF" + os.urandom(8).hex().encode()
    r, _ = upload(S["acct"], "bills", eid, pdf, "TEST_lock.pdf", "application/pdf")
    assert r.status_code == 200, r.text
    f = r.json()["file"]
    CREATED.append((S["jo"], "bills", eid, f["id"]))
    assert f["kind"] == "pdf" and f["has_thumb"] is False
    lst = S["acct"].get(f"{API}/entries/bills/{eid}").json()
    assert lst["locked"] is True and lst["can_remove"] is False and lst["lock_note"] and lst["can_add"] is True
    d = S["acct"].delete(f"{API}/entries/bills/{eid}/files/{f['id']}")
    assert d.status_code == 403 and "Only the owner" in d.json()["detail"]
    own = S["jo"].get(f"{API}/entries/bills/{eid}").json()
    assert own["locked"] is False and own["can_remove"] is True
    assert S["jo"].delete(f"{API}/entries/bills/{eid}/files/{f['id']}").status_code == 200
    CREATED.pop()


def test_unchecked_accountant_can_remove(S):
    b = next((b for b in jo_bills(S["jo"]) if b.get("checked_status") != "checked"), None)
    if not b:
        pytest.skip("no unchecked JO2026 bill")
    r, _ = upload(S["acct"], "bills", b["id"], png(64, 64, noise=True), "TEST_unchecked.png", "image/png")
    assert r.status_code == 200, r.text
    f = r.json()["file"]
    CREATED.append((S["jo"], "bills", b["id"], f["id"]))
    assert S["acct"].delete(f"{API}/entries/bills/{b['id']}/files/{f['id']}").status_code == 200
    CREATED.pop()
