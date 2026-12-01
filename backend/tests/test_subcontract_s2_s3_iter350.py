"""Iteration 350: Subcontract S2 (Site Works <-> Work Programme sync) + S3 (thekas) - independent regression tests."""
import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL")).rstrip("/")
SW = f"{BASE_URL}/api/masters/site-works"
SC = f"{BASE_URL}/api/labour-register/subcontracts"
WP = f"{BASE_URL}/api/work-programme"
SITE_NAME = "TEST P13 Photo Site"
TODAY = date.today().isoformat()

made = {"works": [], "thekas": [], "stages": []}


def _login(phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {phone} {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    s = _login("9111107301")
    yield s
    # cleanup: thekas (soft delete with reason), then works, then WP stages we made
    for tid in made["thekas"]:
        s.post(f"{SC}/{tid}/delete", json={"reason": "TEST iter350 cleanup"}, timeout=60)
    for wid in made["works"]:
        s.delete(f"{SW}/{wid}", timeout=60)
    for sid in made["stages"]:
        s.delete(f"{WP}/stages/{sid}", timeout=60)


@pytest.fixture(scope="module")
def checker():
    return _login("9111107303")


@pytest.fixture(scope="module")
def site(owner):
    return next(s for s in owner.get(f"{SW}/sites", timeout=60).json()["sites"] if s["name"] == SITE_NAME)


@pytest.fixture(scope="module")
def contractors(owner):
    rows = owner.get(f"{BASE_URL}/api/labour-register/contractors", timeout=60).json()["contractors"]
    two = [c for c in rows if len(c["services"]) >= 2]
    assert len(two) >= 2
    return two


@pytest.fixture(scope="module")
def bag_unit(owner):
    return next(u for u in owner.get(f"{BASE_URL}/api/masters/units", timeout=60).json()["units"] if u["symbol"] == "bag")


def _tag():
    return uuid.uuid4().hex[:5].upper()


def _work(owner, site, label, **extra):
    r = owner.post(SW, json={"site_id": site["id"], "name": f"TEST i350 {_tag()} {label}", **extra}, timeout=60)
    assert r.status_code == 200, r.text
    w = r.json()["work"]
    made["works"].append(w["id"])
    return w


def _stage(owner, site, name):
    r = owner.post(f"{WP}/stages", params={"site_id": site["id"]}, json={"stage_name": name}, timeout=60)
    assert r.status_code == 200, r.text
    sid = r.json()["stage"]["id"]
    made["stages"].append(sid)
    return sid


def _plan(owner, site):
    r = owner.get(f"{SW}/wp-sync", params={"site_id": site["id"]}, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()


def _stages(owner, site):
    data = owner.get(f"{WP}/sites/{site['id']}/stages", timeout=60).json()
    return data if isinstance(data, list) else data.get("stages", [])


# ---------- S2 ----------
class TestS2Sync:
    def test_plan_shape_and_no_unstaged(self, owner, site):
        p = _plan(owner, site)
        assert set(p) >= {"from_wp", "to_wp"}
        assert all(r["name"].lower() != "unstaged" for r in p["from_wp"])
        for r in p["from_wp"] + p["to_wp"]:
            assert r["action"] in ("create", "link", "linked", "skip")
            if r["action"] == "skip":
                assert r.get("why")

    def test_same_name_link_and_rename_marker(self, owner, site):
        tag = _tag()
        name = f"TEST i350 {tag} Same"
        work = _work(owner, site, "x")
        # rename work so name matches stage
        r = owner.put(f"{SW}/{work['id']}", json={"name": name}, timeout=60)
        assert r.status_code == 200, r.text
        sid = _stage(owner, site, name.upper())
        p = _plan(owner, site)
        assert next(r for r in p["from_wp"] if r["id"] == sid)["action"] == "link"
        assert next(r for r in p["to_wp"] if r["id"] == work["id"])["action"] == "link"
        res = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [sid]}, timeout=60).json()
        assert res["linked"] == 1 and res["created"] == 0
        again = owner.post(f"{SW}/export-to-wp", json={"site_id": site["id"], "ids": [work["id"]]}, timeout=60).json()
        assert again["created"] == 0 and again["already"] == 1
        # rename stage in WP -> linked, name differs, nothing renamed
        owner.patch(f"{WP}/stages/{sid}", json={"stage_name": f"TEST i350 {tag} Renamed"}, timeout=60)
        w = next(x for x in owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if x["id"] == work["id"])
        assert w["name"] == name and w["wp_state"] == "renamed"
        p = _plan(owner, site)
        assert next(r for r in p["from_wp"] if r["id"] == sid)["action"] == "linked"

    def test_inactive_work_skipped(self, owner, site):
        work = _work(owner, site, "Inactive")
        owner.put(f"{SW}/{work['id']}", json={"status": "inactive"}, timeout=60)
        row = next(r for r in _plan(owner, site)["to_wp"] if r["id"] == work["id"])
        assert row["action"] == "skip"
        res = owner.post(f"{SW}/export-to-wp", json={"site_id": site["id"], "ids": [work["id"]]}, timeout=60).json()
        assert res["created"] == 0 and res["skipped"] == 1

    def test_export_unknown_ids_409_and_empty_ids_422(self, owner, site):
        r = owner.post(f"{SW}/export-to-wp", json={"site_id": site["id"], "ids": ["nope"]}, timeout=60)
        assert r.status_code == 409
        r = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": []}, timeout=60)
        assert r.status_code == 422

    def test_two_stages_same_name_import(self, owner, site):
        """Two WP stages with one name: importing both should give ONE work and not relink."""
        name = f"TEST i350 {_tag()} Dup"
        a, b = _stage(owner, site, name), _stage(owner, site, name)
        res = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [a, b]}, timeout=60).json()
        works = [w for w in owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["name"].lower() == name.lower()]
        for w in works:
            made["works"].append(w["id"])
        assert len(works) == 1
        assert res["created"] == 1, res
        assert works[0]["wp_stage_id"] == a

    def test_dup_stages_then_link_both(self, owner, site):
        """Work exists + two same-name stages: importing both. Records whether second relinks (link stolen)."""
        work = _work(owner, site, "DupLink")
        a, b = _stage(owner, site, work["name"]), _stage(owner, site, work["name"])
        res = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [a, b]}, timeout=60).json()
        w = next(x for x in owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if x["id"] == work["id"])
        print("dup link result", res, "linked to", "a" if w["wp_stage_id"] == a else "b")
        assert res["linked"] == 1, f"both same-name stages were linked one after another: {res}"

    def test_concurrent_export_no_duplicate_stage(self, owner, site):
        work = _work(owner, site, "Race")
        with ThreadPoolExecutor(4) as pool:
            codes = list(pool.map(lambda _: owner.post(f"{SW}/export-to-wp", json={"site_id": site["id"], "ids": [work["id"]]}, timeout=60).status_code, range(4)))
        stages = [s for s in _stages(owner, site) if s["stage_name"].lower() == work["name"].lower()]
        for s in stages:
            made["stages"].append(s["id"])
        assert len(stages) == 1, f"codes={codes} stages={len(stages)}"

    def test_checker_403(self, checker, site):
        assert checker.post(f"{SW}/export-to-wp", json={"site_id": site["id"], "ids": ["x"]}, timeout=60).status_code == 403
        assert checker.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": ["x"]}, timeout=60).status_code == 403


# ---------- S3 ----------
class TestS3Theka:
    def test_full_journey(self, owner, checker, site, contractors, bag_unit):
        c = contractors[0]
        s1, s2 = c["services"][0], c["services"][1]
        work = _work(owner, site, "Plaster", planned_qty=100, unit_id=bag_unit["id"])
        body = {"site_id": site["id"], "work_id": work["id"], "party_id": c["id"], "start_date": "2026-11-01", "over_plan": "block",
                "note": "TEST i350", "fixed": {"amount": 100000, "milestones": [{"name": "Khudai", "percent": 20}, {"name": "Raft", "percent": 50}]},
                "lines": [{"kind": "work", "item_id": s1["item_id"], "unit": "bag", "rate": 18.5},
                          {"kind": "attendance", "item_id": s2["item_id"], "rate": 600}]}
        r = owner.post(SC, json=body, timeout=60)
        assert r.status_code == 200, r.text
        t = r.json()["theka"]
        made["thekas"].append(t["id"])
        assert t["over_plan"] == "block" and t["lines"][1]["unit"] == "din"
        view = owner.get(f"{SC}/site/{site['id']}", timeout=60).json()
        assert view["can_manage"] and view["sees_money"]
        shown = next(x for x in view["thekas"] if x["id"] == t["id"])
        assert shown["worth"] == {"fixed": 100000.0, "by_plan": 1850.0, "total": 101850.0}, shown["worth"]
        assert "live_key" not in shown
        # validations
        assert owner.post(SC, json={**body, "fixed": {"amount": 1000, "milestones": [{"name": "A1", "percent": 60}, {"name": "B1", "percent": 50}]}}, timeout=60).status_code in (400, 409)
        assert owner.post(SC, json={**body, "start_date": "2026-13-45"}, timeout=60).status_code in (400, 409)
        assert owner.post(SC, json={**body, "over_plan": "xyz"}, timeout=60).status_code in (400, 409)
        # rate versions: future date keeps today's rate, same date replaces
        lid = t["lines"][0]["id"]
        future = (date.today() + timedelta(days=30)).isoformat()
        assert owner.put(f"{SC}/{t['id']}/lines/{lid}", json={"action": "rate", "rate": 20, "from_date": future, "reason": "TEST future"}, timeout=60).status_code == 200
        assert owner.put(f"{SC}/{t['id']}/lines/{lid}", json={"action": "rate", "rate": 21, "from_date": future, "reason": "TEST same date"}, timeout=60).status_code == 200
        assert owner.put(f"{SC}/{t['id']}/lines/{lid}", json={"action": "rate", "rate": 20.123, "from_date": future, "reason": "TEST bad"}, timeout=60).status_code == 400
        line = next(l for l in next(x for x in owner.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if x["id"] == t["id"])["lines"] if l["id"] == lid)
        assert line["rate_now"] == 18.5 and [v["rate"] for v in line["versions"]] == [18.5, 21]
        # today's rate change
        assert owner.put(f"{SC}/{t['id']}/lines/{lid}", json={"action": "rate", "rate": 19, "from_date": TODAY, "reason": "TEST today"}, timeout=60).status_code == 200
        shown = next(x for x in owner.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if x["id"] == t["id"])
        assert next(l for l in shown["lines"] if l["id"] == lid)["rate_now"] == 19
        assert shown["worth"]["by_plan"] == 1900.0
        # close / open line, duplicate line add
        assert owner.put(f"{SC}/{t['id']}/lines/{lid}", json={"action": "close", "reason": "TEST band"}, timeout=60).status_code == 200
        assert owner.post(f"{SC}/{t['id']}/lines", json={"kind": "work", "item_id": s1["item_id"], "unit": "bag", "rate": 5}, timeout=60).status_code == 200
        assert owner.put(f"{SC}/{t['id']}/lines/{lid}", json={"action": "open", "reason": "TEST chalu"}, timeout=60).status_code == 409
        dup = owner.post(f"{SC}/{t['id']}/lines", json={"kind": "attendance", "item_id": s2["item_id"], "rate": 5}, timeout=60)
        assert dup.status_code == 409
        # remove line needs reason
        assert owner.post(f"{SC}/{t['id']}/lines/{lid}/remove", json={"reason": "x"}, timeout=60).status_code == 400
        assert owner.post(f"{SC}/{t['id']}/lines/{lid}/remove", json={"reason": "TEST hatao"}, timeout=60).status_code == 200
        # edit with reason, no-change 400, status close/open
        assert owner.put(f"{SC}/{t['id']}", json={"note": "TEST i350 changed", "reason": ""}, timeout=60).status_code == 400
        assert owner.put(f"{SC}/{t['id']}", json={"note": "TEST i350 changed", "reason": "TEST note"}, timeout=60).status_code == 200
        assert owner.put(f"{SC}/{t['id']}", json={"note": "TEST i350 changed", "reason": "TEST note"}, timeout=60).status_code == 400
        assert owner.put(f"{SC}/{t['id']}", json={"status": "closed", "reason": "TEST band"}, timeout=60).status_code == 200
        assert owner.post(SC, json={**body, "lines": [], "fixed": None}, timeout=60).status_code == 409, "closed theka still blocks a 2nd"
        assert owner.put(f"{SC}/{t['id']}", json={"status": "active", "reason": "TEST chalu"}, timeout=60).status_code == 200
        hist = next(x for x in owner.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if x["id"] == t["id"])["history"]
        assert len(hist) >= 9 and any(h["reason"] == "TEST hatao" for h in hist)
        # checker cannot view / write
        assert checker.get(f"{SC}/site/{site['id']}", timeout=60).status_code == 403
        assert checker.get(SC, params={"party_id": c["id"]}, timeout=60).status_code == 403
        assert checker.post(f"{SC}/{t['id']}/lines", json={"kind": "attendance", "item_id": s2["item_id"], "rate": 5}, timeout=60).status_code == 403
        assert checker.post(f"{SC}/{t['id']}/delete", json={"reason": "TEST checker"}, timeout=60).status_code == 403
        # party view across sites
        pv = owner.get(SC, params={"party_id": c["id"]}, timeout=60).json()
        row = next(x for x in pv["thekas"] if x["id"] == t["id"])
        assert row["site_name"] == SITE_NAME and row["work_name"] == work["name"]
        # in-use + delete blocked
        assert work["id"] in owner.get(f"{SW}/in-use", params={"site_id": site["id"]}, timeout=60).json()["in_use"]
        assert owner.delete(f"{SW}/{work['id']}", timeout=60).status_code == 409
        # soft delete; then work deletable? new theka allowed
        assert owner.post(f"{SC}/{t['id']}/delete", json={"reason": "ab"}, timeout=60).status_code == 400
        assert owner.post(f"{SC}/{t['id']}/delete", json={"reason": "TEST i350 delete"}, timeout=60).status_code == 200
        made["thekas"].remove(t["id"])
        assert all(x["id"] != t["id"] for x in owner.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"])
        assert owner.put(f"{SC}/{t['id']}", json={"note": "x", "reason": "TEST after delete"}, timeout=60).status_code == 404
        assert work["id"] not in owner.get(f"{SW}/in-use", params={"site_id": site["id"]}, timeout=60).json()["in_use"]
        again = owner.post(SC, json={**body, "lines": []}, timeout=60)
        assert again.status_code == 200, again.text
        made["thekas"].append(again.json()["theka"]["id"])

    def test_two_contractors_and_race(self, owner, site, contractors):
        work = _work(owner, site, "Shared")
        a, b = contractors[0], contractors[1]
        mk = lambda c: owner.post(SC, json={"site_id": site["id"], "work_id": work["id"], "party_id": c["id"]}, timeout=60)
        with ThreadPoolExecutor(4) as pool:
            res = list(pool.map(lambda _: mk(a), range(4)))
        codes = [r.status_code for r in res]
        for r in res:
            if r.status_code == 200:
                made["thekas"].append(r.json()["theka"]["id"])
        assert codes.count(200) == 1 and all(x in (200, 409, 423) for x in codes), codes
        r = mk(b)
        assert r.status_code == 200
        made["thekas"].append(r.json()["theka"]["id"])
        rows = [t for t in owner.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if t["work_id"] == work["id"]]
        assert {t["party_id"] for t in rows} == {a["id"], b["id"]}

    def test_inactive_work_and_bad_service(self, owner, site, contractors):
        work = _work(owner, site, "Closed")
        owner.put(f"{SW}/{work['id']}", json={"status": "inactive"}, timeout=60)
        c = contractors[0]
        assert owner.post(SC, json={"site_id": site["id"], "work_id": work["id"], "party_id": c["id"]}, timeout=60).status_code == 409
        work2 = _work(owner, site, "BadSvc")
        other = contractors[1]["services"][0]["item_id"]
        if other in {s["item_id"] for s in c["services"]}:
            pytest.skip("services shared")
        r = owner.post(SC, json={"site_id": site["id"], "work_id": work2["id"], "party_id": c["id"], "lines": [{"kind": "attendance", "item_id": "nope", "rate": 10}]}, timeout=60)
        assert r.status_code == 400
        r = owner.post(SC, json={"site_id": site["id"], "work_id": work2["id"], "party_id": c["id"], "lines": [{"kind": "work", "item_id": c["services"][0]["item_id"], "unit": "sqft", "rate": 10}]}, timeout=60)
        assert r.status_code == 400
