"""Phase 3 photo pipeline check on the throwaway company ST7301 (preview only).

For every entry type that has a record: chunked upload -> list -> thumb/original fingerprint -> duplicate -> remove.
Plus: storage status, cross-company 404, bad type 400. Run: python3 tests/phase3/photo_pipeline.py"""
import hashlib
import io
import os
import random
import sys

from dotenv import dotenv_values
from PIL import Image
from pymongo import MongoClient

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from documents.service import MODULES  # noqa: E402

env = dotenv_values("/app/backend/.env")
DB = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
ST = DB.companies.find_one({"code": "ST7301"})["id"]
results = []


def check(name, ok, info=""):
    results.append((name, bool(ok)))
    print(("PASS" if ok else "FAIL"), name, info)


def photo(seed):
    rnd = random.Random(seed)
    img = Image.new("RGB", (1400, 1000))
    img.putdata([(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)) for _ in range(1400 * 1000)])
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    return out.getvalue()


def upload(s, module, entity_id, data, name="proof.jpg"):
    sha = hashlib.sha256(data).hexdigest()
    r = s.post(f"{BASE_URL}/api/documents/entries/{module}/{entity_id}/uploads",
               json={"file_name": name, "size": len(data), "content_type": "image/jpeg", "sha256": sha})
    if r.status_code != 200:
        return r
    body = r.json()
    if body.get("duplicate"):
        return body
    size = body["chunk_size"]
    for i in range(body["total_chunks"]):
        part = data[i * size:(i + 1) * size]
        c = s.put(f"{BASE_URL}/api/documents/uploads/{body['upload_id']}/chunks/{i}", data=part,
                  headers={"Content-Type": "application/octet-stream"})
        assert c.status_code == 200, c.text
    return s.post(f"{BASE_URL}/api/documents/uploads/{body['upload_id']}/complete", json={}).json()


def main():
    owner = login_session("ST7301", "9111107301")
    status = owner.get(f"{BASE_URL}/api/documents/status").json()
    check("storage ready", status.get("ready"), f"driver={status.get('driver')} preferred={status.get('preferred')} fallback={status.get('fallback')}")
    data = photo(7)
    sha = hashlib.sha256(data).hexdigest()
    tried = 0
    for module, cfg in MODULES.items():
        row = DB[cfg["collection"]].find_one({"company_id": ST, "is_deleted": {"$ne": True}}, {"_id": 0, "id": 1})
        if not row:
            continue
        tried += 1
        eid = row["id"]
        before = owner.get(f"{BASE_URL}/api/documents/entries/{module}/{eid}")
        if before.status_code != 200:
            check(f"{module} list", False, before.text[:200])
            continue
        if not before.json()["can_add"]:
            check(f"{module} can_add", False, str(before.json().get("site_note")))
            continue
        result = upload(owner, module, eid, data)
        ok = isinstance(result, dict) and result.get("file", {}).get("sha256") == sha
        check(f"{module} upload", ok, "" if ok else str(getattr(result, "text", result))[:200])
        if not ok:
            continue
        fid = result["file"]["id"]
        listed = owner.get(f"{BASE_URL}/api/documents/entries/{module}/{eid}").json()
        check(f"{module} listed", any(f["id"] == fid for f in listed["files"]))
        original = owner.get(f"{BASE_URL}/api/documents/files/{fid}/original", params={"module": module, "entity_id": eid})
        check(f"{module} original fingerprint", hashlib.sha256(original.content).hexdigest() == sha)
        thumb = owner.get(f"{BASE_URL}/api/documents/files/{fid}/thumb", params={"module": module, "entity_id": eid})
        check(f"{module} thumb webp", thumb.status_code == 200 and thumb.content[8:12] == b"WEBP")
        again = upload(owner, module, eid, data)
        check(f"{module} duplicate", isinstance(again, dict) and again.get("duplicate"))
        meta = DB.uploaded_files.find_one({"id": fid}, {"_id": 0, "tags": 1, "driver": 1})
        check(f"{module} tagged", meta and meta["tags"].get("entry_date") is not None and meta["driver"] == status.get("driver"), str(meta))
        gone = owner.delete(f"{BASE_URL}/api/documents/entries/{module}/{eid}/files/{fid}")
        check(f"{module} remove", gone.status_code == 200)
        after = owner.get(f"{BASE_URL}/api/documents/entries/{module}/{eid}").json()
        check(f"{module} count back", after["count"] == before.json()["count"])
    check("modules exercised", tried >= 5, str(tried))
    # Other company can never see ST7301 entries.
    row = DB.bills.find_one({"company_id": ST}, {"_id": 0, "id": 1})
    other = login_session("JO2026", "9000000201")
    cross = other.get(f"{BASE_URL}/api/documents/entries/bills/{row['id']}")
    check("cross-company 404", cross.status_code == 404, str(cross.status_code))
    bad = owner.post(f"{BASE_URL}/api/documents/entries/bills/{row['id']}/uploads",
                     json={"file_name": "x.exe", "size": 10, "content_type": "application/x-msdownload"})
    check("bad type 400", bad.status_code == 400, str(bad.status_code))
    unknown = owner.get(f"{BASE_URL}/api/documents/entries/users/{row['id']}")
    check("unknown module 400", unknown.status_code == 400, str(unknown.status_code))
    passed = sum(ok for _, ok in results)
    print(f"RESULT {passed}/{len(results)}")
    return passed == len(results)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
