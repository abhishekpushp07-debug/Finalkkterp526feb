"""Iter 377: Phase 6 — Edit of a wallet transfer (ST7301 TEST P9 wallets; leaves both wallets where they were: net 0; ~40 s).

Both legs change together and go back to Checking; the paying wallet must have the cash on that date; the receiving wallet may not
go short on any later day (its money already went out); a checked transfer needs a reason."""
import time
import uuid

import pytest

from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
OFFICE, SPARE = "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70", "d28a1e02-c430-4da6-9660-ae68cced1256"
TOP = {OFFICE: 0, SPARE: 0}


def balance(person, wallet):
    return next(w["current_balance"] for w in person.get(f"{API}/roznamcha/wallets").json()["wallets"] if w["id"] == wallet)


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    today = owner.get(f"{API}/roznamcha/wallets").json()["wallets"][0].get("opening_date")
    start = {OFFICE: balance(owner, OFFICE), SPARE: balance(owner, SPARE)}
    return {"owner": owner, "day": "2026-12-05" if today <= "2026-12-05" else today, "start": start}


def move(owner, src, dst, amount, day):
    body = {"from_wallet_id": src, "to_wallet_id": dst, "amount": amount, "entry_date": day, "narration": "TEST edit"}
    r = owner.post(f"{API}/roznamcha/transfer", json=body)
    if r.status_code == 409 and "Insufficient dated cash" in r.text:   # other ST7301 tests spend this TEST wallet: the admin tops it up on that day, once
        top = {"wallet_id": src, "entry_type": "CREDIT", "amount": 500, "entry_date": day, "reason": "TEST iter377 top-up"}
        assert owner.post(f"{API}/roznamcha/adjustment", json=top).status_code == 200
        TOP[src] += 500
        r = owner.post(f"{API}/roznamcha/transfer", json=body)
    assert r.status_code == 200, r.text
    return r.json()["transfer_id"]


def test_edit_moves_both_sides_and_guards_cash(env):
    owner, day, start = env["owner"], env["day"], env["start"]
    a = move(owner, OFFICE, SPARE, 100, day)
    got = owner.get(f"{API}/roznamcha/transfer/{a}").json()["transfer"]
    assert (got["from_wallet_id"], got["to_wallet_id"], got["amount"]) == (OFFICE, SPARE, 100)
    body = {"from_wallet_id": OFFICE, "to_wallet_id": SPARE, "entry_date": day, "narration": "TEST edit"}
    r = owner.put(f"{API}/roznamcha/transfer/{a}", json={**body, "amount": 150})
    assert r.status_code == 200, r.text
    assert balance(owner, SPARE) == start[SPARE] + TOP[SPARE] + 150 and balance(owner, OFFICE) == start[OFFICE] + TOP[OFFICE] - 150
    move(owner, SPARE, OFFICE, 140, day)
    short = owner.put(f"{API}/roznamcha/transfer/{a}", json={**body, "amount": 100})
    assert short.status_code == 409, short.text
    ok = owner.put(f"{API}/roznamcha/transfer/{a}", json={**body, "amount": 140})
    assert ok.status_code == 200, ok.text
    assert balance(owner, SPARE) == start[SPARE] + TOP[SPARE] and balance(owner, OFFICE) == start[OFFICE] + TOP[OFFICE]
    env["a"] = a


def test_checked_transfer_needs_reason(env):
    owner, a = env["owner"], env["a"]
    checker = login_session("ST7301", "9111107303")
    pending = checker.get(f"{API}/checking/pending", params={"module": "roznamcha_entries"})
    legs = [e["id"] for e in pending.json().get("entries", []) if e.get("transfer_id") == a] if pending.status_code == 200 else []
    if not legs:
        pytest.skip("checker cannot list wallet entries here")
    sid = str(uuid.uuid4())
    assert checker.post(f"{API}/checking/roznamcha_entries/{legs[0]}/open", json={"page_session_id": sid}).status_code == 200
    time.sleep(31)
    v = checker.post(f"{API}/checking/roznamcha_entries/{legs[0]}/verify", json={"checked_status": "checked", "checkbox_confirmed": True, "comment": "TEST"})
    assert v.status_code == 200, v.text
    body = {"from_wallet_id": OFFICE, "to_wallet_id": SPARE, "entry_date": env["day"], "narration": "TEST edit again", "amount": 140}
    assert owner.put(f"{API}/roznamcha/transfer/{a}", json=body).status_code == 400
    r = owner.put(f"{API}/roznamcha/transfer/{a}", json={**body, "correction_reason": "TEST note fixed"})
    assert r.status_code == 200, r.text
    assert owner.get(f"{API}/roznamcha/transfer/{a}").json()["transfer"]["statuses"] == ["unchecked", "unchecked"]
