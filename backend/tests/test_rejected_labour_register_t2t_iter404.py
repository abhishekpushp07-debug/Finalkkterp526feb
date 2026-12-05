"""Iter 404 (T2T, independent): Phase 3 Labour Register Rejected rule edge cases in ST7301.
Cancel of a Rejected entry, no-right user, first checker cannot give the final word, mixed register bill (one Rejected) refused with
nothing claimed, haazri today leaves Rejected out, Rejected theka entry then Edit counts again in progress (then cancelled)."""
import time
import uuid
from datetime import date, timedelta

import pytest

from auth_session_helper import BASE_URL, login_session
from test_rejected_openings_iter396 import call, ok, one

API = f"{BASE_URL}/api"
LR = f"{API}/labour-register"
TAG = f"T404{uuid.uuid4().hex[:5].upper()}"
TODAY = date.today().isoformat()
D1 = (date.today() - timedelta(days=4)).isoformat()


def round_of(person, plan):
    """plan = {entry_id: checked_status}; open all, wait 31 s, verify all."""
    sid = f"t404 {TAG} {uuid.uuid4()}"
    for i in plan:
        ok(call(person.post, f"{API}/checking/labour_register/{i}/open", json={"page_session_id": sid}))
    time.sleep(31)
    return {i: call(person.post, f"{API}/checking/labour_register/{i}/verify",
                    json={"checked_status": st, "checkbox_confirmed": True, "comment": f"TEST {TAG} {st}"}) for i, st in plan.items()}


def progress(s, site, theka):
    return next(t for t in ok(call(s.get, f"{LR}/subcontracts/site/{site}"))["thekas"] if t["id"] == theka)["progress"]


def haazri_party(s, site_id, party_id):
    data = ok(call(s.get, f"{LR}/haazri/today"))
    site = next((x for x in data["sites"] if x.get("site_id") == site_id or x.get("site_name") == "S1 Site"), None)
    assert site is not None, list(data["sites"])[:3]
    return next((c for c in site.get("contractors", []) if c["party_id"] == party_id), None)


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

    def entry(day, full, rate=700):
        return ok(call(s.post, f"{LR}/entries", json={"entry_date": day, "site_id": site["id"], "party_id": party["id"], "charge_on": "attendance",
                                                     "remarks": f"TEST {TAG}", "attendance": [{"item_id": item["id"], "day_type": "full", "count": full, "rate": rate}]}))["entry"]
    a, b, c, h = entry(D1, 1), entry(D1, 2), entry(D1, 3), entry(TODAY, 4)   # a: Rejected->cancel; b Rejected + c live: mixed bill; h: haazri today
    h_made = haazri_party(s, site["id"], party["id"])
    sw = f"{API}/masters/site-works"
    psite = next(x for x in ok(call(s.get, f"{sw}/sites"))["sites"] if x["name"] == "TEST P13 Photo Site")
    ramesh = next(x for x in ok(call(s.get, f"{LR}/contractors"))["contractors"] if x["name"] == "Ramesh hz24270")
    work = next(w for w in ok(call(s.get, sw, params={"site_id": psite["id"]}))["works"] if w["name"] == "TEST S5 Fixture Work")
    theka = next(t for t in ok(call(s.get, f"{LR}/subcontracts/site/{psite['id']}"))["thekas"] if t["work_id"] == work["id"] and t["party_id"] == ramesh["id"])
    svc = ramesh["services"][0]
    t_body = {"entry_date": TODAY, "site_id": psite["id"], "party_id": ramesh["id"], "work_id": work["id"], "remarks": f"TEST {TAG}",
              "work": [{"item_id": svc["item_id"], "unit": svc["units"][0], "quantity": 3, "rate": 1}]}
    before = progress(s, psite["id"], theka["id"])
    t = ok(call(s.post, f"{LR}/entries", json=t_body))["entry"]
    made = progress(s, psite["id"], theka["id"])
    r1 = round_of(first, {a["id"]: "rejected", b["id"]: "rejected", h["id"]: "rejected", t["id"]: "rejected", c["id"]: "checked"})
    # first checker tries to give the final word himself (must be refused)
    self_final = call(first.post, f"{API}/checking/labour_register/{a['id']}/verify",
                      json={"checked_status": "rejected", "checkbox_confirmed": True, "comment": f"TEST {TAG} self final"})
    self_final_doc = one("labour_register", a["id"])
    r2 = round_of(second, {a["id"]: "rejected", b["id"]: "rejected", h["id"]: "rejected", t["id"]: "rejected"})
    fx = dict(s=s, first=first, second=second, site=site, party=party, item=item, a=a, b=b, c=c, h=h, h_made=h_made, psite=psite, ramesh=ramesh,
              theka=theka, t=t, t_body=t_body, before=before, made=made, r1=r1, r2=r2, self_final=self_final, self_final_doc=self_final_doc)
    yield fx
    for key in ("t", "b", "c", "h"):
        doc = one("labour_register", fx[key]["id"])
        if doc and doc.get("status") == "active" and not doc.get("bill_id"):
            call(s.post, f"{LR}/entries/{doc['id']}/cancel", json={"reason": f"TEST {TAG} cleanup"})


def totals(env):
    return ok(call(env["s"].get, f"{LR}/entries", params={"party_id": env["party"]["id"], "status": "active"}))


def test_rounds(env):
    for k in ("a", "b", "h", "t"):
        r = env["r1"][env[k]["id"]]
        assert r.status_code == 200 and r.json()["checked_status"] == "flagged", (k, r.text[:300])
        r = env["r2"][env[k]["id"]]
        assert r.status_code == 200 and r.json()["checked_status"] == "rejected", (k, r.text[:300])
    assert env["r1"][env["c"]["id"]].status_code == 200 and one("labour_register", env["c"]["id"])["checked_status"] == "checked"


def test_first_checker_cannot_give_final_word(env):
    assert env["self_final"].status_code in (400, 403, 409), env["self_final"].text[:300]
    assert env["self_final_doc"]["checked_status"] == "flagged"


def test_no_right_user_blocked(env):
    sup = login_session("ST7301", "9111107302")
    r = call(sup.get, f"{LR}/entries", params={"party_id": env["party"]["id"]})
    assert r.status_code == 403 or ok(r)["entries"] == [], r.text[:300]
    r = call(sup.post, f"{API}/checking/labour_register/{env['b']['id']}/open", json={"page_session_id": f"t404 {TAG} sup"})
    assert r.status_code in (403, 404), r.text[:300]
    r = call(sup.put, f"{LR}/entries/{env['b']['id']}", json={"entry_date": D1, "site_id": env["site"]["id"], "party_id": env["party"]["id"],
                                                             "charge_on": "attendance", "remarks": "x", "reason": "TEST no right",
                                                             "attendance": [{"item_id": env["item"]["id"], "day_type": "full", "count": 2, "rate": 700}]})
    assert r.status_code in (403, 404), r.text[:300]
    assert one("labour_register", env["b"]["id"])["checked_status"] == "rejected"


def test_mixed_bill_refused_nothing_claimed(env):
    s = env["s"]
    r = call(s.post, f"{LR}/bill", json={"site_id": env["site"]["id"], "party_id": env["party"]["id"], "entry_ids": [env["b"]["id"], env["c"]["id"]],
                                         "bill_date": TODAY, "remarks": f"TEST {TAG}"})
    assert r.status_code == 409 and "Rejected" in r.text, r.text[:300]
    for k in ("b", "c"):
        assert not one("labour_register", env[k]["id"]).get("bill_id"), k
    unbilled = ok(call(s.get, f"{LR}/entries", params={"party_id": env["party"]["id"], "billed": "false"}))
    assert {e["id"] for e in unbilled["entries"]} == {env["c"]["id"]}
    assert unbilled["totals"]["unbilled"] == 2100


def test_totals_and_reports(env):
    got = totals(env)
    assert {e["id"] for e in got["entries"]} == {env[k]["id"] for k in ("a", "b", "c", "h")}
    named = {e["id"]: e.get("checked_status") for e in got["entries"]}
    assert named[env["b"]["id"]] == "rejected"
    t = got["totals"]
    assert (t["entries"], t["amount"], t["unbilled"], t["rejected"]) == (1, 2100, 2100, 3), t
    rep = ok(call(env["s"].get, f"{LR}/contractor-report", params={"month": TODAY[:7], "party_id": env["party"]["id"]}))
    rows = [r for r in rep["rows"] if r["party_id"] == env["party"]["id"]]
    want = 2100 if D1[:7] == TODAY[:7] else 0
    assert sum(r["amount"] for r in rows) == want, rows


def test_haazri_today_leaves_rejected_out(env):
    assert env["h_made"] is not None and env["h_made"]["headcount"] == 4, env["h_made"]
    assert haazri_party(env["s"], env["site"]["id"], env["party"]["id"]) is None


def test_cancel_rejected_entry(env):
    s, a = env["s"], env["a"]
    r = call(s.post, f"{LR}/entries/{a['id']}/cancel", json={"reason": f"TEST {TAG} cancel rejected"})
    assert r.status_code == 200, r.text[:300]
    doc = one("labour_register", a["id"])
    assert doc["status"] == "cancelled"
    t = ok(call(s.get, f"{LR}/entries", params={"party_id": env["party"]["id"]}))["totals"]
    assert (t["entries"], t["amount"], t["cancelled"], t["rejected"]) == (1, 2100, 1, 2), t


def test_rejected_theka_then_edit_counts_again(env):
    s, psite, theka = env["s"], env["psite"]["id"], env["theka"]["id"]
    assert env["made"]["entries"] == env["before"]["entries"] + 1
    assert progress(s, psite, theka) == env["before"]
    got = ok(call(s.put, f"{LR}/entries/{env['t']['id']}", json={**env["t_body"], "reason": "TEST resend theka"}))["entry"]
    assert got["checked_status"] == "unchecked" and not got.get("flagged_by")
    assert got["edits"][-1]["was_status"] == "rejected"
    assert progress(s, psite, theka) == env["made"]
    billable = ok(call(s.get, f"{LR}/subcontract-bills/billable", params={"site_id": psite, "party_id": env["ramesh"]["id"]}))
    assert env["t"]["id"] in {e["id"] for th in billable["thekas"] for e in th["entries"]}
    # live unchanged edit still 409
    r = call(s.put, f"{LR}/entries/{env['t']['id']}", json={**env["t_body"], "reason": "TEST same"})
    assert r.status_code == 409 and "Kuch badla nahi" in r.text, r.text[:300]
