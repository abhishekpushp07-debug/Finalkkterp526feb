"""Iteration 351: Subcontract S2 (Site Works <-> Work Programme sync) + S3 (thekas) - independent regression tests."""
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
from datetime import datetime, timezone
TODAY = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date().isoformat()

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
        s.post(f"{SC}/{tid}/delete", json={"reason": "TEST iter351 cleanup"}, timeout=60)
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
    r = owner.post(SW, json={"site_id": site["id"], "name": f"TEST i351 {_tag()} {label}", **extra}, timeout=60)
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
        name = f"TEST i351 {tag} Same"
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
        owner.patch(f"{WP}/stages/{sid}", json={"stage_name": f"TEST i351 {tag} Renamed"}, timeout=60)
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
        name = f"TEST i351 {_tag()} Dup"
        a, b = _stage(owner, site, name), _stage(owner, site, name)
        res = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [a, b]}, timeout=60).json()
        works = [w for w in owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["name"].lower() == name.lower()]
        for w in works:
            made["works"].append(w["id"])
        assert len(works) == 1
        assert res["created"] == 1, res
        assert works[0]["wp_stage_id"] == a

    def test_dup_stages_then_link_both(self, owner, site):
        """Work exists + two same-name stages: plan = first link, second skip (why); import links once, never relinks."""
        work = _work(owner, site, "DupLink")
        a, b = _stage(owner, site, work["name"]), _stage(owner, site, work["name"])
        p = _plan(owner, site)
        ra, rb = (next(r for r in p["from_wp"] if r["id"] == x) for x in (a, b))
        assert ra["action"] == "link" and ra["with_id"] == work["id"], ra
        assert rb["action"] == "skip" and rb.get("why"), rb
        res = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [a, b]}, timeout=60).json()
        assert res["linked"] == 1 and res["skipped"] == 1 and res["created"] == 0, res
        w = next(x for x in owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if x["id"] == work["id"])
        assert w["wp_stage_id"] == a
        # importing stage b again (alone) must not steal the link
        res = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [b]}, timeout=60).json()
        assert res["linked"] == 0 and res["skipped"] == 1, res
        w = next(x for x in owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if x["id"] == work["id"])
        assert w["wp_stage_id"] == a
        p = _plan(owner, site)
        assert next(r for r in p["from_wp"] if r["id"] == a)["action"] == "linked"
        assert next(r for r in p["from_wp"] if r["id"] == b)["action"] == "skip"

    def test_dup_stages_no_work_plan(self, owner, site):
        name = f"TEST i351 {_tag()} DupPlan"
        a, b = _stage(owner, site, name), _stage(owner, site, name)
        p = _plan(owner, site)
        assert next(r for r in p["from_wp"] if r["id"] == a)["action"] == "create"
        rb = next(r for r in p["from_wp"] if r["id"] == b)
        assert rb["action"] == "skip" and rb.get("why"), rb
        # only b chosen -> nothing created (owner must tick the first)
        res = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [b]}, timeout=60).json()
        works = [w for w in owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["name"].lower() == name.lower()]
        for w in works:
            made["works"].append(w["id"])
        print("only-b import", res, len(works))
        assert res["created"] == 0 and res["skipped"] == 1 and not works

    def test_export_stage_claimed_once(self, owner, site):
        """Stage S linked to work W1 (renamed); work W2 named like S -> W2 export row is skip, export makes no 2nd stage."""
        tag = _tag()
        name = f"TEST i351 {tag} Claim"
        sid = _stage(owner, site, name)
        res = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [sid]}, timeout=60).json()
        assert res["created"] == 1, res
        w1 = next(w for w in owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["name"].lower() == name.lower())
        made["works"].append(w1["id"])
        assert owner.put(f"{SW}/{w1['id']}", json={"name": f"TEST i351 {tag} Claim Old"}, timeout=60).status_code == 200
        w2 = _work(owner, site, "tmp")
        assert owner.put(f"{SW}/{w2['id']}", json={"name": name}, timeout=60).status_code == 200
        p = _plan(owner, site)
        row = next(r for r in p["to_wp"] if r["id"] == w2["id"])
        assert row["action"] == "skip" and row.get("why"), row
        assert next(r for r in p["from_wp"] if r["id"] == sid)["action"] == "linked"
        res = owner.post(f"{SW}/export-to-wp", json={"site_id": site["id"], "ids": [w2["id"]]}, timeout=60).json()
        assert res["created"] == 0 and res.get("linked", 0) == 0, res
        w2now = next(w for w in owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["id"] == w2["id"])
        assert not w2now.get("wp_stage_id")
        assert len([s for s in _stages(owner, site) if s["stage_name"].lower() == name.lower()]) == 1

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
                "note": "TEST i351", "fixed": {"amount": 100000, "milestones": [{"name": "Khudai", "percent": 20}, {"name": "Raft", "percent": 50}]},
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
        assert owner.put(f"{SC}/{t['id']}", json={"note": "TEST i351 changed", "reason": ""}, timeout=60).status_code == 400
        assert owner.put(f"{SC}/{t['id']}", json={"note": "TEST i351 changed", "reason": "TEST note"}, timeout=60).status_code == 200
        assert owner.put(f"{SC}/{t['id']}", json={"note": "TEST i351 changed", "reason": "TEST note"}, timeout=60).status_code == 400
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
        assert owner.post(f"{SC}/{t['id']}/delete", json={"reason": "TEST i351 delete"}, timeout=60).status_code == 200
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


# ---------- iter351 retest of iter350 fixes ----------
class TestS3Fixes:
    def _mk(self, owner, site, c, work, **extra):
        r = owner.post(SC, json={"site_id": site["id"], "work_id": work["id"], "party_id": c["id"], **extra}, timeout=60)
        assert r.status_code == 200, r.text
        made["thekas"].append(r.json()["theka"]["id"])
        return r.json()["theka"]

    def test_line_close_open_messages(self, owner, site, contractors):
        c = contractors[0]
        work = _work(owner, site, "Msg")
        t = self._mk(owner, site, c, work, lines=[{"kind": "attendance", "item_id": c["services"][0]["item_id"], "rate": 500}])
        lid = t["lines"][0]["id"]
        r = owner.put(f"{SC}/{t['id']}/lines/{lid}", json={"action": "close", "reason": "TEST band"}, timeout=60)
        assert r.status_code == 200 and r.json()["message"] == "Rate band ho gaya", r.text
        r = owner.put(f"{SC}/{t['id']}/lines/{lid}", json={"action": "open", "reason": "TEST chalu"}, timeout=60)
        assert r.status_code == 200 and r.json()["message"] == "Rate chalu ho gaya", r.text
        r = owner.put(f"{SC}/{t['id']}/lines/{lid}", json={"action": "rate", "rate": 550, "from_date": TODAY, "reason": "TEST rate"}, timeout=60)
        assert r.status_code == 200 and "Rate badal gaya" in r.json()["message"]

    def test_fixed_decimals(self, owner, site, contractors):
        c = contractors[0]
        work = _work(owner, site, "Dec")
        r = owner.post(SC, json={"site_id": site["id"], "work_id": work["id"], "party_id": c["id"], "fixed": {"amount": 100.555}}, timeout=60)
        assert r.status_code == 400, r.text
        t = self._mk(owner, site, c, work, fixed={"amount": 100.55})
        assert t["fixed"]["amount"] == 100.55
        r = owner.put(f"{SC}/{t['id']}", json={"fixed": {"amount": 2000.999}, "reason": "TEST dec"}, timeout=60)
        assert r.status_code == 400, r.text
        r = owner.put(f"{SC}/{t['id']}", json={"fixed": {"amount": 1234567.89}, "reason": "TEST dec ok"}, timeout=60)
        assert r.status_code == 200 and r.json()["theka"]["fixed"]["amount"] == 1234567.89, r.text

    def test_worth_without_plan(self, owner, site, contractors, bag_unit):
        c = contractors[0]
        work = _work(owner, site, "NoPlan")
        t = self._mk(owner, site, c, work, fixed={"amount": 5000},
                     lines=[{"kind": "work", "item_id": c["services"][0]["item_id"], "unit": "bag", "rate": 18.5}])
        shown = next(x for x in owner.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if x["id"] == t["id"])
        assert shown["worth"]["by_plan"] == 0 and shown["worth"]["fixed"] == 5000.0

    def test_start_date_moves_following_lines(self, owner, site, contractors):
        c = contractors[0]
        s1, s2 = c["services"][0]["item_id"], c["services"][1]["item_id"]
        work = _work(owner, site, "Start")
        t = self._mk(owner, site, c, work, start_date="2026-11-01",
                     lines=[{"kind": "attendance", "item_id": s1, "rate": 600},
                            {"kind": "attendance", "item_id": s2, "rate": 700, "from_date": "2026-11-05"}])
        follow, own = t["lines"][0]["id"], t["lines"][1]["id"]
        assert t["lines"][0]["versions"][0]["from_date"] == "2026-11-01"

        def lines():
            th = next(x for x in owner.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if x["id"] == t["id"])
            return {l["id"]: l for l in th["lines"]}, th

        r = owner.put(f"{SC}/{t['id']}", json={"start_date": "2026-10-15", "reason": "TEST start earlier"}, timeout=60)
        assert r.status_code == 200, r.text
        ls, th = lines()
        assert th["start_date"] == "2026-10-15"
        assert ls[follow]["versions"][0]["from_date"] == "2026-10-15"
        assert ls[own]["versions"][0]["from_date"] == "2026-11-05"
        assert owner.put(f"{SC}/{t['id']}/lines/{follow}", json={"action": "rate", "rate": 650, "from_date": "2026-11-20", "reason": "TEST v2"}, timeout=60).status_code == 200
        for bad in ("2026-11-25", "2026-11-20"):
            r = owner.put(f"{SC}/{t['id']}", json={"start_date": bad, "reason": "TEST start late"}, timeout=60)
            assert r.status_code == 409, (bad, r.text)
        ls, th = lines()
        assert th["start_date"] == "2026-10-15" and ls[follow]["versions"][0]["from_date"] == "2026-10-15"
        r = owner.put(f"{SC}/{t['id']}", json={"start_date": "2026-11-10", "reason": "TEST start later ok"}, timeout=60)
        assert r.status_code == 200, r.text
        ls, _ = lines()
        assert [v["from_date"] for v in ls[follow]["versions"]] == ["2026-11-10", "2026-11-20"]
        assert ls[own]["versions"][0]["from_date"] == "2026-11-05"

    def test_no_start_then_set_start(self, owner, site, contractors):
        c = contractors[0]
        work = _work(owner, site, "NoStart")
        t = self._mk(owner, site, c, work, lines=[{"kind": "attendance", "item_id": c["services"][0]["item_id"], "rate": 600}])
        assert t["lines"][0]["versions"][0]["from_date"] == TODAY
        r = owner.put(f"{SC}/{t['id']}", json={"start_date": "2026-11-01", "reason": "TEST set start"}, timeout=60)
        assert r.status_code == 200, r.text
        assert r.json()["theka"]["lines"][0]["versions"][0]["from_date"] == "2026-11-01"
        r = owner.post(f"{SC}/{t['id']}/lines", json={"kind": "attendance", "item_id": c["services"][1]["item_id"], "rate": 300}, timeout=60)
        assert r.status_code == 200
        new = r.json()["theka"]["lines"][-1]
        assert new["versions"][0]["from_date"] == "2026-11-01"
        r = owner.put(f"{SC}/{t['id']}", json={"start_date": "2026-10-20", "reason": "TEST move start"}, timeout=60)
        assert r.status_code == 200
        assert {l["versions"][0]["from_date"] for l in r.json()["theka"]["lines"]} == {"2026-10-20"}
        hist = r.json()["theka"]["history"]
        assert hist[-1]["reason"] == "TEST move start" and "start_date" in hist[-1]["changes"]
