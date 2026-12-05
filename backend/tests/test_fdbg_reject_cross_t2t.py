"""T2T: independent cross-face checks of the Phase 3 FD / BG Rejected rule (ST7301 'S1 Site', NEW TEST data, fd/bg numbers 'T2T...').

K: FD 800, release K1 300+6 (pending), closure K2 500+4 -> K2 final Rejected: FD back to ACTIVE with 500 left, K2 + its interest out.
L: FD 1000, release L1 600, reversal LR, then BG LB lien 800 -> rejecting LR would break the lien: 409 rukta/lien, LR stays flagged.
Q: FD 500, BG Q1 closed, then release 300 from Q -> Q1's close Reject waits (FD no longer covers the lien): 409 rukta.
M: FD 700 final Rejected (bank debit / FD asset out; no BG can stand on it). S: FD 200 only first-rejected (2nd Opinion) -> still counts.
N: FD 600 + BG N1 400 (final Rejected) with charges N1c1 30+5.4 (pending, counts) and N1c2 20 (Rejected).
P: FD 300 + BG P1 closed, close final Rejected -> P1 runs again."""
import json
import time
import uuid
from datetime import date, timedelta

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_stock_iter370 import TODAY, _db

API = f"{BASE_URL}/api"
TAG = "T2T" + uuid.uuid4().hex[:5].upper()
LATER = (date.fromisoformat(TODAY) + timedelta(days=365)).isoformat()


def ok(r):
    assert r.status_code == 200, f"{r.status_code} {r.text[:300]}"
    return r.json()


def call(fn, *a, **k):
    for _ in range(3):  # preview edge 'Worker error' never reached the app
        r = fn(*a, **k)
        if not (r.status_code >= 500 and "Worker error" in r.text):
            return r
        time.sleep(2)
    return r


def one(coll, ident, key="id"):
    return _db(lambda db: db[coll].find_one({key: ident}, {"_id": 0}))


def verify(person, module, eid, status="rejected"):
    return call(person.post, f"{API}/checking/{module}/{eid}/verify",
                json={"checked_status": status, "checkbox_confirmed": True, "comment": f"TEST {TAG} {status}"})


@pytest.fixture(scope="module")
def env():
    owner = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    sites = ok(owner.get(f"{API}/sites", params={"limit": 50}))
    site = next(s for s in (sites.get("sites") or sites.get("data") or sites) if s["name"] == "S1 Site")["id"]
    bank = ok(owner.get(f"{API}/bank-accounts", params={"limit": 200}))["accounts"][0]["id"]
    tender = ok(owner.get(f"{API}/fd-bg/purposes"))["purposes"][0]["id"]

    def fd(name, amount, basis="funded"):
        return ok(call(owner.post, f"{API}/fd-bg/fd", json={"site_id": site, "bank_account_id": bank, "fd_number": f"{TAG}{name}", "principal_amount": amount,
                                                             "start_date": TODAY, "maturity_date": LATER, "funding_basis": basis}))["fd"]

    def bg(name, fd_id, amount, lien=None):
        body = {"site_id": site, "bg_number": f"{TAG}{name}", "bank_account_id": bank, "bg_amount": amount, "issue_date": TODAY,
                "expiry_date": LATER, "linked_fd_id": fd_id, "purpose_id": tender}
        if lien is not None:
            body["lien_amount"] = lien
        return ok(call(owner.post, f"{API}/fd-bg/bg", json=body))["bg"]

    def act(fd_id, action, **extra):
        return ok(call(owner.post, f"{API}/source-actions/fd_master/{fd_id}", json={"action": action, "date": TODAY, "reason": f"TEST {TAG}", **extra}))["result"]

    def charge(bg_id, kind, amount, gst=0):
        return ok(call(owner.post, f"{API}/fd-bg/bg/{bg_id}/charges", json={"charge_date": TODAY, "charge_type": kind, "amount": amount, "gst_amount": gst,
                                                                             "remarks": f"TEST {TAG}"}))["charge"]

    fx = {"owner": owner, "second": second, "site": site, "bank": bank, "tender": tender}
    fx["K"] = fd("K", 800)
    fx["K1"] = act(fx["K"]["id"], "release", amount=300, interest=6)["cash_movement"]
    fx["K2"] = act(fx["K"]["id"], "release", amount=500, interest=4)["cash_movement"]
    fx["L"] = fd("L", 1000)
    fx["L1"] = act(fx["L"]["id"], "release", amount=600)["cash_movement"]
    fx["LR"] = act(fx["L"]["id"], "reverse_release", target_id=fx["L1"]["id"])["cash_movement"]
    fx["LB"] = bg("LB", fx["L"]["id"], 700, lien=800)
    fx["Q"] = fd("Q", 500)
    fx["Q1"] = bg("Q1", fx["Q"]["id"], 100)
    ok(call(owner.post, f"{API}/fd-bg/bg/{fx['Q1']['id']}/close"))
    fx["Qr"] = act(fx["Q"]["id"], "release", amount=300)["cash_movement"]
    fx["M"] = fd("M", 700)
    fx["S"] = fd("S", 200)
    fx["N"] = fd("N", 600)
    fx["N1"] = bg("N1", fx["N"]["id"], 400)
    fx["N1c1"], fx["N1c2"] = charge(fx["N1"]["id"], "COMMISSION", 30, 5.4), charge(fx["N1"]["id"], "STAMP", 20)
    fx["P"] = fd("P", 300)
    fx["P1"] = bg("P1", fx["P"]["id"], 150)
    ok(call(owner.post, f"{API}/fd-bg/bg/{fx['P1']['id']}/close"))
    fx["mid"] = ok(owner.get(f"{API}/fd-bg/intent-summary"))
    picks = [("fd_cash_movements", "K2"), ("fd_cash_movements", "LR"), ("bg_master", "Q1"), ("fd_master", "M"),
             ("bg_master", "N1"), ("bg_charges", "N1c2"), ("bg_master", "P1")]
    fx["answers"] = {}
    for person, round_ in ((first, 1), (second, 2)):
        sid = str(uuid.uuid4())
        mine = picks + ([("fd_master", "S")] if round_ == 1 else [])
        for module, key in mine:
            ok(call(person.post, f"{API}/checking/{module}/{fx[key]['id']}/open", json={"page_session_id": sid}))
        time.sleep(31)
        for module, key in mine:
            fx["answers"][(round_, key)] = verify(person, module, fx[key]["id"])
    json.dump({k: v["id"] for k, v in fx.items() if isinstance(v, dict) and "id" in v} | {"TAG": TAG},
              open("/app/test_reports/fdbg_t2t_ids.json", "w"), indent=1)
    return fx


def ids(rows, *keys):
    return {r.get(k) for r in rows for k in keys}


def test_first_round_all_go_to_second_opinion(env):
    for key in ("K2", "LR", "Q1", "M", "N1", "N1c2", "P1", "S"):
        assert env["answers"][(1, key)].status_code == 200, (key, env["answers"][(1, key)].text[:200])
    assert one("fd_master", env["S"]["id"])["checked_status"] == "flagged"


def test_rejected_closure_brings_fd_back_to_active(env):
    ok(env["answers"][(2, "K2")])
    data = ok(env["owner"].get(f"{API}/fd-bg/fd/{env['K']['id']}"))
    fd = data["fd"]
    assert fd["status"] == "ACTIVE" and fd["principal_remaining"] == 500 and fd["interest_earned"] == 6, fd
    assert fd["amount_received"] == 306 and not fd.get("close_date") and not fd.get("closure_cash_id"), fd
    assert one("fd_cash_movements", env["K2"]["id"])["checked_status"] == "rejected"
    assert one("fd_income", env["K2"]["id"], "source_cash_movement_id")["checked_status"] == "rejected"
    assert one("fd_income", env["K1"]["id"], "source_cash_movement_id")["checked_status"] == "unchecked"
    assert env["K2"]["id"] in ids(data["cash_movements"], "id")    # still listed


def test_reversal_reject_that_breaks_lien_waits(env):
    r = env["answers"][(2, "LR")]
    assert r.status_code == 409 and "rukta" in r.text and "lien" in r.text, r.text[:300]
    assert one("fd_cash_movements", env["LR"]["id"])["checked_status"] == "flagged"
    assert one("fd_master", env["L"]["id"])["principal_remaining"] == 1000


def test_bg_close_reject_waits_when_fd_no_longer_covers(env):
    r = env["answers"][(2, "Q1")]
    assert r.status_code == 409 and "rukta" in r.text, r.text[:300]
    q1 = one("bg_master", env["Q1"]["id"])
    assert q1["status"] == "CLOSED" and q1["checked_status"] == "flagged" and not q1.get("rejected_closes")


def test_rejected_bg_close_runs_again(env):
    ok(env["answers"][(2, "P1")])
    p1 = one("bg_master", env["P1"]["id"])
    assert p1["status"] == "ACTIVE" and p1["checked_status"] == "unchecked" and not p1.get("closed_at")
    assert len(p1["rejected_closes"]) == 1 and p1["rejected_closes"][0]["rejected_by_name"]


def test_rejected_fd_and_bg_and_charge_decisions(env):
    for key in ("M", "N1", "N1c2"):
        ok(env["answers"][(2, key)])
    assert one("fd_master", env["M"]["id"])["checked_status"] == "rejected"
    n1 = one("bg_master", env["N1"]["id"])
    assert n1["checked_status"] == "rejected" and n1["total_charges"] == 35.4, n1.get("total_charges")
    assert one("bg_expenses", env["N1c2"]["id"], "bg_charge_id")["checked_status"] == "rejected"
    assert one("bg_expenses", env["N1c1"]["id"], "bg_charge_id")["checked_status"] != "rejected"


def test_bank_book_excludes_rejected_keeps_pending_and_second_opinion(env):
    book = ok(call(env["owner"].get, f"{API}/reports/bank-book", params={"bank_account_id": env["bank"], "from_date": TODAY, "to_date": TODAY}))
    seen = ids(book["sections"]["entries"], "source_id", "event_id")
    for key in ("M", "K2", "N1c2"):
        assert env[key]["id"] not in seen, key
    for key in ("K", "K1", "S", "N", "N1c1", "L1", "LR", "P"):
        assert env[key]["id"] in seen, key


def test_fd_reports_exclude_rejected(env):
    owner = env["owner"]
    for name in ("fd-summary", "fd-ledger"):
        sec = ok(call(owner.get, f"{API}/fd-bg-reports/{name}", params={"keyword": TAG}))["sections"]
        pos = {p["source_id"]: p for p in sec["positions"]}
        assert env["M"]["id"] not in pos and env["S"]["id"] in pos and env["K"]["id"] in pos, name
        assert pos[env["K"]["id"]]["funded_principal_remaining"] == 500, pos[env["K"]["id"]]
        moves = ids(sec["period_cash_movements"], "event_id", "source_id", "id")
        assert env["K2"]["id"] not in moves and env["K1"]["id"] in moves, (name, moves)


def test_bg_reports_exclude_rejected(env):
    owner = env["owner"]
    sec = ok(call(owner.get, f"{API}/fd-bg-reports/bg-summary", params={"keyword": TAG}))["sections"]
    pos = ids(sec["positions"], "source_id")
    assert env["N1"]["id"] not in pos and env["P1"]["id"] in pos and env["LB"]["id"] in pos, pos
    sec = ok(call(owner.get, f"{API}/fd-bg-reports/bg-charges", params={"keyword": TAG}))["sections"]
    ch = ids(sec["period_charges"], "event_id")
    assert env["N1c1"]["id"] in ch and env["N1c2"]["id"] not in ch, ch


def test_free_fds_card_blocks_intent_summary(env):
    owner = env["owner"]
    free = ids(ok(owner.get(f"{API}/fd-bg/free-fds", params={"site_id": env["site"]}))["fds"], "id")
    assert env["N"]["id"] in free and env["K"]["id"] in free
    assert env["M"]["id"] not in free and env["P"]["id"] not in free and env["L"]["id"] not in free
    cards = ok(owner.get(f"{API}/fd-bg/card-blocks"))
    fds, bgs = ids(cards["fds"], "id"), ids(cards["bgs"], "id")
    assert env["M"]["id"] not in fds and env["K"]["id"] in fds and env["S"]["id"] in fds
    assert env["N1"]["id"] not in bgs and env["P1"]["id"] in bgs
    now = ok(owner.get(f"{API}/fd-bg/intent-summary"))
    assert round(now["running_fd"]["amount"] - env["mid"]["running_fd"]["amount"], 2) == -200   # K +500 back, M -700
    assert round(now["running_bg"]["amount"] - env["mid"]["running_bg"]["amount"], 2) == -250   # N1 -400, P1 +150


def test_rejected_items_still_visible_in_lists_and_checking_detail(env):
    owner = env["owner"]
    assert env["M"]["id"] in ids(ok(owner.get(f"{API}/fd-bg/fd", params={"search": TAG, "limit": 100})).get("fds", []), "id")
    bg_list = ok(owner.get(f"{API}/fd-bg/bg", params={"search": TAG, "limit": 100}))
    assert env["N1"]["id"] in ids(bg_list.get("bgs", []), "id")
    detail = ok(owner.get(f"{API}/fd-bg/bg/{env['N1']['id']}"))
    charges = detail.get("charges") or ok(owner.get(f"{API}/fd-bg/bg/{env['N1']['id']}/charges")).get("charges", [])
    assert any(c["id"] == env["N1c2"]["id"] and c["checked_status"] == "rejected" for c in charges)
    for module, key in (("fd_master", "M"), ("bg_master", "N1"), ("fd_cash_movements", "K2")):
        r = call(owner.get, f"{API}/checking/{module}/{env[key]['id']}/detail")
        assert r.status_code == 200 and "rejected" in r.text, (key, r.status_code, r.text[:200])


def test_rejected_fd_and_bg_refuse_actions(env):
    owner = env["owner"]
    r = owner.post(f"{API}/fd-bg/fd/{env['M']['id']}/close", json={"amount_received": 700, "interest_earned": 0, "close_date": TODAY})
    assert r.status_code == 409 and "Edit" in r.text
    r = owner.post(f"{API}/fd-bg/bg", json={"site_id": env["site"], "bg_number": f"{TAG}MB", "bank_account_id": env["bank"], "bg_amount": 50,
                                            "issue_date": TODAY, "expiry_date": LATER, "linked_fd_id": env["M"]["id"], "purpose_id": env["tender"]})
    assert r.status_code in (400, 409), r.text[:200]
    r = owner.post(f"{API}/fd-bg/bg/{env['N1']['id']}/close")
    assert r.status_code == 409 and "Edit" in r.text
    r = owner.post(f"{API}/fd-bg/bg/{env['N1']['id']}/charges", json={"charge_date": TODAY, "charge_type": "OTHER", "amount": 1})
    assert r.status_code == 409 and "Edit" in r.text


def test_waiting_entries_can_still_be_approved(env):
    for module, key in (("fd_cash_movements", "LR"), ("bg_master", "Q1")):
        ok(verify(env["second"], module, env[key]["id"], "checked"))
    assert one("bg_master", env["Q1"]["id"])["checked_status"] == "checked"
