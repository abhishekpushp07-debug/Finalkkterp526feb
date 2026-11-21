"""Iteration 240: Employee Tracking 'Usne kya edit kiya' + 'photo lagayi/hatayi' (GET /activity, counts in /daily /summary /me).
Throwaway company NI0901 only. One photo is attached by S9 Data Entry to his own challan and removed again."""
import hashlib
import io
import random
from datetime import datetime, timezone, timedelta

import pytest
from PIL import Image

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api/employee-tracking"
IST = timezone(timedelta(hours=5, minutes=30))
TODAY = datetime.now(IST).date().isoformat()
DAY = "2026-11-21"
DE, CHECKER, STORE, INCHARGE = ("d17817a6-5ada-4097-acd9-a3901bb0c2da", "91a7d70a-268d-4af4-9664-9716b5a20c09",
                                "b193a87f-a3a7-4bfa-8de6-91661d3e5640", "ceb221d3-5705-4b9e-985e-12d042d643a7")
STATE = {}


@pytest.fixture(scope="module")
def owner():
    return login_session("NI0901", "9111100901")


@pytest.fixture(scope="module")
def data_entry():
    return login_session("NI0901", "9111100902")


def _daily(s, day=DAY):
    r = s.get(f"{API}/daily", params={"day": day}, timeout=90)
    assert r.status_code == 200, r.text
    return r.json()


def _by_user(rows):
    return {r["user_id"]: r for r in rows}


# --- counts on the daily report
class TestDailyCounts:
    def test_daily_version_and_counts(self, owner):
        j = _daily(owner)
        assert j["version"] == 3
        rows = _by_user(j["employees"])
        assert rows[DE]["edits"] >= 1
        assert rows[STORE]["edits"] >= 2
        assert rows[INCHARGE]["edits"] == 0   # only dashboard widget settings that day: not entries (v3)
        assert rows[CHECKER]["edits"] == 0 and rows[CHECKER]["checks"] >= 1
        t = j["totals"]
        assert t["edits"] == sum(r["edits"] for r in j["employees"])
        assert t["photos"] == sum(r["photos"] for r in j["employees"])

    def test_past_day_rebuilt_version3(self, owner):
        j = _daily(owner, "2026-11-20")
        assert j["version"] == 3 and j["live"] is False
        assert all("edits" in r and "photos" in r for r in j["employees"])


# --- activity endpoint content and permissions
class TestActivity:
    def test_owner_sees_data_entry_challan(self, owner):
        r = owner.get(f"{API}/activity", params={"user_id": DE, "day": DAY}, timeout=60)
        assert r.status_code == 200
        edits = r.json()["edits"]
        ch = [e for e in edits if e["module"] == "challans" and e["action"] == "created"]
        assert ch, edits
        assert ch[0]["number"] and ch[0]["record_id"]
        assert "stock_transactions" in ch[0]["also"]

    def test_checker_no_edits(self, owner):
        r = owner.get(f"{API}/activity", params={"user_id": CHECKER, "day": DAY}, timeout=60)
        assert r.status_code == 200 and r.json()["edits"] == []

    def test_bad_day_400(self, owner):
        r = owner.get(f"{API}/activity", params={"user_id": DE, "day": "21-11-2026"}, timeout=30)
        assert r.status_code == 400

    def test_employee_own_200_other_403(self, data_entry):
        own = data_entry.get(f"{API}/activity", params={"user_id": DE, "day": DAY}, timeout=60)
        assert own.status_code == 200 and len(own.json()["edits"]) >= 1
        other = data_entry.get(f"{API}/activity", params={"user_id": STORE, "day": DAY}, timeout=60)
        assert other.status_code == 403

    def test_cross_company_no_data(self):
        jo = login_session("JO2026", "9000000201")
        r = jo.get(f"{API}/activity", params={"user_id": DE, "day": DAY}, timeout=60)
        assert r.status_code in (200, 403, 404)
        if r.status_code == 200:
            assert r.json()["edits"] == [] and r.json()["photos"] == []

    def test_summary_includes_edits_photos(self, owner):
        r = owner.get(f"{API}/summary", params={"date_from": "2026-11-15", "date_to": DAY}, timeout=90)
        assert r.status_code == 200
        j = r.json()
        assert "edits" in j["totals"] and "photos" in j["totals"]
        de = _by_user(j["employees"])[DE]
        assert de["edits"] == sum(d["edits"] for d in de["days"]) and de["edits"] >= 1
        assert j["totals"]["edits"] == sum(e["edits"] for e in j["employees"])

    def test_me_includes_edits(self, data_entry):
        r = data_entry.get(f"{API}/me", params={"date_from": "2026-11-15", "date_to": DAY}, timeout=60)
        assert r.status_code == 200
        emp = r.json()["employee"]
        assert emp and emp["edits"] >= 1 and "photos" in emp


def _jpeg():
    rnd = random.Random(240)
    img = Image.new("RGB", (64, 64))
    img.putdata([(rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)) for _ in range(64 * 64)])
    out = io.BytesIO()
    img.save(out, "JPEG", quality=80)
    return out.getvalue()


# --- photo add / remove by the employee shows up for the owner (links only, no bytes)
class TestPhotos:
    def test_photo_add_remove_counted(self, owner, data_entry):
        before_daily = _by_user(_daily(owner, TODAY)["employees"])[DE]
        acts = owner.get(f"{API}/activity", params={"user_id": DE, "day": DAY}, timeout=60).json()["edits"]
        challan_id = next(e["record_id"] for e in acts if e["module"] == "challans")
        data = _jpeg()
        r = data_entry.post(f"{BASE_URL}/api/documents/entries/challans/{challan_id}/uploads",
                            json={"file_name": "TEST_iter240.jpg", "size": len(data), "content_type": "image/jpeg",
                                  "sha256": hashlib.sha256(data).hexdigest()}, timeout=60)
        assert r.status_code == 200, r.text
        body = r.json()
        if not body.get("duplicate"):
            for i in range(body["total_chunks"]):
                part = data[i * body["chunk_size"]:(i + 1) * body["chunk_size"]]
                c = data_entry.put(f"{BASE_URL}/api/documents/uploads/{body['upload_id']}/chunks/{i}", data=part,
                                   headers={"Content-Type": "application/octet-stream"}, timeout=60)
                assert c.status_code == 200, c.text
            body = data_entry.post(f"{BASE_URL}/api/documents/uploads/{body['upload_id']}/complete", json={}, timeout=90).json()
        print("upload complete:", {k: v for k, v in body.items() if k != "file"}, body.get("file", {}).get("id"))
        file_id = (body.get("file") or {}).get("id") or body.get("file_id") or body.get("id")
        assert file_id, body
        STATE["file"] = (challan_id, file_id)
        d = data_entry.delete(f"{BASE_URL}/api/documents/entries/challans/{challan_id}/files/{file_id}", timeout=60)
        print("delete", d.status_code, d.text[:200])
        removed = d.status_code == 200
        after_daily = _by_user(_daily(owner, TODAY)["employees"])[DE]
        assert after_daily["photos"] == before_daily["photos"] + (2 if removed else 1)
        assert after_daily["edits"] == before_daily["edits"], "attaching a photo must not count as an edit"
        photos = owner.get(f"{API}/activity", params={"user_id": DE, "day": TODAY}, timeout=60).json()["photos"]
        mine = [p for p in photos if p["file_id"] == file_id]
        assert {p["action"] for p in mine} == ({"added", "removed"} if removed else {"added"})
        for p in mine:
            assert p["file_name"] == "TEST_iter240.jpg" and p["module"] == "challans" and p["entity_id"] == challan_id
            assert p["number"], p
            assert not any(k in p for k in ("data", "thumb", "url", "content", "bytes"))
        if not removed:   # checked entry: only the owner may remove; clean up the test photo
            owner.delete(f"{BASE_URL}/api/documents/entries/challans/{challan_id}/files/{file_id}", timeout=60)
