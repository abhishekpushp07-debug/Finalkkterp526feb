"""Work Disconnect (owner 2026-12-03): Owner / Super Admin unlinks a Work from its Work Programme stage; both stay.
Same name => the next copy links them again (owner's choice). ST7301 / TEST P13 Photo Site; each run's TEST work + stage are removed after."""
import uuid

import pytest
from pymongo import MongoClient
from test_subcontract_s2_s3 import SW, _clean, _login, _plan


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


@pytest.fixture(scope="module")
def owner():
    return _login("9111107301")


@pytest.fixture(scope="module")
def site(owner):
    return next(s for s in owner.get(f"{SW}/sites", timeout=60).json()["sites"] if s["name"] == "TEST P13 Photo Site")


@pytest.fixture
def pair(owner, site):
    tag = uuid.uuid4().hex[:5].upper()
    work = owner.post(SW, json={"site_id": site["id"], "name": f"TEST WD {tag} Plaster"}, timeout=60).json()["work"]
    r = owner.post(f"{SW}/export-to-wp", json={"site_id": site["id"], "ids": [work["id"]]}, timeout=60)
    assert r.status_code == 200 and r.json()["created"] == 1, r.text
    stage_id = DB.site_works.find_one({"id": work["id"]})["wp_stage_id"]
    yield {"work": work, "stage_id": stage_id, "tag": tag}
    _clean(owner, site, tag)


def test_owner_disconnects_both_stay_and_same_name_links_again(owner, site, pair):
    w, stage_id = pair["work"], pair["stage_id"]
    assert owner.post(f"{SW}/{w['id']}/unlink-wp", json={"reason": "x"}, timeout=60).status_code == 422
    r = owner.post(f"{SW}/{w['id']}/unlink-wp", json={"reason": "TEST galat stage se juda"}, timeout=60)
    assert r.status_code == 200 and "juda nahi" in r.json()["message"], r.text
    doc = DB.site_works.find_one({"id": w["id"]}, {"_id": 0})
    assert "wp_stage_id" not in doc and doc["wp_unlinked"]["stage_id"] == stage_id and doc["wp_unlinked"]["reason"] == "TEST galat stage se juda"
    assert doc["status"] == "active" and DB.wp_stage.find_one({"id": stage_id}) is not None
    row = next(x for x in owner.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if x["id"] == w["id"])
    assert not row.get("wp_state")
    assert DB.audit_logs.find_one({"entity_type": "site_work", "entity_id": w["id"], "after_data.wp_unlinked.reason": "TEST galat stage se juda"})
    assert owner.post(f"{SW}/{w['id']}/unlink-wp", json={"reason": "TEST again"}, timeout=60).status_code == 409
    plan = _plan(owner, site)
    assert next(x for x in plan["to_wp"] if x["id"] == w["id"])["action"] == "link"
    assert next(x for x in plan["from_wp"] if x["id"] == stage_id)["action"] == "link"
    r = owner.post(f"{SW}/import-from-wp", json={"site_id": site["id"], "ids": [stage_id]}, timeout=60)
    assert r.status_code == 200 and r.json()["linked"] == 1 and r.json()["created"] == 0, r.text
    assert DB.site_works.find_one({"id": w["id"]})["wp_stage_id"] == stage_id
    assert DB.site_works.count_documents({"site_id": site["id"], "name": w["name"], "status": {"$ne": "deleted"}}) == 1


def test_only_owner_or_super_admin(pair):
    for phone in ("9111107303", "9111107302"):
        assert _login(phone).post(f"{SW}/{pair['work']['id']}/unlink-wp", json={"reason": "TEST not boss"}, timeout=60).status_code == 403
    assert DB.site_works.find_one({"id": pair["work"]["id"]})["wp_stage_id"] == pair["stage_id"]
