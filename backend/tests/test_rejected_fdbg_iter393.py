"""Iter 393: Phase 3 FD / BG Rejected rule (ST7301, TEST data; ~90 s, two 31 s review rounds).

FD A: releases A1, A2 (A1 waits: A2 stands after it; A2 Rejected: principal back, its interest out). FD B: release B1 + reversal R1
(B1 is not Rejected; R1 Rejected: B1 stands again). FD C: Rejected (bank debit and FD asset out; no release; Edit brings it back).
FD D (record-only) backs BG D1: its final Reject waits. BG E1 on FD E: Rejected (exposure + lien out, FD free; its charge E1c1 stands);
charge E1c2 Rejected (BG total and its site expense out); a Rejected BG is not closed / charged; Edit brings it back.
BG F1 closed, close Rejected: F1 runs again. BG G1 closed, FD G given to BG G2, G1's close Reject waits."""
import time
import uuid
from datetime import date, timedelta

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
TAG = uuid.uuid4().hex[:6].upper()
LATER = (date.fromisoformat(TODAY) + timedelta(days=365)).isoformat()


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


def one(coll, ident, key="id"):
    return _db(lambda db: db[coll].find_one({key: ident}, {"_id": 0}))


def verify(person, module, eid, status="rejected", words="reject"):
    for _ in range(3):   # a preview edge error ("Worker error") never reached the app: send again
        r = person.post(f"{API}/checking/{module}/{eid}/verify", json={"checked_status": status, "checkbox_confirmed": True, "comment": f"TEST iter393 {words}"})
        if not (r.status_code >= 500 and "Worker error" in r.text):
            return r
        time.sleep(2)
    return r


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    sites = ok(owner.get(f"{API}/sites", params={"limit": 50}))
    sites = sites.get("sites") or sites.get("data") or sites
    site = next(s for s in sites if s["name"] == "S1 Site")["id"]
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    tender = ok(owner.get(f"{API}/fd-bg/purposes"))["purposes"][0]["id"]

    def fd(name, amount, basis="funded"):
        return ok(owner.post(f"{API}/fd-bg/fd", json={"site_id": site, "bank_account_id": bank, "fd_number": f"T393{name}{TAG}", "principal_amount": amount,
                                                       "start_date": TODAY, "maturity_date": LATER, "funding_basis": basis}))["fd"]

    def bg(name, fd_id, amount=100):
        return ok(owner.post(f"{API}/fd-bg/bg", json={"site_id": site, "bg_number": f"T393{name}{TAG}", "bank_account_id": bank, "bg_amount": amount,
                                                       "issue_date": TODAY, "expiry_date": LATER, "linked_fd_id": fd_id, "purpose_id": tender}))["bg"]

    def act(fd_id, action, **extra):
        return ok(owner.post(f"{API}/source-actions/fd_master/{fd_id}", json={"action": action, "date": TODAY, "reason": "TEST iter393", **extra}))["result"]

    def charge(bg_id, kind, amount, gst=0):
        return ok(owner.post(f"{API}/fd-bg/bg/{bg_id}/charges", json={"charge_date": TODAY, "charge_type": kind, "amount": amount, "gst_amount": gst,
                                                                       "remarks": "TEST iter393"}))["charge"]

    fx = {"owner": owner, "site": site, "bank": bank, "tender": tender, "before": ok(owner.get(f"{API}/fd-bg/intent-summary"))}
    fx["A"] = fd("A", 1000)
    fx["A1"] = act(fx["A"]["id"], "release", amount=300, interest=10)["cash_movement"]
    fx["A2"] = act(fx["A"]["id"], "release", amount=200, interest=5)["cash_movement"]
    fx["B"] = fd("B", 500)
    fx["B1"] = act(fx["B"]["id"], "release", amount=300)["cash_movement"]
    fx["R1"] = act(fx["B"]["id"], "reverse_release", target_id=fx["B1"]["id"])["cash_movement"]
    fx["C"] = fd("C", 400)
    fx["D"] = fd("D", 100, "record_only")
    fx["D1"] = bg("D1", fx["D"]["id"])
    fx["E"] = fd("E", 600)
    fx["E1"] = bg("E1", fx["E"]["id"], 250)
    fx["E1c1"], fx["E1c2"] = charge(fx["E1"]["id"], "COMMISSION", 50, 9), charge(fx["E1"]["id"], "STAMP", 10)
    fx["F"] = fd("F", 300)
    fx["F1"] = bg("F1", fx["F"]["id"])
    ok(owner.post(f"{API}/fd-bg/bg/{fx['F1']['id']}/close"))
    fx["G"] = fd("G", 300)
    fx["G1"] = bg("G1", fx["G"]["id"])
    ok(owner.post(f"{API}/fd-bg/bg/{fx['G1']['id']}/close"))
    fx["G2"] = bg("G2", fx["G"]["id"])
    fx["mid"] = ok(owner.get(f"{API}/fd-bg/intent-summary"))
    picks = [("fd_cash_movements", "A1"), ("fd_cash_movements", "A2"), ("fd_cash_movements", "R1"), ("fd_master", "C"), ("fd_master", "D"),
             ("bg_master", "E1"), ("bg_charges", "E1c2"), ("bg_master", "F1"), ("bg_master", "G1")]
    fx["answers"] = {}
    for person, round_ in ((first, 1), (second, 2)):
        sid = str(uuid.uuid4())
        for module, key in picks + [("fd_cash_movements", "B1")]:
            ok(person.post(f"{API}/checking/{module}/{fx[key]['id']}/open", json={"page_session_id": sid}))
        time.sleep(31)
        if round_ == 1:
            fx["b1_reject"] = verify(person, "fd_cash_movements", fx["B1"]["id"])
        for module, key in picks:
            fx["answers"][(round_, key)] = verify(person, module, fx[key]["id"])
    fx["second"] = second
    return fx


def test_first_round_sends_to_second_opinion_and_still_counts(env):
    for key in ("A2", "R1", "C", "E1", "E1c2", "F1", "D", "G1"):
        assert env["answers"][(1, key)].status_code == 200, (key, env["answers"][(1, key)].text)
    assert env["answers"][(1, "A1")].status_code == 200


def test_latest_release_rejected_earlier_one_waits(env):
    assert env["answers"][(2, "A1")].status_code == 409 and "rukta" in env["answers"][(2, "A1")].text
    assert one("fd_cash_movements", env["A1"]["id"])["checked_status"] == "flagged"
    ok(env["answers"][(2, "A2")])
    fd = ok(env["owner"].get(f"{API}/fd-bg/fd/{env['A']['id']}"))
    assert fd["position"]["principal_remaining"] == 700 and fd["position"]["interest_received"] == 10
    assert fd["fd"]["principal_remaining"] == 700 and fd["fd"]["status"] == "ACTIVE" and fd["fd"]["interest_earned"] == 10
    assert one("fd_income", env["A2"]["id"], "source_cash_movement_id")["checked_status"] == "rejected"
    assert any(m["id"] == env["A2"]["id"] for m in fd["cash_movements"])   # still listed, named Rejected


def test_reversed_release_not_rejected_rejected_reversal_brings_it_back(env):
    assert env["b1_reject"].status_code == 409 and "reverse" in env["b1_reject"].text
    ok(env["answers"][(2, "R1")])
    fd = ok(env["owner"].get(f"{API}/fd-bg/fd/{env['B']['id']}"))
    assert fd["position"]["principal_remaining"] == 200 and fd["fd"]["principal_remaining"] == 200


def test_rejected_fd_counts_nowhere_and_edit_brings_it_back(env):
    owner, c = env["owner"], env["C"]
    ok(env["answers"][(2, "C")])
    now = ok(owner.get(f"{API}/fd-bg/intent-summary"))
    # C 400 out, A back to 700 (+200), B down to 200 (-300)
    assert round(env["mid"]["running_fd"]["amount"] - now["running_fd"]["amount"], 2) == 500
    r = owner.post(f"{API}/source-actions/fd_master/{c['id']}", json={"action": "release", "date": TODAY, "reason": "TEST iter393", "amount": 100})
    assert r.status_code == 409
    r = owner.post(f"{API}/fd-bg/fd/{c['id']}/close", json={"amount_received": 400, "interest_earned": 0, "close_date": TODAY})
    assert r.status_code == 409 and "Edit" in r.text
    ok(owner.put(f"{API}/fd-bg/fd/{c['id']}", json={"site_id": env["site"], "bank_account_id": env["bank"], "fd_number": c["fd_number"], "principal_amount": 450,
                                                     "start_date": TODAY, "maturity_date": LATER, "funding_basis": "funded"}))
    assert one("fd_master", c["id"])["checked_status"] == "unchecked"
    assert round(ok(owner.get(f"{API}/fd-bg/intent-summary"))["running_fd"]["amount"] - now["running_fd"]["amount"], 2) == 450


def test_fd_behind_a_running_bg_waits(env):
    assert env["answers"][(2, "D")].status_code == 409 and "giravi" in env["answers"][(2, "D")].text
    assert one("fd_master", env["D"]["id"])["checked_status"] == "flagged"


def test_rejected_bg_and_charge(env):
    owner, e1 = env["owner"], env["E1"]
    ok(env["answers"][(2, "E1")]), ok(env["answers"][(2, "E1c2")])
    assert one("bg_master", e1["id"])["checked_status"] == "rejected"
    assert one("bg_master", e1["id"])["total_charges"] == 59                # E1c1 (50 + 9) stands, E1c2 out
    assert one("bg_expenses", env["E1c2"]["id"], "bg_charge_id")["checked_status"] == "rejected"
    free = ok(owner.get(f"{API}/fd-bg/free-fds", params={"site_id": env["site"]}))["fds"]
    assert any(f["id"] == env["E"]["id"] for f in free)                      # its FD is free again
    report = ok(owner.get(f"{API}/fd-bg-reports/bg-charges", params={"keyword": TAG}))["sections"]
    assert all(r["source_id"] != e1["id"] for r in report["positions"])
    charges = {c["event_id"] for c in report["period_charges"]}
    assert env["E1c1"]["id"] in charges and env["E1c2"]["id"] not in charges
    now = ok(owner.get(f"{API}/fd-bg/intent-summary"))
    assert round(env["mid"]["running_bg"]["amount"] - now["running_bg"]["amount"], 2) == 150   # E1 250 out, F1 100 runs again
    assert owner.post(f"{API}/fd-bg/bg/{e1['id']}/close").status_code == 409
    assert owner.post(f"{API}/fd-bg/bg/{e1['id']}/charges", json={"charge_date": TODAY, "charge_type": "OTHER", "amount": 1}).status_code == 409
    ok(owner.put(f"{API}/fd-bg/bg/{e1['id']}", json={"site_id": env["site"], "bg_number": e1["bg_number"], "bank_account_id": env["bank"], "bg_amount": 260,
                                                      "issue_date": TODAY, "expiry_date": LATER, "linked_fd_id": env["E"]["id"], "purpose_id": env["tender"]}))
    assert one("bg_master", e1["id"])["checked_status"] == "unchecked"
    free = ok(owner.get(f"{API}/fd-bg/free-fds", params={"site_id": env["site"]}))["fds"]
    assert all(f["id"] != env["E"]["id"] for f in free)


def test_rejected_bg_close_runs_again_or_waits(env):
    ok(env["answers"][(2, "F1")])
    f1 = one("bg_master", env["F1"]["id"])
    assert f1["status"] == "ACTIVE" and f1["checked_status"] == "unchecked" and len(f1["rejected_closes"]) == 1 and not f1.get("closed_at")
    free = ok(env["owner"].get(f"{API}/fd-bg/free-fds", params={"site_id": env["site"]}))["fds"]
    assert all(f["id"] != env["F"]["id"] for f in free)
    assert env["answers"][(2, "G1")].status_code == 409 and "rukta" in env["answers"][(2, "G1")].text
    g1 = one("bg_master", env["G1"]["id"])
    assert g1["status"] == "CLOSED" and g1["checked_status"] == "flagged"


def test_waiting_entries_can_still_be_approved(env):
    for module, key in (("fd_cash_movements", "A1"), ("fd_master", "D"), ("bg_master", "G1")):
        ok(verify(env["second"], module, env[key]["id"], "checked", "approve after test"))


def test_opening_balance_fd_final_reject_refused():
    import asyncio
    from dotenv import load_dotenv
    from fastapi import HTTPException
    load_dotenv("/app/backend/.env")
    import fdbg_rejects

    async def go():
        try:
            await fdbg_rejects.guard({"company_id": "none"}, "fd_master", {"id": "none", "funding_basis": "opening_balance"},
                                     fdbg_rejects.REJECTED, fdbg_rejects.REJECTED)
        except HTTPException as error:
            return error
    error = asyncio.run(go())
    assert error is not None and error.status_code == 409 and error.detail == fdbg_rejects.FD_OPENING
