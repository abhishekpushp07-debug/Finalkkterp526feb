"""Iter 423 independent edge tests for contractor deals C2-C6 (ST7301 only, TEST-named; closes / cancels / reverses what it makes)."""
import os
import sys
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(__file__))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

API = f"{BASE_URL}/api"
SW, SC, LR = f"{API}/masters/site-works", f"{API}/labour-register/subcontracts", f"{API}/labour-register"
TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
RUN = uuid.uuid4().hex[:6]


def _env(key):
    with open("/app/backend/.env") as f:
        return next(line.split("=", 1)[1].strip().strip('"') for line in f if line.startswith(key + "="))


DB = MongoClient(_env("MONGO_URL"))[_env("DB_NAME")]


def ok(r):
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture(scope="module")
def fx():
    s = login_session("ST7301", "9111107301")
    sites = s.get(f"{SW}/sites", timeout=60).json()["sites"]
    site = next(x for x in sites if x["name"] == "TEST P13 Photo Site")
    party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
    cid = DB.parties.find_one({"id": party["id"]}, {"company_id": 1})["company_id"]
    bank = DB.bank_accounts.find_one({"company_id": cid, "status": "active"}, {"_id": 0, "id": 1})
    wallet = DB.roznamcha_wallets.find_one({"company_id": cid, "name": "TEST P9 Office Cash"}, {"_id": 0, "id": 1})
    a = ok(s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": f"TEST E1 Alpha {RUN}"}, timeout=60))["deal"]
    b = ok(s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": f"TEST E1 Beta {RUN}"}, timeout=60))["deal"]
    d = {"s": s, "site": site, "party": party, "cid": cid, "bank": bank, "wallet": wallet, "a": a, "b": b,
         "entries": [], "payments": [], "spends": [], "deals": [a, b], "stages": []}
    yield d
    for eid in d["entries"]:
        s.post(f"{LR}/entries/{eid}/cancel", json={"reason": "TEST E1 khatam"}, timeout=60)
    for pid in d["payments"]:
        s.post(f"{API}/payments/{pid}/reverse", json={"reversal_date": TODAY, "reason": "TEST E1 khatam"}, timeout=60)
    for xid in d["spends"]:
        s.post(f"{API}/roznamcha/expenses/{xid}/reverse", json={"date": TODAY, "reason": "TEST E1 khatam"}, timeout=60)
    for st in d["stages"]:
        s.put(f"{SC}/{st}", json={"status": "closed", "reason": "TEST E1 khatam"}, timeout=60)
    for dl in d["deals"]:
        s.put(f"{SC}/deals/{dl['id']}", json={"status": "closed", "reason": "TEST E1 khatam"}, timeout=60)


def _entry(fx, qty=3, **where):
    w = fx["party"]["services"][0]
    body = {"entry_date": TODAY, "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "remarks": f"TEST E1 {RUN}",
            "work": [{"item_id": w["item_id"], "unit": w["units"][0], "quantity": qty, "rate": 1}], **where}
    r = fx["s"].post(f"{LR}/entries", json=body, timeout=60)
    e = ok(r)
    e = e.get("entry", e)
    fx["entries"].append(e["id"])
    return e


def _ledgers(fx):
    return ok(fx["s"].get(f"{SC}/deal-ledgers", params={"party_id": fx["party"]["id"], "site_id": fx["site"]["id"]}, timeout=60))


def _adds_up(v):
    return round(sum(d["balance"] for d in v["deals"]) + v["common"]["balance"], 2) == round(v["combined"]["closing_balance"], 2)


# C2: deal names, reasons, case-insensitive duplicate
def test_deal_name_rules(fx):
    s, site, party = fx["s"], fx["site"], fx["party"]
    dup = s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": f"  test e1   ALPHA {RUN} "}, timeout=60)
    assert dup.status_code == 409, dup.text
    assert s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": "x"}, timeout=60).status_code == 400
    assert s.put(f"{SC}/deals/{fx['a']['id']}", json={"name": f"TEST E1 Alpha2 {RUN}", "reason": ""}, timeout=60).status_code == 400
    assert s.put(f"{SC}/deals/{fx['a']['id']}", json={"status": "closed", "reason": ""}, timeout=60).status_code == 400
    assert s.put(f"{SC}/deals/{fx['a']['id']}", json={"name": fx["b"]["name"], "reason": "TEST same as beta"}, timeout=60).status_code == 409
    lst = ok(s.get(f"{SC}/deals", params={"site_id": site["id"], "party_id": party["id"]}, timeout=60))
    names = [x["name"] for x in (lst.get("deals") if isinstance(lst, dict) else lst)]
    assert fx["a"]["name"] in names and fx["b"]["name"] in names


# C2: empty deal delete allowed, then the name is reusable
def test_empty_deal_delete_and_name_reuse(fx):
    s, site, party = fx["s"], fx["site"], fx["party"]
    name = f"TEST E1 Gamma {RUN}"
    g = ok(s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": name}, timeout=60))["deal"]
    assert s.post(f"{SC}/deals/{g['id']}/delete", json={"reason": ""}, timeout=60).status_code == 400
    ok(s.post(f"{SC}/deals/{g['id']}/delete", json={"reason": "TEST E1 empty"}, timeout=60))
    again = ok(s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": name}, timeout=60))["deal"]
    fx["deals"].append(again)
    assert again["id"] != g["id"]


# C2/C3: stage on a closed deal refused; same work twice in one deal 409
def test_stage_rules_closed_deal(fx):
    s, site, party = fx["s"], fx["site"], fx["party"]
    w = party["services"][0]
    work = f"TEST E1 Work {RUN}"
    lines = [{"kind": "work", "item_id": w["item_id"], "unit": w["units"][0], "rate": 9}]
    st = ok(s.post(SC, json={"site_id": site["id"], "party_id": party["id"], "deal_id": fx["a"]["id"], "new_work_name": work, "lines": lines}, timeout=60))["theka"]
    fx["stages"].append(st["id"])
    fx["stage_a"] = st
    r2 = s.post(SC, json={"site_id": site["id"], "party_id": party["id"], "deal_id": fx["a"]["id"], "work_id": st["work_id"], "lines": lines}, timeout=60)
    assert r2.status_code == 409, r2.text
    # same work in deal B is fine
    st_b = ok(s.post(SC, json={"site_id": site["id"], "party_id": party["id"], "deal_id": fx["b"]["id"], "work_id": st["work_id"],
                              "lines": [{**lines[0], "rate": 11}]}, timeout=60))["theka"]
    fx["stages"].append(st_b["id"])
    fx["stage_b"] = st_b
    c = ok(s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": f"TEST E1 Closed {RUN}"}, timeout=60))["deal"]
    fx["deals"].append(c)
    ok(s.put(f"{SC}/deals/{c['id']}", json={"status": "closed", "reason": "TEST E1 close"}, timeout=60))
    r3 = s.post(SC, json={"site_id": site["id"], "party_id": party["id"], "deal_id": c["id"], "work_id": st["work_id"], "lines": lines}, timeout=60)
    assert r3.status_code == 409, r3.text
    assert s.post(f"{SC}/deals/{fx['a']['id']}/delete", json={"reason": "TEST has stage"}, timeout=60).status_code == 409


# C4 + C6: no-deal entry -> auto deal; deal_id filter; mixed-deal bill refused and claim released
def test_auto_deal_filter_and_mixed_bill(fx):
    s = fx["s"]
    loose = _entry(fx, qty=2, outside_theka=True)
    doc = DB.labour_register.find_one({"id": loose["id"]}, {"_id": 0})
    auto = DB.sc_deals.find_one({"id": doc["sc_deal_id"]}, {"_id": 0})
    assert auto["kind"] == "auto" and auto["name"].startswith("Bina deal (rate list)")
    assert doc["total_amount"] == 2 * (doc["work"][0]["rate"])
    staged = _entry(fx, qty=4, subcontract_id=fx["stage_a"]["id"])
    sdoc = DB.labour_register.find_one({"id": staged["id"]}, {"_id": 0})
    assert sdoc["sc_deal_id"] == fx["a"]["id"] and sdoc["total_amount"] == 36
    rows = ok(s.get(f"{LR}/entries", params={"deal_id": fx["a"]["id"]}, timeout=60))
    rows = rows.get("entries", rows) if isinstance(rows, dict) else rows
    ids = {r["id"] for r in rows}
    assert staged["id"] in ids and loose["id"] not in ids
    bad = s.post(f"{LR}/bill", json={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "bill_date": TODAY,
                                                     "entry_ids": [loose["id"], staged["id"]]}, timeout=60)
    assert bad.status_code == 400 and "ek hi deal" in bad.text.lower(), bad.text
    fx["mixed_status"] = bad.status_code
    assert DB.labour_register.find_one({"id": loose["id"]}, {"_id": 0, "bill_id": 1}).get("bill_id") in (None, "")
    fx["loose"], fx["staged"], fx["auto"] = loose, staged, auto


# C4: move entries rules
def test_move_entries_rules(fx):
    s, auto = fx["s"], fx["auto"]
    url = f"{SC}/deals/{auto['id']}/move-entries"
    assert s.post(url, json={"entry_ids": [fx["loose"]["id"]], "to_deal_id": fx["b"]["id"], "reason": ""}, timeout=60).status_code == 400
    assert s.post(url, json={"entry_ids": [fx["loose"]["id"]], "to_deal_id": auto["id"], "reason": "TEST same"}, timeout=60).status_code == 409
    # stage entry cannot be moved (not rate list)
    r = s.post(f"{SC}/deals/{fx['a']['id']}/move-entries", json={"entry_ids": [fx["staged"]["id"]], "to_deal_id": fx["b"]["id"], "reason": "TEST stage"}, timeout=60)
    assert r.status_code == 409
    ok(s.post(url, json={"entry_ids": [fx["loose"]["id"]], "to_deal_id": fx["b"]["id"], "reason": "TEST E1 move"}, timeout=60))
    doc = DB.labour_register.find_one({"id": fx["loose"]["id"]}, {"_id": 0})
    assert doc["sc_deal_id"] == fx["b"]["id"] and doc["deal_moves"][-1]["reason"] == "TEST E1 move"


# C5: payment advance in deal + wallet spend + spend edit to another deal; sums add up
def test_payment_and_wallet_deal_ledgers(fx):
    s = fx["s"]
    before = _ledgers(fx)
    assert _adds_up(before)
    body = {"payment_date": TODAY, "payment_type": "supplier", "site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "party_type": "labour_contractor",
            "bank_account_id": fx["bank"]["id"], "amount": 13, "remarks": f"TEST E1 pay {RUN}", "sc_deal_id": fx["b"]["id"]}
    pay = ok(s.post(f"{API}/payments", json=body, timeout=60))["payment"]
    fx["payments"].append(pay["id"])
    assert pay["sc_deal_name"] == fx["b"]["name"]
    sp = ok(s.post(f"{API}/roznamcha/expense", json={"wallet_id": fx["wallet"]["id"], "amount": 6, "entry_date": TODAY, "site_id": fx["site"]["id"],
                                                     "spend_type": "individual", "linked_party_id": fx["party"]["id"], "payment_mode": "cash",
                                                     "remarks": f"TEST E1 wallet {RUN}", "sc_deal_id": fx["a"]["id"]}, timeout=60))
    fx["spends"].append(sp["expense_id"])
    v = _ledgers(fx)
    da = next(d for d in v["deals"] if d["id"] == fx["a"]["id"])
    db_ = next(d for d in v["deals"] if d["id"] == fx["b"]["id"])
    assert db_["paid"] == 13 and da["paid"] == 6 and _adds_up(v)
    assert da["rows"][-1]["balance"] == da["balance"]
    fx["spend_id"], fx["spend_pay"] = sp["expense_id"], sp["payment_id"]


def test_munshi_forbidden(fx):
    m = login_session("ST7301", "9111107302")
    r = m.post(f"{SC}/deals", json={"site_id": fx["site"]["id"], "party_id": fx["party"]["id"], "name": f"TEST E1 Munshi {RUN}"}, timeout=60)
    assert r.status_code == 403
    assert m.put(f"{SC}/deals/{fx['a']['id']}", json={"status": "closed", "reason": "TEST munshi"}, timeout=60).status_code in (403, 404)
    assert m.post(f"{SC}/deals/{fx['auto']['id']}/move-entries", json={"entry_ids": [fx["loose"]["id"]], "to_deal_id": fx["a"]["id"], "reason": "TEST munshi"},
                  timeout=60).status_code in (403, 404)
    assert m.post(f"{API}/labour-register/deals/retire", json={"reason": "TEST munshi"}, timeout=60).status_code == 403


def test_old_deals_retired_state(fx):
    s = fx["s"]
    assert ok(s.get(f"{LR}/deals/retire", timeout=60)) == {"deals": 0, "bills": 0, "entries": 0}
    assert s.post(f"{LR}/deals/retire", json={"reason": "TEST again"}, timeout=60).status_code == 409
    assert DB.bills.count_documents({"company_id": fx["cid"], "old_deal_retired": True, "checked_status": {"$ne": "rejected"}}) == 0


# C2: a Band deal's still-active stage — does it still take new entries? (reported as observation)
def test_entry_on_stage_of_closed_deal(fx):
    s, site, party = fx["s"], fx["site"], fx["party"]
    w = party["services"][0]
    d = ok(s.post(f"{SC}/deals", json={"site_id": site["id"], "party_id": party["id"], "name": f"TEST E1 BandStage {RUN}"}, timeout=60))["deal"]
    fx["deals"].append(d)
    st = ok(s.post(SC, json={"site_id": site["id"], "party_id": party["id"], "deal_id": d["id"], "new_work_name": f"TEST E1 BandWork {RUN}",
                             "lines": [{"kind": "work", "item_id": w["item_id"], "unit": w["units"][0], "rate": 5}]}, timeout=60))["theka"]
    fx["stages"].append(st["id"])
    ok(s.put(f"{SC}/deals/{d['id']}", json={"status": "closed", "reason": "TEST E1 band"}, timeout=60))
    body = {"entry_date": TODAY, "site_id": site["id"], "party_id": party["id"], "remarks": f"TEST E1 {RUN}", "subcontract_id": st["id"],
            "work": [{"item_id": w["item_id"], "unit": w["units"][0], "quantity": 1, "rate": 1}]}
    r = s.post(f"{LR}/entries", json=body, timeout=60)
    if r.status_code == 200:
        e = r.json().get("entry", r.json())
        fx["entries"].append(e["id"])
    fx["closed_deal_entry_status"] = r.status_code
    print("entry on stage of Band deal ->", r.status_code, r.text[:160])
    assert r.status_code in (400, 409), "Band deal ka stage abhi bhi nayi entry le raha hai"


# C5: combined ledger across all sites also adds up
def test_deal_ledgers_all_sites_add_up(fx):
    v = ok(fx["s"].get(f"{SC}/deal-ledgers", params={"party_id": fx["party"]["id"]}, timeout=60))
    assert _adds_up(v), (sum(d["balance"] for d in v["deals"]), v["common"]["balance"], v["combined"]["closing_balance"])
