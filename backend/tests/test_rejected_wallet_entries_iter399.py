"""Iter 399: Phase 3 own wallet entries Rejected rule (ST7301, new TEST staff wallets). Both legs of a transfer are one decision;
a final Rejected transfer / adjustment counts nowhere (cash back where it came from, wallet balance follows); the final Reject waits
while the receiving wallet has spent the money; Edit (transfer: both legs; adjustment: amount / date / reason, admin) counts it again."""
import time
import uuid

import pytest

from test_rejected_openings_iter396 import API, TAG, call, ok, one, party
from test_rejected_stock_iter370 import TODAY, _db
from auth_session_helper import login_session

SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"   # S1 Site


def legs(transfer_id):
    async def go(db):
        return {d["entry_type"]: d async for d in db.roznamcha_entries.find({"transfer_id": transfer_id}, {"_id": 0})}
    return _db(go)


def balance(wallet_id):
    return one("roznamcha_wallets", wallet_id)["current_balance"]


def review(person, ids, status):
    sid = f"t399 {TAG} {uuid.uuid4()}"
    for i in ids:
        ok(call(person.post, f"{API}/checking/roznamcha_entries/{i}/open", json={"page_session_id": sid}))
    time.sleep(31)
    return {i: call(person.post, f"{API}/checking/roznamcha_entries/{i}/verify", json={"checked_status": status, "checkbox_confirmed": True,
                                                                                    "comment": f"TEST {TAG} {status}"}) for i in ids}


def transfer(owner, src, dst, amount):
    return ok(call(owner.post, f"{API}/roznamcha/transfer", json={"from_wallet_id": src, "to_wallet_id": dst, "amount": amount, "entry_date": TODAY,
                                                                "narration": f"TEST {TAG} move"}))["transfer_id"]


def adjust(owner, wallet_id, kind, amount):
    return ok(call(owner.post, f"{API}/roznamcha/adjustment", json={"wallet_id": wallet_id, "entry_type": kind, "amount": amount, "entry_date": TODAY,
                                                                  "reason": f"TEST {TAG} adjust"}))["entry_id"]


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    w = {}
    for k in ("W1", "W2", "W3"):
        staff = party(owner, "staff", SITE, f"Wallet{k}")
        made = ok(call(owner.post, f"{API}/roznamcha/wallets", json={"wallet_type": "STAFF", "owner_id": staff["id"], "name": f"TEST {TAG} {k}", "opening_balance": 0}))
        w[k] = made.get("wallet", made)["id"]
    a1 = adjust(owner, w["W1"], "CREDIT", 1000)                  # cash in, stays live
    t1 = transfer(owner, w["W1"], w["W2"], 300)                  # rejected, then edited
    t2 = transfer(owner, w["W1"], w["W3"], 200)
    t3 = transfer(owner, w["W3"], w["W2"], 150)                  # W3 spends T2's money: T2's final Reject waits
    a2 = adjust(owner, w["W2"], "CREDIT", 100)                   # rejected, then edited
    a3 = adjust(owner, w["W1"], "DEBIT", 50)                     # rejected (cash back), then edited
    l1, l2, l3 = legs(t1), legs(t2), legs(t3)
    start = {k: balance(v) for k, v in w.items()}
    assert start == {"W1": 450, "W2": 550, "W3": 50}, start
    # first Reject on ONE leg of T1 / T2, a Check on one leg of T3, first Reject of A2 / A3
    out = review(first, [l1["DEBIT"]["id"], l2["CREDIT"]["id"], a2, a3], "rejected")
    assert all(r.status_code == 200 and r.json()["checked_status"] == "flagged" for r in out.values()), {k: r.text[:200] for k, r in out.items()}
    assert review(first, [l3["DEBIT"]["id"]], "checked")[l3["DEBIT"]["id"]].status_code == 200
    yield dict(owner=owner, first=first, second=second, w=w, t1=t1, t2=t2, t3=t3, a1=a1, a2=a2, a3=a3, l1=l1, l2=l2, l3=l3, start=start)


def test_one_decision_for_both_legs(env):
    l1, l3 = legs(env["t1"]), legs(env["t3"])
    assert l1["CREDIT"]["checked_status"] == "flagged" and l1["CREDIT"]["flagged_by"] == l1["DEBIT"]["flagged_by"]
    assert (l3["DEBIT"]["checked_status"], l3["CREDIT"]["checked_status"]) == ("checked", "checked")
    pending = {e["id"] for e in ok(call(env["first"].get, f"{API}/checking/pending", params={"module": "roznamcha_entries"}))["entries"]}
    assert l3["CREDIT"]["id"] not in pending


def test_final_rejects_and_the_wait(env):
    """Second checker decides on the OTHER leg: T1 both legs Rejected (cash back); T2 waits (W3 spent it); A2 / A3 Rejected."""
    out = review(env["second"], [env["l1"]["CREDIT"]["id"], env["l2"]["DEBIT"]["id"], env["a2"], env["a3"]], "rejected")
    for key in (env["l1"]["CREDIT"]["id"], env["a2"], env["a3"]):
        assert out[key].status_code == 200 and out[key].json()["checked_status"] == "rejected", out[key].text[:300]
    wait = out[env["l2"]["DEBIT"]["id"]]
    assert wait.status_code == 409 and "kharch ho chuka" in wait.text and f"TEST {TAG} W3" in wait.text
    l1, l2 = legs(env["t1"]), legs(env["t2"])
    assert all(leg["checked_status"] == "rejected" and leg["source_rejected"] is True for leg in l1.values())
    assert all(leg["checked_status"] == "flagged" and not leg.get("source_rejected") for leg in l2.values())
    w = env["w"]
    # W1: 1000 - 200 (T2) = 800 (T1 300 and the A3 cut 50 are back); W2: 150 (T3) only; W3: 200 - 150
    assert {k: balance(v) for k, v in w.items()} == {"W1": 800, "W2": 150, "W3": 50}


def test_ledger_names_the_rejected_lines(env):
    rows = ok(call(env["owner"].get, f"{API}/roznamcha/ledger/{env['w']['W2']}"))
    entries = rows.get("entries", rows)
    mine = {e["id"]: e for e in entries}
    assert mine[env["l1"]["CREDIT"]["id"]]["source_rejected"] is True and mine[env["a2"]]["source_rejected"] is True
    assert not mine[env["l3"]["CREDIT"]["id"]].get("source_rejected")


def test_edit_counts_the_rejected_transfer_again(env):
    owner, w = env["owner"], env["w"]
    r = call(owner.put, f"{API}/roznamcha/transfer/{env['t1']}", json={"from_wallet_id": w["W1"], "to_wallet_id": w["W2"], "amount": 250,
                                                                       "entry_date": TODAY, "narration": f"TEST {TAG} fixed", "correction_reason": ""})
    ok(r)
    l1 = legs(env["t1"])
    assert all((leg["checked_status"], leg.get("source_rejected"), leg["amount"]) == ("unchecked", None, 250) for leg in l1.values())
    assert (balance(w["W1"]), balance(w["W2"])) == (550, 400)


def test_edit_counts_the_rejected_adjustments_again(env):
    owner, first, w = env["owner"], env["first"], env["w"]
    body = {"amount": 120, "entry_date": TODAY, "reason": f"TEST {TAG} right amount", "correction_reason": ""}
    assert call(first.put, f"{API}/roznamcha/adjustment/{env['a2']}", json=body).status_code == 403
    ok(call(owner.put, f"{API}/roznamcha/adjustment/{env['a2']}", json=body))
    ok(call(owner.put, f"{API}/roznamcha/adjustment/{env['a3']}", json={**body, "amount": 60}))
    a2, a3 = one("roznamcha_entries", env["a2"]), one("roznamcha_entries", env["a3"])
    assert (a2["checked_status"], a2.get("source_rejected"), a2["amount"], a2["narration"]) == ("unchecked", None, 120, f"Adjustment: TEST {TAG} right amount")
    assert (a3["checked_status"], a3.get("source_rejected"), a3["amount"]) == ("unchecked", None, 60)
    assert (balance(w["W1"]), balance(w["W2"])) == (490, 520)
    assert call(owner.put, f"{API}/roznamcha/adjustment/{env['l1']['CREDIT']['id']}", json=body).status_code == 404   # a transfer leg is not an adjustment


def test_waiting_transfer_goes_once_the_money_is_back(env):
    """T2 waits while W3 has spent its money; once T3 is corrected to come from W1, T2's final Reject goes through."""
    owner, w = env["owner"], env["w"]
    ok(call(owner.put, f"{API}/roznamcha/transfer/{env['t3']}", json={"from_wallet_id": w["W1"], "to_wallet_id": w["W2"], "amount": 150, "entry_date": TODAY,
                                                                      "narration": f"TEST {TAG} from W1", "correction_reason": "TEST paid from W1"}))
    final = review(env["second"], [env["l2"]["CREDIT"]["id"]], "rejected")[env["l2"]["CREDIT"]["id"]]
    assert final.status_code == 200 and final.json()["checked_status"] == "rejected", final.text[:300]
    assert all(leg["source_rejected"] is True for leg in legs(env["t2"]).values())
    assert {k: balance(v) for k, v in w.items()} == {"W1": 540, "W2": 520, "W3": 0}
