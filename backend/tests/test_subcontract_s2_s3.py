"""Subcontract S2 + S3 (2026-12-03): Site Works <-> Work Programme copy (linked, no duplicate) and Labour Register > Subcontract thekas."""
import os
import uuid
from concurrent.futures import ThreadPoolExecutor

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE_URL:
    with open("/app/frontend/.env") as f:
        BASE_URL = next(line.split("=", 1)[1].strip() for line in f if line.startswith("REACT_APP_BACKEND_URL"))
SW = f"{BASE_URL}/api/masters/site-works"
SC = f"{BASE_URL}/api/labour-register/subcontracts"
WP = f"{BASE_URL}/api/work-programme"


def _login(phone):
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


@pytest.fixture(scope="module")
def owner():
    return _login("9111107301")


@pytest.fixture(scope="module")
def checker():
    return _login("9111107303")


@pytest.fixture(scope="module")
def site(owner):
    return next(s for s in owner.get(f"{SW}/sites", timeout=60).json()["sites"] if s["name"] == "TEST P13 Photo Site")


@pytest.fixture(scope="module")
def contractor(owner):
    rows = owner.get(f"{BASE_URL}/api/labour-register/contractors", timeout=60).json()["contractors"]
    return next(c for c in rows if len(c["services"]) >= 2)


def _plan(owner, site):
    r = owner.get(f"{SW}/wp-sync", params={"site_id": site["id"]}, timeout=60)
    assert r.status_code == 200, r.text
    return r.json()


def test_s2_copy_both_ways_linked_no_duplicate(owner, site):
    tag = uuid.uuid4().hex[:5].upper()
    stage = owner.post(f"{WP}/stages", params={"site_id": site["id"]}, json={"stage_name": f"TEST S2 {tag} Stage"}, timeout=60)
    assert stage.status_code == 200, stage.text
    stage_id = stage.json()["stage"]["id"]
    work = owner.post(SW, json={"site_id": site["id"], "name": f"TEST S2 {tag} Work"}, timeout=60).json()["work"]
    plan = _plan(owner, site)
    row = next(r for r in plan["from_wp"] if r["id"] == stage_id)
    assert row["action"] == "create"
    out = next(r for r in plan["to_wp"] if r["id"] == work["id"])
    assert out["action"] == "create"
    a = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [stage_id]}, timeout=60)
    b = owner.post(f"{SW}/export-to-wp", json={"site_id": site["id"], "ids": [work["id"]]}, timeout=60)
    assert a.status_code == 200 and a.json()["created"] == 1, a.text
    assert b.status_code == 200 and b.json()["created"] == 1, b.text
    again_a = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [stage_id]}, timeout=60).json()
    again_b = owner.post(f"{SW}/export-to-wp", json={"site_id": site["id"], "ids": [work["id"]]}, timeout=60).json()
    assert again_a["created"] == 0 and again_b["created"] == 0
    works = owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"]
    assert sum(w["name"].lower() == f"test s2 {tag.lower()} stage" for w in works) == 1
    stages = owner.get(f"{WP}/sites/{site['id']}/stages", timeout=60).json()
    names = [s["stage_name"].lower() for s in (stages if isinstance(stages, list) else stages.get("stages", []))]
    assert names.count(f"test s2 {tag.lower()} work") == 1
    plan = _plan(owner, site)
    assert next(r for r in plan["from_wp"] if r["id"] == stage_id)["action"] == "linked"
    assert next(r for r in plan["to_wp"] if r["id"] == work["id"])["action"] == "linked"


def test_s2_checker_cannot_copy(checker, site):
    r = checker.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": []}, timeout=60)
    assert r.status_code == 403


def _work(owner, site, label):
    return owner.post(SW, json={"site_id": site["id"], "name": f"TEST S3 {uuid.uuid4().hex[:5].upper()} {label}"}, timeout=60).json()["work"]


def test_s3_theka_journey(owner, checker, site, contractor):
    work = _work(owner, site, "Floor")
    s1, s2 = contractor["services"][0], contractor["services"][1]
    body = {"site_id": site["id"], "work_id": work["id"], "party_id": contractor["id"], "start_date": "2026-11-01",
            "fixed": {"amount": 100000, "milestones": [{"name": "Khudai", "percent": 20}, {"name": "Raft", "percent": 50}]},
            "lines": [{"kind": "work", "item_id": s1["item_id"], "unit": (s1["units"] or [s1["rate_unit"]])[0], "rate": 18},
                      {"kind": "attendance", "item_id": s2["item_id"], "rate": 600}]}
    r = owner.post(SC, json=body, timeout=60)
    assert r.status_code == 200, r.text
    theka = r.json()["theka"]
    assert owner.post(SC, json=body, timeout=60).status_code == 409
    assert owner.post(SC, json={**body, "fixed": {"amount": 0, "milestones": [{"name": "Khudai", "percent": 20}]}}, timeout=60).status_code in (400, 409)
    assert owner.post(SC, json={**body, "lines": [{"kind": "attendance", "item_id": s2["item_id"], "rate": 600.555}]}, timeout=60).status_code in (400, 409)
    line = theka["lines"][1]
    ok = owner.put(f"{SC}/{theka['id']}/lines/{line['id']}", json={"action": "rate", "rate": 650, "from_date": "2099-01-01", "reason": "TEST naya rate"}, timeout=60)
    assert ok.status_code == 200
    shown = next(t for t in owner.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if t["id"] == theka["id"])
    assert next(l for l in shown["lines"] if l["id"] == line["id"])["rate_now"] == 600
    assert shown["worth"]["fixed"] == 100000 and shown["fixed"]["milestones"][0]["name"] == "Khudai"
    assert owner.put(f"{SC}/{theka['id']}/lines/{line['id']}", json={"action": "close", "reason": ""}, timeout=60).status_code == 400
    assert checker.post(SC, json=body, timeout=60).status_code == 403
    assert checker.put(f"{SC}/{theka['id']}", json={"note": "x", "reason": "TEST checker"}, timeout=60).status_code == 403
    in_use = owner.get(f"{SW}/in-use", params={"site_id": site["id"]}, timeout=60).json()["in_use"]
    assert work["id"] in in_use
    assert owner.delete(f"{SW}/{work['id']}", timeout=60).status_code == 409
    assert owner.post(f"{SC}/{theka['id']}/delete", json={"reason": "TEST cleanup"}, timeout=60).status_code == 200
    again = owner.post(SC, json=body, timeout=60)
    assert again.status_code == 200, "after delete the same contractor can get a new theka on the work"
    owner.post(f"{SC}/{again.json()['theka']['id']}/delete", json={"reason": "TEST cleanup"}, timeout=60)


def test_s3_two_contractors_one_work_and_race(owner, site):
    rows = owner.get(f"{BASE_URL}/api/labour-register/contractors", timeout=60).json()["contractors"]
    two = [c for c in rows if c["services"]][:2]
    if len(two) < 2:
        pytest.skip("need two contractors with services")
    work = _work(owner, site, "Shared")
    body = lambda c: {"site_id": site["id"], "work_id": work["id"], "party_id": c["id"]}
    with ThreadPoolExecutor(4) as pool:
        codes = list(pool.map(lambda _: owner.post(SC, json=body(two[0]), timeout=60).status_code, range(4)))
    assert codes.count(200) == 1 and all(c in (200, 409, 423) for c in codes), codes
    assert owner.post(SC, json=body(two[1]), timeout=60).status_code == 200
    thekas = [t for t in owner.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if t["work_id"] == work["id"]]
    assert {t["party_id"] for t in thekas} == {two[0]["id"], two[1]["id"]}
    for t in thekas:
        owner.post(f"{SC}/{t['id']}/delete", json={"reason": "TEST cleanup"}, timeout=60)
