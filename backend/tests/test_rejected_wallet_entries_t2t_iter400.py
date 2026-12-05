"""Iter 400 (T2T): Phase 3 own wallet entries Rejected rule on ST7301 with NEW TEST staff wallets.
Covers: one decision for both transfer legs, same checker cannot finalize via the other leg, final Reject of transfer / adjustment
(cash back, ledger totals), the wait (409 'kharch ho chuka'), Checking labels, adjustment Edit validation (403/404/409/400/422)."""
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


def bal(w):
    return {k: one("roznamcha_wallets", v)["current_balance"] for k, v in w.items()}


def review(items):
    """items: list of (person, entry_id, status). Open all, wait 31 s, verify in order. Returns list of responses."""
    sid = {}
    for person, i, _ in items:
        s = sid.setdefault(id(person), f"t400 {TAG} {uuid.uuid4()}")
        call(person.post, f"{API}/checking/roznamcha_entries/{i}/open", json={"page_session_id": s})
    time.sleep(31)
    return [call(p.post, f"{API}/checking/roznamcha_entries/{i}/verify", json={"checked_status": st, "checkbox_confirmed": True,
                                                                              "comment": f"TEST {TAG} {st}"}) for p, i, st in items]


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
    for k in ("W1", "W2", "W3", "W4", "W5"):
        staff = party(owner, "staff", SITE, f"Wallet{k}")
        made = ok(call(owner.post, f"{API}/roznamcha/wallets", json={"wallet_type": "STAFF", "owner_id": staff["id"], "name": f"TEST {TAG} {k}", "opening_balance": 0}))
        w[k] = made.get("wallet", made)["id"]
    e = dict(owner=owner, first=first, second=second, w=w)
    e["a1"] = adjust(owner, w["W1"], "CREDIT", 1000)
    e["t1"] = transfer(owner, w["W1"], w["W2"], 300)      # first reject on CREDIT leg; final on DEBIT leg
    e["t2"] = transfer(owner, w["W1"], w["W3"], 200)      # waits: W3 spends via T3
    e["t3"] = transfer(owner, w["W3"], w["W4"], 150)
    e["a3"] = adjust(owner, w["W1"], "DEBIT", 50)         # DEBIT adjustment rejected -> cash back
    e["a5"] = adjust(owner, w["W5"], "CREDIT", 100)       # CREDIT adjustment, spent by T5 -> final reject waits
    e["t5"] = transfer(owner, w["W5"], w["W2"], 80)       # checked on DEBIT leg
    e["a6"] = adjust(owner, w["W2"], "CREDIT", 200)       # checked, then edited (needs correction)
    for t in ("t1", "t2", "t3", "t5"):
        e["l" + t[1]] = legs(e[t])
    e["start"] = bal(w)
    # labels while all still unchecked
    pend = ok(call(first.get, f"{API}/checking/pending", params={"module": "roznamcha_entries", "limit": 500}))["entries"]
    e["labels"] = {x["id"]: x.get("_label") for x in pend}
    r1 = review([(first, e["l1"]["CREDIT"]["id"], "rejected"), (first, e["l2"]["DEBIT"]["id"], "rejected"), (first, e["a3"], "rejected"),
                 (first, e["a5"], "rejected"), (first, e["a6"], "checked"), (first, e["l5"]["DEBIT"]["id"], "checked")])
    e["r1"] = [(r.status_code, r.text[:200]) for r in r1]
    yield e


def test_start_balances(env):
    assert env["start"] == {"W1": 450, "W2": 580, "W3": 50, "W4": 150, "W5": 20}, env["start"]


def test_round1_statuses(env):
    codes = [c for c, _ in env["r1"]]
    assert codes == [200] * 6, env["r1"]


def test_checking_labels(env):
    lab, l1 = env["labels"], env["l1"]
    assert lab.get(l1["DEBIT"]["id"]) == "Wallet transfer" and lab.get(l1["CREDIT"]["id"]) == "Wallet transfer", lab
    assert lab.get(env["a1"]) == "Wallet top-up" or lab.get(env["a6"]) == "Wallet top-up", lab


def test_one_decision_both_legs(env):
    l1, l2, l5 = legs(env["t1"]), legs(env["t2"]), legs(env["t5"])
    assert l1["DEBIT"]["checked_status"] == "flagged" and l1["DEBIT"]["flagged_by"] == l1["CREDIT"]["flagged_by"]
    assert l2["CREDIT"]["checked_status"] == "flagged"
    assert (l5["DEBIT"]["checked_status"], l5["CREDIT"]["checked_status"]) == ("checked", "checked")
    pending = {x["id"] for x in ok(call(env["first"].get, f"{API}/checking/pending", params={"module": "roznamcha_entries", "limit": 500}))["entries"]}
    assert l5["CREDIT"]["id"] not in pending


def test_round2_final_rejects_and_waits(env):
    first, second, w = env["first"], env["second"], env["w"]
    d1 = env["l1"]["DEBIT"]["id"]
    r = review([(first, d1, "rejected"), (second, d1, "rejected"), (second, env["l2"]["CREDIT"]["id"], "rejected"),
                (second, env["a3"], "rejected"), (second, env["a5"], "rejected")])
    env["r2"] = r
    # same first checker cannot finalize through the other leg
    assert not (r[0].status_code == 200 and r[0].json().get("checked_status") == "rejected"), r[0].text[:300]
    assert r[1].status_code == 200 and r[1].json()["checked_status"] == "rejected", r[1].text[:300]
    assert r[2].status_code == 409 and "kharch ho chuka" in r[2].text and f"TEST {TAG} W3" in r[2].text, r[2].text[:300]
    assert r[3].status_code == 200 and r[3].json()["checked_status"] == "rejected", r[3].text[:300]
    assert r[4].status_code == 409 and "kharch ho chuka" in r[4].text and f"TEST {TAG} W5" in r[4].text, r[4].text[:300]
    l1 = legs(env["t1"])
    assert all(x["checked_status"] == "rejected" and x["source_rejected"] is True for x in l1.values())
    assert one("roznamcha_entries", env["a3"])["source_rejected"] is True
    assert not one("roznamcha_entries", env["a5"]).get("source_rejected")
    assert bal(w) == {"W1": 800, "W2": 280, "W3": 50, "W4": 150, "W5": 20}


def test_ledger_totals_leave_rejected_out(env):
    led = ok(call(env["owner"].get, f"{API}/roznamcha/ledger/{env['w']['W2']}"))
    mine = {x["id"]: x for x in led["entries"]}
    assert mine[env["l1"]["CREDIT"]["id"]]["source_rejected"] is True
    s = led["summary"]
    assert (s["total_credit"], s["total_debit"], s["current_balance"]) == (280, 0, 280), s
    led1 = ok(call(env["owner"].get, f"{API}/roznamcha/ledger/{env['w']['W1']}"))
    s1 = led1["summary"]
    assert (s1["total_credit"], s1["total_debit"], s1["current_balance"]) == (1000, 200, 800), s1


def test_wait_clears_after_spend_corrected(env):
    owner, w = env["owner"], env["w"]
    ok(call(owner.put, f"{API}/roznamcha/transfer/{env['t3']}", json={"from_wallet_id": w["W1"], "to_wallet_id": w["W4"], "amount": 150, "entry_date": TODAY,
                                                                      "narration": f"TEST {TAG} from W1", "correction_reason": "TEST paid from W1"}))
    r = review([(env["second"], env["l2"]["CREDIT"]["id"], "rejected")])[0]
    assert r.status_code == 200 and r.json()["checked_status"] == "rejected", r.text[:300]
    assert all(x["source_rejected"] is True and x["checked_status"] == "rejected" for x in legs(env["t2"]).values())
    assert bal(w) == {"W1": 850, "W2": 280, "W3": 0, "W4": 150, "W5": 20}


def test_edit_rejected_transfer_counts_again(env):
    owner, w = env["owner"], env["w"]
    ok(call(owner.put, f"{API}/roznamcha/transfer/{env['t1']}", json={"from_wallet_id": w["W1"], "to_wallet_id": w["W2"], "amount": 250,
                                                                      "entry_date": TODAY, "narration": f"TEST {TAG} fixed", "correction_reason": ""}))
    assert all((x["checked_status"], x.get("source_rejected"), x["amount"]) == ("unchecked", None, 250) for x in legs(env["t1"]).values())
    assert (bal(w)["W1"], bal(w)["W2"]) == (600, 530)


def test_adjustment_edit_rules(env):
    owner, first, w = env["owner"], env["first"], env["w"]
    body = {"amount": 60, "entry_date": TODAY, "reason": f"TEST {TAG} right", "correction_reason": ""}
    assert call(first.put, f"{API}/roznamcha/adjustment/{env['a3']}", json=body).status_code == 403
    assert call(owner.put, f"{API}/roznamcha/adjustment/{env['l1']['DEBIT']['id']}", json=body).status_code == 404
    assert call(owner.put, f"{API}/roznamcha/adjustment/{env['a3']}", json={**body, "reason": "ab"}).status_code in (400, 422)
    big = call(owner.put, f"{API}/roznamcha/adjustment/{env['a3']}", json={**body, "amount": 999999})
    assert big.status_code == 409, big.text[:300]
    short = call(owner.put, f"{API}/roznamcha/adjustment/{env['a5']}", json={**body, "amount": 50})
    assert short.status_code == 409, short.text[:300]
    before = one("roznamcha_entries", env["a3"])
    ok(call(owner.put, f"{API}/roznamcha/adjustment/{env['a3']}", json=body))
    a3 = one("roznamcha_entries", env["a3"])
    assert (a3["checked_status"], a3.get("source_rejected"), a3["amount"], a3["narration"]) == ("unchecked", None, 60, f"Adjustment: TEST {TAG} right")
    assert int(a3.get("revision") or 1) == int(before.get("revision") or 1) + 1
    # checked adjustment needs correction_reason
    nc = call(owner.put, f"{API}/roznamcha/adjustment/{env['a6']}", json={**body, "amount": 250})
    assert nc.status_code == 400, nc.text[:300]
    ok(call(owner.put, f"{API}/roznamcha/adjustment/{env['a6']}", json={**body, "amount": 250, "correction_reason": "TEST wrong amount"}))
    a6 = one("roznamcha_entries", env["a6"])
    assert (a6["checked_status"], a6["amount"], a6.get("checked_by") in (None, "")) == ("unchecked", 250, True)
    assert bal(w) == {"W1": 540, "W2": 580, "W3": 0, "W4": 150, "W5": 20}
