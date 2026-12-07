"""Iter 421 READ-ONLY checks (public URL): Site trace bridges (fixed formula) per site for 4 companies, trace Excel,
and an independent hand spot-check of 2 ST7301 supplier ledgers vs Dues & Advance Book and Mongo Rejected status.
No writes. Output never prints phones / PINs / tokens."""
import os
import sys

import pytest
from dotenv import dotenv_values
from pymongo import MongoClient

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "tools", "lean"))
from auth_session_helper import login_session  # noqa: E402

ENV = dotenv_values("/app/backend/.env")
BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/") + "/api"
DB = MongoClient(ENV["MONGO_URL"])[ENV["DB_NAME"]]
CODES = ["ST7301", "FU1750", "WA2606", "PR1212"]
EXPENSE_PARTS = ["Bill Value", "Total expense excl suppl", "Site transfer kharcha"]   # Kharcha Pocket 1: supplier advance is never expense
STATUS_PARTS = ["Recognised Govt Revenue", "Other Income", "Site transfer income", "Total Expense"]
_S = {}


def company(code):
    return DB.companies.find_one({"code": code}, {"_id": 0, "id": 1, "code": 1})


def session(code):
    if code not in _S:
        c = company(code)
        owner = DB.users.find_one({"company_id": c["id"], "is_owner": True}, {"_id": 0, "phone": 1})
        if not owner:
            pytest.skip(f"{code}: no owner")
        _S[code] = login_session(code, owner["phone"])
    return _S[code]


def check_trace(d, tag):
    bad = []
    by = {b["label"].split(" =")[0]: b for b in d["bridges"]}
    exp, st = by["Total Expense"], by["Status"]
    if [p["label"] for p in exp["parts"]] != EXPENSE_PARTS:
        bad.append(f"{tag} expense parts {[p['label'] for p in exp['parts']]}")
    if [p["label"] for p in st["parts"]] != STATUS_PARTS:
        bad.append(f"{tag} status parts")
    if st["parts"][3]["value"] != -exp["card_value"]:
        bad.append(f"{tag} status's Total Expense part {st['parts'][3]['value']} != -{exp['card_value']}")
    if st["card_value"] != round(d["status_value"] or 0, 2):
        bad.append(f"{tag} status bridge card {st['card_value']} != status_value {d['status_value']}")
    lines = {l["field"]: l for l in d["lines"]}
    if abs((lines["total_expense"]["card_value"] or 0) - exp["card_value"]) > 0.005:
        bad.append(f"{tag} expense bridge card != Total Expense line card")
    for b in d["bridges"]:
        worked = round(sum(p["value"] for p in b["parts"]), 2)
        if abs(worked - b["worked_out"]) > 0.005 or abs(b["card_value"] - worked) > 0.005 or not b["matches"]:
            bad.append(f"{tag} bridge '{b['label'][:25]}' diff {round(b['card_value'] - worked, 2)}")
    for l in d["lines"]:
        if l["difference"] not in (None, 0):
            bad.append(f"{tag} line {l['field']} diff {l['difference']}")
    if d["all_match"] is not True:
        bad.append(f"{tag} all_match {d['all_match']}")
    return bad


@pytest.mark.parametrize("code", CODES)
def test_site_traces_all_sites(code):
    s, c = session(code), company(code)
    bad, codes = [], {}
    sites = [(None, "GRAND")] + [(x["id"], x["name"]) for x in DB.sites.find({"company_id": c["id"]}, {"_id": 0, "id": 1, "name": 1})]
    for sid, name in sites:
        r = s.get(f"{BASE}/simple-reports/company/site-trace", params={"site_id": sid} if sid else {}, timeout=240)
        codes[r.status_code] = codes.get(r.status_code, 0) + 1
        if r.status_code == 404:
            continue  # site not on current cards (inactive / out of period)
        assert r.status_code == 200, f"{code} {name[:15]} HTTP {r.status_code}"
        bad += check_trace(r.json(), f"{code} {name[:15]}")
    print(code, "http", codes)
    assert codes.get(200, 0) >= 2
    assert not bad, bad[:10]


def test_trace_excel_downloads():
    s, c = session("ST7301"), company("ST7301")
    site = DB.sites.find_one({"company_id": c["id"], "name": {"$regex": "^S1"}}, {"_id": 0, "id": 1}) or \
        DB.sites.find_one({"company_id": c["id"]}, {"_id": 0, "id": 1})
    for params in ({"site_id": site["id"]}, {}):
        r = s.get(f"{BASE}/simple-reports/company/site-trace/excel", params=params, timeout=240)
        assert r.status_code == 200
        assert r.content[:2] == b"PK"
        assert "spreadsheetml" in r.headers.get("content-type", "")


def test_supplier_ledger_spot_check():
    s, c = session("ST7301"), company("ST7301")
    pipe = [{"$match": {"company_id": c["id"]}}, {"$group": {"_id": "$party_id", "n": {"$sum": 1}}}, {"$sort": {"n": -1}}]
    bill_n = {x["_id"]: x["n"] for x in DB.bills.aggregate(pipe) if x["_id"]}
    pay_n = {x["_id"]: x["n"] for x in DB.payments.aggregate(pipe) if x["_id"]}
    suppliers = [p["id"] for p in DB.parties.find({"company_id": c["id"], "party_type": "supplier"}, {"_id": 0, "id": 1})]
    ranked = sorted((p for p in suppliers if bill_n.get(p, 0) >= 2 and pay_n.get(p, 0) >= 2),
                    key=lambda p: -(bill_n[p] + pay_n[p]))
    assert len(ranked) >= 2, "need 2 suppliers with several bills+payments"
    book = s.get(f"{BASE}/dues-advance-book", params={"show": "all"}, timeout=240).json()
    dues = {p["id"]: p for t in book.get("types", []) for p in t.get("parties", [])}
    rejected_ids = {d["id"] for coll in ("bills", "payments") for d in DB[coll].find(
        {"company_id": c["id"], "checked_status": "rejected"}, {"_id": 0, "id": 1})}
    rejected_refs = {d.get(k) for coll in ("bills", "payments") for d in DB[coll].find(
        {"company_id": c["id"], "checked_status": "rejected"}, {"_id": 0}) for k in ("bill_no", "payment_no") if d.get(k)}
    rej_parties = {d["party_id"] for coll in ("bills", "payments") for d in DB[coll].find(
        {"company_id": c["id"], "checked_status": "rejected"}, {"_id": 0, "party_id": 1}) if d.get("party_id")}
    extra = sorted((p for p in rej_parties if bill_n.get(p, 0) + pay_n.get(p, 0) >= 4), key=lambda p: -(bill_n.get(p, 0) + pay_n.get(p, 0)))
    ranked = ranked[:2] + [p for p in extra if p not in ranked[:2]][:1]  # 2 busiest suppliers + 1 party that has a Rejected entry
    print("rejected bills+payments in ST7301:", len(rejected_ids), "picked with rejected:", [p in rej_parties for p in ranked[:2]])
    for pid in ranked:
        r = s.get(f"{BASE}/ledgers/{pid}", params={"to_date": book["as_of"], "page_size": 10000}, timeout=180)
        assert r.status_code == 200
        d = r.json()
        sm, rows = d["summary"], d["entries"]
        ptype = (DB.parties.find_one({"id": pid}, {"_id": 0, "party_type": 1}) or {}).get("party_type")
        deb, cred = round(sum(x.get("debit") or 0 for x in rows), 2), round(sum(x.get("credit") or 0 for x in rows), 2)
        print(f"party {pid[:8]} type {ptype} bills {bill_n.get(pid, 0)} pays {pay_n.get(pid, 0)} rej_in_mongo {pid in rej_parties} rows {len(rows)} open {sm['opening_balance']} "
              f"dr {deb} cr {cred} close {sm['closing_balance']} book {dues.get(pid, {}).get('balance')}")
        assert abs(sm["opening_balance"] + deb - cred - sm["closing_balance"]) < 0.01
        assert pid in dues, "party missing from Dues & Advance Book"
        assert abs(dues[pid]["balance"] + sm["closing_balance"]) < 0.01
        print("row keys", sorted(rows[0].keys()) if rows else None)
        for x in rows:
            ids = {x.get(k) for k in ("entity_id", "source_id", "bill_id", "payment_id", "reference_id", "id") if x.get(k)}
            assert not (ids & rejected_ids), f"ledger row of rejected entry {x.get('ref_no')}"
            assert x.get("ref_no") not in rejected_refs or not x.get("ref_no"), f"ledger row ref of rejected {x.get('ref_no')}"
