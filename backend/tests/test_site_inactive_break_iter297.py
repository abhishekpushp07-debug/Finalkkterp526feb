"""Pocket 11 review (iter297) — attempt to break the Before = After proof on ST7301 'Lock Test Site'.

Each scenario checks: HTTP code, detail.code, site status afterwards, History row, no stale claim left.
Site must end ACTIVE. Pattern mirrors test_site_inactive_proof_iter302.py (in-process, monkeypatched proof._read / site_ledger).
"""
import copy
import os
import sys

import httpx
import pytest

sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import server  # noqa: E402
import site_inactive_proof as proof  # noqa: E402
from auth import create_access_token  # noqa: E402
from deps import raw_db  # noqa: E402
from tests.inprocess_loop import LOOP  # noqa: E402

SITE = "d4ba400d-26f2-4eac-9137-0e13b9629c50"
NAME = "Lock Test Site"
REAL_READ, REAL_LEDGER = proof._read, proof.site_ledger


def run(coro):
    return LOOP.run_until_complete(coro)


@pytest.fixture(scope="module")
def app():
    async def owner_head():
        cid = (await raw_db.companies.find_one({"code": "ST7301"}, {"_id": 0, "id": 1}))["id"]
        u = await raw_db.users.find_one({"company_id": cid, "phone": "9111107301"}, {"_id": 0})
        return {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}
    head = run(owner_head())
    client = httpx.AsyncClient(transport=httpx.ASGITransport(app=server.app), base_url="http://t", timeout=900)
    yield lambda method, path, **kw: run(client.request(method, path, headers=head, **kw))
    proof._read, proof.site_ledger = REAL_READ, REAL_LEDGER
    run(client.aclose())


@pytest.fixture(autouse=True)
def restore_reads():
    yield
    proof._read, proof.site_ledger = REAL_READ, REAL_LEDGER


def site_row():
    return run(raw_db.sites.find_one({"id": SITE}, {"_id": 0}))


def claim_rows():
    return run(raw_db.site_status_claims.count_documents({"_id": SITE}))


def deactivate(app, name=NAME, reason="TEST iter297 break-attempt"):
    return app("POST", f"/api/site-inactive/{SITE}/deactivate", json={"reason": reason, "confirm_name": name})


def reactivate(app, reason="TEST iter297 reactivate"):
    return app("POST", f"/api/site-inactive/{SITE}/reactivate", json={"reason": reason})


def while_inactive(change):
    async def read(client, gate, label, path, params):
        label, row = await REAL_READ(client, gate, label, path, params)
        if (await raw_db.sites.find_one({"id": SITE}, {"_id": 0, "status": 1}))["status"] == "inactive":
            row = change(label, copy.deepcopy(row)) or row
        return label, row
    proof._read = read


def test_two_reports_unreadable_before_gives_503_and_site_untouched(app):
    before_row = site_row()
    assert before_row["status"] == "active"

    async def read(client, gate, label, path, params):
        if label in ("Bank Book", "Net Profit"):
            return label, {"status": 500, "body": None}
        return await REAL_READ(client, gate, label, path, params)
    proof._read = read
    r = deactivate(app)
    assert r.status_code == 503, r.text[:300]
    detail = r.json()["detail"]
    assert detail["code"] == "PROOF_UNAVAILABLE"
    assert sorted(detail["reports"]) == ["Bank Book", "Net Profit"]
    assert site_row() == before_row
    assert claim_rows() == 0


def test_permanent_423_locked_report_gives_503_not_silent_pass(app):
    before_row = site_row()

    async def read(client, gate, label, path, params):
        if label == "Stock Valuation":
            return label, {"status": 423, "body": None}
        return await REAL_READ(client, gate, label, path, params)
    proof._read = read
    r = deactivate(app)
    assert r.status_code == 503, r.text[:300]
    assert "Stock Valuation" in r.json()["detail"]["reports"]
    assert site_row()["status"] == "active" and claim_rows() == 0
    # And: unread() must correctly treat non-200 as missing.
    assert proof.unread({"reports": {"X": {"status": 423, "body": None}}}) == ["X"]


def test_tiny_0_01_rupee_move_is_caught_not_rounded_away(app):
    before_row = site_row()

    def tiny(label, row):
        if label == "Current Status" and row.get("body"):
            row["body"]["company_totals"]["total_expense"] += 0.01
            return row
    while_inactive(tiny)
    r = deactivate(app)
    assert r.status_code == 409, r.text[:300]
    detail = r.json()["detail"]
    assert detail["code"] == "PROOF_FAILED"
    moved = [d for d in detail["proof"]["differences"] if d["where"] == "Current Status"]
    assert moved, detail["proof"]["differences"][:5]
    row_after = site_row()
    assert row_after["status"] == "active"
    assert all(row_after.get(k) == before_row.get(k) for k in ("status", "inactivated_at", "inactivated_by", "status_reason"))
    assert claim_rows() == 0


def test_move_inside_a_list_row_site_table_is_caught(app):
    before_row = site_row()

    def move_list_row(label, row):
        if label == "Current Status" and row.get("body"):
            for r in row["body"].get("site_table") or []:
                if r.get("site_id") == SITE:
                    for k, v in list(r.items()):
                        if isinstance(v, (int, float)) and not isinstance(v, bool):
                            r[k] = v + 7
                            return row
    while_inactive(move_list_row)
    r = deactivate(app)
    assert r.status_code == 409, r.text[:300]
    diff = r.json()["detail"]["proof"]["differences"]
    assert any(d["where"] == "Current Status" and "site_table" in d["label"] for d in diff), diff[:10]
    assert site_row()["status"] == "active" and claim_rows() == 0


def test_ledger_loses_one_entry_kind_while_inactive(app):
    before_row = site_row()

    async def ledger(company_id, site_id, fingerprint=False):
        rows = await REAL_LEDGER(company_id, site_id, fingerprint)
        if fingerprint and (await raw_db.sites.find_one({"id": SITE}, {"_id": 0, "status": 1}))["status"] == "inactive":
            return rows[1:]  # drop the first entry kind
        return rows
    proof.site_ledger = ledger
    r = deactivate(app)
    assert r.status_code == 409, r.text[:300]
    diff = r.json()["detail"]["proof"]["differences"]
    assert any(d["where"].startswith("Entries · ") for d in diff), diff[:5]
    assert site_row()["status"] == "active" and claim_rows() == 0


def test_tamper_on_reactivate_keeps_site_inactive_then_put_back(app):
    """Deactivate normally, then tamper during reactivate: site must stay inactive. Finally reactivate for real."""
    r = deactivate(app, reason="TEST iter297: go inactive")
    assert r.status_code == 200, r.text[:300]
    assert site_row()["status"] == "inactive"
    inactivated_at = site_row().get("inactivated_at")

    # Now tamper while the site is active (reactivate target = active): need the mutation to fire when status is NOT inactive
    async def read(client, gate, label, path, params):
        label_, row = await REAL_READ(client, gate, label, path, params)
        current = (await raw_db.sites.find_one({"id": SITE}, {"_id": 0, "status": 1}))["status"]
        if current == "active" and label_ == "Money Summary" and row.get("body"):
            row = copy.deepcopy(row)
            # mutate some number deep
            def bump(v):
                if isinstance(v, dict):
                    for k in v:
                        v[k] = bump(v[k])
                elif isinstance(v, list):
                    for i, x in enumerate(v):
                        v[i] = bump(x)
                elif isinstance(v, (int, float)) and not isinstance(v, bool):
                    return v + 11
                return v
            bump(row["body"])
        return label_, row
    proof._read = read
    r = reactivate(app, reason="TEST iter297: tampered reactivate")
    assert r.status_code == 409, r.text[:300]
    detail = r.json()["detail"]
    assert detail["code"] == "PROOF_FAILED"
    row_after = site_row()
    # Site must remain inactive with the SAME inactivated_at
    assert row_after["status"] == "inactive", row_after
    assert row_after.get("inactivated_at") == inactivated_at
    assert claim_rows() == 0
    # Clean up: real reactivate
    proof._read = REAL_READ
    r = reactivate(app, reason="TEST iter297: cleanup back to active")
    assert r.status_code == 200, r.text[:300]
    assert site_row()["status"] == "active"
    assert claim_rows() == 0


def test_one_door_other_entry_points_cannot_change_status(app):
    assert site_row()["status"] == "active"
    # PATCH /api/sites/{id}/status
    r = app("PATCH", f"/api/sites/{SITE}/status", json={"status": "inactive", "reason": "break"})
    assert r.status_code == 410
    # PUT lifecycle
    r = app("PUT", f"/api/sites/{SITE}/lifecycle", json={"status": "inactive"})
    assert r.status_code == 410
    # Master edit carrying status: saves but status unchanged
    site = site_row()
    r = app("PUT", f"/api/sites/{SITE}", json={
        "project_id": site["project_id"], "name": site["name"], "code": site["code"],
        "address": site.get("address"), "is_office": False,
        "status": "inactive", "inactivated_at": "2026-01-01",
    })
    assert r.status_code == 200
    assert site_row()["status"] == "active" and site_row().get("inactivated_at") is None
