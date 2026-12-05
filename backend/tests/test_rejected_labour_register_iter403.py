"""Iter 403: Phase 3 Labour Register Rejected rule (ST7301; ~2 min, two 31 s Checking rounds). A final Rejected register entry stays
in the register (named Rejected) but counts in no total, Bill baaki, contractor report or Subcontract progress / report and is never
put on a bill. An entry already on a bill waits (409, the bill is Rejected instead). Edit sends it back to Checking (even unchanged).
Subcontract part uses the kept fixture work 'TEST S5 Fixture Work' (Ramesh hz24270, TEST P13 Photo Site); its TEST entries are cancelled."""
import time
import uuid
from datetime import date, timedelta

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_openings_iter396 import call, ok, one

API = f"{BASE_URL}/api"
LR = f"{API}/labour-register"
TAG = f"T403{uuid.uuid4().hex[:5].upper()}"
D1, D2 = (date.today() - timedelta(days=3)).isoformat(), (date.today() - timedelta(days=2)).isoformat()
MONTH = D2[:7]


def review(person, ids, status):
    sid = f"t403 {TAG} {uuid.uuid4()}"
    for i in ids:
        ok(call(person.post, f"{API}/checking/labour_register/{i}/open", json={"page_session_id": sid}))
    time.sleep(31)
    return {i: call(person.post, f"{API}/checking/labour_register/{i}/verify", json={"checked_status": status, "checkbox_confirmed": True,
                                                                                  "comment": f"TEST {TAG} {status}"}) for i in ids}


def listed(s, party, **params):
    return ok(call(s.get, f"{LR}/entries", params={"party_id": party, **params}))


def progress(s, site, theka):
    return next(t for t in ok(call(s.get, f"{LR}/subcontracts/site/{site}"))["thekas"] if t["id"] == theka)["progress"]


def billable_ids(s, site, party):
    data = ok(call(s.get, f"{LR}/subcontract-bills/billable", params={"site_id": site, "party_id": party}))
    return {e["id"] for t in data["thekas"] for e in t["entries"]}


@pytest.fixture(scope="module")
def env():
    s = login_session("ST7301", "9111107301")
    first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
    unit = next(u for u in ok(call(s.get, f"{API}/masters/units"))["units"] if u.get("status", "active") == "active")
    cat = ok(call(s.post, f"{API}/masters/item-categories", json={"name": f"Kaam {TAG}", "kind": "service", "unit_ids": [unit["id"]]}))["category"]
    item = ok(call(s.post, f"{API}/items", json={"name": f"Beldar {TAG}", "category_id": cat["id"]}))["item"]
    party = ok(call(s.post, f"{API}/parties", json={"name": f"TEST Thekedar {TAG}", "party_type": "labour_contractor", "item_category_ids": [cat["id"]],
                                                 "opening_balance": 0, "opening_balance_type": "cr"}))["party"]
    site = next(x for x in ok(call(s.get, f"{API}/sites"))["sites"] if x["name"] == "S1 Site")

    def entry(day, full, rate=600):
        return ok(call(s.post, f"{LR}/entries", json={"entry_date": day, "site_id": site["id"], "party_id": party["id"], "charge_on": "attendance",
                                                     "remarks": f"TEST {TAG}", "attendance": [{"item_id": item["id"], "day_type": "full", "count": full, "rate": rate}]}))["entry"]
    e1, e2, e3 = entry(D1, 2), entry(D2, 3), entry(D2, 1)                       # 1200 rejected; 1800 billed (waits); 600 rejected then Edit
    e4 = entry(D2, 1, rate=500)                                                 # left final Rejected (snapshot twin)
    bill = ok(call(s.post, f"{LR}/bill", json={"site_id": site["id"], "party_id": party["id"], "entry_ids": [e2["id"]], "bill_date": D2,
                                              "remarks": f"TEST {TAG}"}))["bill"]
    # subcontract (theka) entry on the kept fixture work
    sw = f"{API}/masters/site-works"
    psite = next(x for x in ok(call(s.get, f"{sw}/sites"))["sites"] if x["name"] == "TEST P13 Photo Site")
    ramesh = next(c for c in ok(call(s.get, f"{LR}/contractors"))["contractors"] if c["name"] == "Ramesh hz24270")
    work = next(w for w in ok(call(s.get, sw, params={"site_id": psite["id"]}))["works"] if w["name"] == "TEST S5 Fixture Work")
    theka = next(t for t in ok(call(s.get, f"{LR}/subcontracts/site/{psite['id']}"))["thekas"] if t["work_id"] == work["id"] and t["party_id"] == ramesh["id"])
    w_svc = ramesh["services"][0]
    before = progress(s, psite["id"], theka["id"])
    t1 = ok(call(s.post, f"{LR}/entries", json={"entry_date": date.today().isoformat(), "site_id": psite["id"], "party_id": ramesh["id"], "work_id": work["id"],
                                               "remarks": f"TEST {TAG}", "work": [{"item_id": w_svc["item_id"], "unit": w_svc["units"][0], "quantity": 2, "rate": 1}]}))["entry"]
    made = progress(s, psite["id"], theka["id"])
    ids = [e1["id"], e2["id"], e3["id"], t1["id"], e4["id"]]
    first_round = review(first, ids, "rejected")
    second_round = review(second, ids, "rejected")
    fx = dict(s=s, first=first, second=second, site=site, party=party, item=item, e1=e1, e2=e2, e3=e3, e4=e4, bill=bill, psite=psite, ramesh=ramesh,
              theka=theka, t1=t1, before=before, made=made, first_round=first_round, second_round=second_round)
    yield fx
    doc = one("labour_register", t1["id"])
    if doc and doc.get("status") == "active" and not doc.get("bill_id"):
        call(s.post, f"{LR}/entries/{t1['id']}/cancel", json={"reason": f"TEST {TAG} cleanup"})


def test_first_reject_is_second_opinion_and_billed_entry_waits(env):
    for key in ("e1", "e2", "e3", "t1", "e4"):
        r = env["first_round"][env[key]["id"]]
        assert r.status_code == 200 and r.json()["checked_status"] == "flagged", (key, r.text[:300])
    for key in ("e1", "e3", "t1", "e4"):
        r = env["second_round"][env[key]["id"]]
        assert r.status_code == 200 and r.json()["checked_status"] == "rejected", (key, r.text[:300])
    wait = env["second_round"][env["e2"]["id"]]
    assert wait.status_code == 409 and "Final Reject tab tak ruka" in wait.text and env["bill"]["bill_no"] in wait.text, wait.text[:300]
    assert one("labour_register", env["e2"]["id"])["checked_status"] == "flagged"


def test_rejected_entries_stay_listed_but_count_nowhere(env):
    s, party = env["s"], env["party"]["id"]
    got = listed(s, party, status="active")
    assert {e["id"] for e in got["entries"]} == {env[k]["id"] for k in ("e1", "e2", "e3", "e4")}             # still in the register
    t = got["totals"]
    assert (t["entries"], t["amount"], t["billed"], t["unbilled"], t["rejected"]) == (1, 1800, 1800, 0, 3), t
    assert listed(s, party, billed="false")["entries"] == []                                              # never "Bill baaki"
    month = ok(call(s.get, f"{LR}/month", params={"site_id": env["site"]["id"], "month": MONTH, "party_id": party}))
    day1 = next(d for d in month["days"] if d["date"] == D1)
    assert day1["amount"] == 0 and day1["count"] == 0 and [e["id"] for e in day1["entries"]] == [env["e1"]["id"]]
    report = ok(call(s.get, f"{LR}/contractor-report", params={"month": MONTH, "party_id": party}))
    rows = [r for r in report["rows"] if r["party_id"] == party]
    assert sum(r["amount"] for r in rows) == 1800 and sum(r["unbilled"] for r in rows) == 0, rows


def test_rejected_entry_is_never_billed(env):
    s = env["s"]
    r = call(s.post, f"{LR}/bill", json={"site_id": env["site"]["id"], "party_id": env["party"]["id"], "entry_ids": [env["e1"]["id"]], "bill_date": D2})
    assert r.status_code == 409 and "Rejected" in r.text, r.text[:300]
    assert not one("labour_register", env["e1"]["id"]).get("bill_id")


def test_rejected_theka_entry_leaves_progress_and_billing(env):
    s, psite, theka = env["s"], env["psite"]["id"], env["theka"]["id"]
    assert env["made"]["entries"] == env["before"]["entries"] + 1
    assert progress(s, psite, theka) == env["before"]
    assert env["t1"]["id"] not in billable_ids(s, psite, env["ramesh"]["id"])
    r = call(s.post, f"{LR}/subcontract-bills/preview", json={"site_id": psite, "party_id": env["ramesh"]["id"], "bill_date": date.today().isoformat(),
                                                             "entry_ids": [env["t1"]["id"]], "remarks": f"TEST {TAG}"})
    assert r.status_code == 409, r.text[:300]


def test_edit_sends_a_rejected_entry_back(env):
    s, e3, e1 = env["s"], env["e3"], env["e1"]
    body = {"entry_date": e3["entry_date"], "site_id": env["site"]["id"], "party_id": env["party"]["id"], "charge_on": "attendance",
            "remarks": f"TEST {TAG}", "attendance": [{"item_id": env["item"]["id"], "day_type": "full", "count": 1, "rate": 600}], "reason": "TEST resend"}
    got = ok(call(s.put, f"{LR}/entries/{e3['id']}", json=body))["entry"]                                  # unchanged: allowed when Rejected
    assert got["checked_status"] == "unchecked" and not got.get("flagged_by") and not got.get("checked_by")
    assert [e["id"] for e in listed(s, env["party"]["id"], billed="false")["entries"]] == [e3["id"]]
    bill = ok(call(s.post, f"{LR}/bill", json={"site_id": env["site"]["id"], "party_id": env["party"]["id"], "entry_ids": [e3["id"]], "bill_date": D2,
                                              "remarks": f"TEST {TAG} after edit"}))["bill"]
    assert bill["total_amount"] == 600
    body = {**body, "entry_date": e1["entry_date"], "attendance": [{"item_id": env["item"]["id"], "day_type": "full", "count": 3, "rate": 600}]}
    got = ok(call(s.put, f"{LR}/entries/{e1['id']}", json=body))["entry"]
    assert got["checked_status"] == "unchecked" and got["total_amount"] == 1800
    t = listed(s, env["party"]["id"], status="active")["totals"]
    assert (t["entries"], t["amount"], t["rejected"]) == (3, 4200, 1), t
    unchanged = call(s.put, f"{LR}/entries/{e1['id']}", json=body)
    assert unchanged.status_code == 409 and "Kuch badla nahi" in unchanged.text                       # a live entry still needs a change


def test_waiting_entry_is_checked_after_test(env):
    r = call(env["second"].post, f"{API}/checking/labour_register/{env['e2']['id']}/verify",
             json={"checked_status": "checked", "checkbox_confirmed": True, "comment": f"TEST {TAG} approve after test"})
    assert r.status_code == 200, r.text[:300]
