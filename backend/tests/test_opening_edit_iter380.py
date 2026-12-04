"""Iter 380: Phase 6 — Edit of an opening (ST7301; a new TEST supplier party and its opening; ~10 s).

Draft: amount / date / reference change. Posted party opening: amount and Dr / Cr change, the party master follows, verify again;
a posted opening keeps its date (409)."""
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_govt_iter371 import docs

API = f"{BASE_URL}/api"


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    site = docs()[0]["REC00026/2026-27"]["site_id"]
    p = owner.post(f"{API}/parties", json={"party_type": "supplier", "name": f"TEST OPEN EDIT {uuid.uuid4().hex[:6]}", "assigned_site_id": site})
    assert p.status_code == 200, p.text
    party = p.json().get("party") or p.json()
    o = owner.post(f"{API}/opening-balances", json={"kind": "party", "entity_id": party["id"], "site_id": site, "effective_date": "2026-12-01",
                                                   "amount": 500, "direction": "credit", "reference": "TEST OPEN", "notes": ""},
                   headers={"Idempotency-Key": str(uuid.uuid4())})
    assert o.status_code == 200, o.text
    return {"owner": owner, "site": site, "party": party, "entry": o.json()["entry"]}


def body(env, **change):
    return {"site_id": env["site"], "effective_date": "2026-12-01", "amount": 500, "direction": "credit", "reference": "TEST OPEN", "notes": "", **change}


def test_draft_edit(env):
    owner, entry = env["owner"], env["entry"]
    r = owner.put(f"{API}/opening-balances/{entry['id']}", json=body(env, amount=600, effective_date="2026-12-02", reference="TEST OPEN 2"))
    assert r.status_code == 200, r.text
    got = r.json()["entry"]
    assert (got["amount"], got["effective_date"], got["reference"], got["status"]) == (600, "2026-12-02", "TEST OPEN 2", "draft")


def test_posted_party_amount_edit(env):
    owner, entry = env["owner"], env["entry"]
    posted = owner.post(f"{API}/opening-balances/{entry['id']}/post", json={"confirmed": True})
    assert posted.status_code == 200 and posted.json()["entry"]["status"] == "posted", posted.text
    r = owner.put(f"{API}/opening-balances/{entry['id']}", json=body(env, amount=650, direction="debit", effective_date="2026-12-02", reference="TEST OPEN 2"))
    assert r.status_code == 200, r.text
    assert r.json()["entry"]["checked_status"] == "unchecked" and r.json()["entry"]["amount"] == 650
    party = owner.get(f"{API}/parties/{env['party']['id']}").json()
    party = party.get("party", party)
    assert party["opening_balance"] == 650 and party["opening_balance_type"] == "dr"
    moved = owner.put(f"{API}/opening-balances/{entry['id']}", json=body(env, amount=650, direction="debit", effective_date="2026-12-03"))
    assert moved.status_code == 409, moved.text
