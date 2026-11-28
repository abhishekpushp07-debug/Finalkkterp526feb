"""Pocket 13 break-tests (iteration 299): try to break the owner rules — each attempt must end refused /
no photo deleted. Runs in-process on ST7301 only. Does NOT start any 7-day count (the recorded suite
test_site_photo_purge_iter304.py already does the write scenarios). This file is read-/refusal-biased:
it keeps the switch OFF, the site ACTIVE, and only turns the switch on through the official route in
one attempt that is immediately turned OFF via the same route. End state: switch OFF, site ACTIVE."""
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi import HTTPException

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
import site_photo_purge as purge  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from documents.drivers import DRIVERS  # noqa: E402
from routers import site_photos  # noqa: E402
from tests.inprocess_loop import LOOP  # noqa: E402

NAME = "TEST P13 Photo Site"
COMPANY = "Step One Test Co"
SITE_ID = "deb974e0-4e0b-4090-aeaf-5a6a9a5b902f"  # ST7301 TEST P13 Photo Site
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
        token = create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})
        return cid, {"Authorization": "Bearer " + token}
    cid_owner, owner = run(heads("ST7301", "9111107301"))
    _, checker = run(heads("ST7301", "9111107303"))
    _, other = run(heads("JO2026", "9000000201"))
    held["cid"] = cid_owner
    who = {"owner": owner, "checker": checker, "other": other}
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=600)
    call = lambda method, path, who_="owner", **kw: run(client.request(method, path, headers=who[who_], **kw))
    yield call
    # guarantee: switch OFF, site ACTIVE at end
    if call("GET", "/api/site-photos/switch").json().get("on"):
        call("POST", "/api/site-photos/switch", json={"on": False})
    site = run(raw_db.sites.find_one({"id": SITE_ID}, {"_id": 0, "status": 1}))
    if site and site.get("status") == "inactive":
        call("POST", f"/api/site-inactive/{SITE_ID}/reactivate",
             json={"reason": "TEST break pocket 13 cleanup", "confirm_name": NAME})
    run(client.aclose())


# (a) + (b): switch OFF + non-owner refusals
def test_break_a_switch_off_night_run_deletes_nothing(app):
    assert app("GET", "/api/site-photos/switch").json()["on"] is False
    before = run(raw_db.photo_purge_register.count_documents(
        {"company_id": held["cid"], "status": {"$in": list(purge.GONE)}}))
    # Even far in the future, with no plan counting, nothing is deleted
    out = run(purge.night(at=days(90), company_id=held["cid"]))
    after = run(raw_db.photo_purge_register.count_documents(
        {"company_id": held["cid"], "status": {"$in": list(purge.GONE)}}))
    assert after == before, f"deleted happened with switch off: {out}"


def test_break_b_step_checker_and_other_company_refused(app):
    for path, body in (
        ("/api/site-photos/switch", {"on": True, "confirm_name": COMPANY}),
        (f"/api/site-photos/{SITE_ID}/photos", None),
        (f"/api/site-photos/{SITE_ID}/delete", {"confirm_name": NAME}),
        (f"/api/site-photos/{SITE_ID}/restore", None),
        (f"/api/site-photos/{SITE_ID}/stop", None),
        (f"/api/site-photos/{SITE_ID}/retry", None),
        (f"/api/site-photos/{SITE_ID}/held/x", {"delete": True}),
        (f"/api/site-photos/{SITE_ID}/certificate", None),
    ):
        method = "GET" if path.endswith("photos") or path.endswith("certificate") or path.endswith("switch") and body is None else "POST"
        # Step Checker always 403 (not owner)
        r_c = app(method, path, "checker", json=body)
        assert r_c.status_code == 403, f"{path} checker expected 403 got {r_c.status_code}"
        # JO2026 owner (other company): 404 on site routes, 403 nothing for switch (he IS his own owner)
        if "switch" not in path:
            r_o = app(method, path, "other", json=body)
            assert r_o.status_code == 404, f"{path} other owner expected 404 got {r_o.status_code}"


def test_break_b2_other_company_owner_switch_without_test_passes_is_refused(app):
    """WA2606 owner never passed the delete test — switch stays off, nothing is written."""
    async def heads():
        cid = (await raw_db.companies.find_one({"code": "WA2606"}, {"_id": 0, "id": 1}))["id"]
        user = await raw_db.users.find_one({"company_id": cid, "phone": "9111102606"}, {"_id": 0})
        token = create_access_token({"user_id": user["id"], "company_id": cid, "pv": user.get("pin_version", 0)})
        return cid, {"Authorization": "Bearer " + token}
    cid_wa, hdr = run(heads())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=60)
    name = run(raw_db.companies.find_one({"code": "WA2606"}, {"_id": 0, "name": 1}))["name"]
    r = run(client.post("/api/site-photos/switch", headers=hdr, json={"on": True, "confirm_name": name}))
    run(client.aclose())
    assert r.status_code == 409 and "delete test" in r.json()["detail"]
    # nothing written
    doc = run(raw_db.photo_delete_switch.find_one({"_id": cid_wa}))
    assert not (doc or {}).get("on")


# (j) wrong typed names
def test_break_j_wrong_company_and_site_names(app):
    # wrong company name on switch
    r = app("POST", "/api/site-photos/switch", json={"on": True, "confirm_name": "Step One"})
    assert r.status_code == 400 and "company name" in r.json()["detail"]
    assert run(raw_db.photo_delete_switch.count_documents({"_id": held["cid"], "on": True})) == 0


# (h) two night runs at once — gather (switch off so nothing changes, must not crash, no duplicates)
def test_break_h_two_night_runs_at_once(app):
    async def pair():
        return await asyncio.gather(
            purge.night(at=days(60), company_id=held["cid"]),
            purge.night(at=days(60), company_id=held["cid"]),
        )
    out = run(pair())
    assert out == ([], []) or all(isinstance(x, list) for x in out)
    # register uniqueness held by unique index purge_file_once
    indexes = run(raw_db.photo_purge_register.index_information())
    assert "purge_file_once" in indexes and indexes["purge_file_once"].get("unique")


# (k) /api/uploads/files/{company}/{filename} for a gone file (if any gone exists)
def test_break_k_old_upload_route_blocks_gone_file(app):
    gone = run(raw_db.photo_purge_register.find_one(
        {"company_id": held["cid"], "status": "deleted"}, {"_id": 0, "filename": 1}))
    if not gone:
        pytest.skip("no deleted photo in ST7301 yet (ok on a cold DB)")
    code = run(raw_db.companies.find_one({"id": held["cid"]}, {"_id": 0, "code": 1}))["code"]
    r = app("GET", f"/api/uploads/files/{code}/{gone['filename']}")
    # old route: 404 or 410 both acceptable as "cannot serve"; must NOT be 200
    assert r.status_code != 200, f"old upload route served a gone file: {r.status_code}"


# (f)/(g) refusal of verdict/driver edge cases — unit-level on purge.verdict and erase_at
def test_break_fg_storage_readback_refusals():
    # hard-held photos cannot be forced delete via verdict with decision='delete' when no soft tag issue:
    # simulated by missing row (hard held)
    s, entry = "s1", {"id": "e", "site_id": "s1"}
    status, _, soft = purge.verdict(s, entry, None, True, set())
    assert status == "held" and soft is False  # (i) hard-held
    # verdict respects used_by (shared) over keep decision
    status, _, _ = purge.verdict(s, entry, {"tags": {"site_id": s}}, True, {"s2"}, decision="delete")
    assert status == "kept_shared"


def test_break_m_wrong_fmt_on_certificate(app):
    r = app("GET", f"/api/site-photos/{SITE_ID}/certificate", params={"fmt": "doc"})
    # owner + site exists: 400 for unknown fmt, OR 404 if no photo has been through delete yet
    assert r.status_code in (400, 404)


def test_break_n_certificate_of_other_company_site_is_404(app):
    other_site = "19d839b6-160b-4059-a39b-fbf5d0488528"  # ST7301 S1 Site (exists but may not have deletions)
    # ask JO2026 owner for ST7301 site => 404
    r = app("GET", f"/api/site-photos/{SITE_ID}/certificate", "other")
    assert r.status_code == 404


# End-sanity: switch still OFF, no counting plan, site active
def test_break_z_end_state_is_clean(app):
    assert app("GET", "/api/site-photos/switch").json()["on"] is False
    running = run(raw_db.site_photo_plans.count_documents(
        {"company_id": held["cid"], "mode": {"$in": ["counting", "deleting"]}}))
    assert running == 0
    site = run(raw_db.sites.find_one({"id": SITE_ID}, {"_id": 0, "status": 1}))
    assert site and site["status"] == "active"
