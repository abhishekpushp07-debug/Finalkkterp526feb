"""Kharcha Pocket 5 (owner 2026-12-07): lender kharcha = interest actually paid (loan payment's interest part; reversal / lender
refund minus) at the loan's site; principal never; a plain payment to a lender is refused (Payment form and wallet). ST7301 + WA2606."""
import os
import sys

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session

import expense_interest_rows
import kharcha_live

with open("/app/backend/.env") as fh:
    env = dict(line.strip().split("=", 1) for line in fh if "=" in line and not line.startswith("#"))
DB = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]
SPAN = {"date_from": "2020-01-01", "date_to": "2026-12-31"}
NOT_REJECTED = {"$nor": [{"checked_status": "rejected"}]}
COS = {"ST7301": "9111107301", "WA2606": "9111102606"}
_S, _C = {}, {}


def session(code):
    if code not in _S:
        _S[code] = login_session(code, COS[code])
    return _S[code]


def get(code, path, **params):
    key = (code, path, tuple(sorted(params.items())))
    if key not in _C:
        r = session(code).get(f"{BASE_URL}{path}", params=params, timeout=240)
        assert r.status_code == 200, (path, r.status_code, r.text[:200])
        _C[key] = r.json()
    return _C[key]


def card(code):
    return get(code, "/api/dashboard/company-report/current_status_v1", from_date=SPAN["date_from"], to_date=SPAN["date_to"])


def test_rule_is_on():
    assert expense_interest_rows.interest_paid_rule() and kharcha_live.lender_interest_only()


@pytest.mark.parametrize("code", list(COS))
def test_card_interest_is_interest_paid_by_loan_site(code):
    c = card(code)
    cid = DB.companies.find_one({"code": code})["id"]
    site_of = {l["id"]: l["site_id"] for l in DB.loans_v2.find({"company_id": cid, **NOT_REJECTED}, {"_id": 0, "id": 1, "site_id": 1})}
    by_site = {}
    for p in DB.loan_payments_v2.find({"company_id": cid, "loan_id": {"$in": list(site_of)}, "date": {"$gte": SPAN["date_from"], "$lte": SPAN["date_to"]}, **NOT_REJECTED}):
        by_site[site_of[p["loan_id"]]] = by_site.get(site_of[p["loan_id"]], 0) + (p.get("allocation_interest") or 0)
    for s in c["site_table"]:
        assert abs(s["interest_paid"] - round(by_site.get(s["site_id"], 0), 2)) < 0.01, s["site_name"]
        assert s["cost_components"]["interest_paid"] == s["interest_paid"]   # byaaj diya sits inside Other cost (card tabs unchanged)
        assert abs(s["total_cost"] - round(s["non_supplier_cost"] + s["other_cost"] + s["pc_cost"], 2)) < 0.02, s["site_name"]
    assert abs(c["company_totals"]["interest_paid"] - round(sum(s["interest_paid"] for s in c["site_table"]), 2)) < 0.01


@pytest.mark.parametrize("code", list(COS))
def test_one_number_card_analysis_expense_report(code):
    t = card(code)["company_totals"]
    an = get(code, "/api/simple-reports/company/detailed-analysis", **SPAN)
    eb = next(k["expense_breakdown"] for k in an["kpis"] if k.get("expense_breakdown"))
    es = get(code, "/api/expense-reports/summary", **SPAN)["sections"]["summary"]
    assert abs(t["total_expense"] - eb["total"]) < 0.01 and abs(t["total_expense"] - es["total_expense"]) < 0.01, (t["total_expense"], eb["total"], es["total_expense"])
    assert abs(eb["interest"] - t["interest_paid"]) < 0.01 and abs(es["interest"] - t["interest_paid"]) < 0.01


@pytest.mark.parametrize("field", ["interest_paid", "other_cost", "total_cost", "total_expense"])
def test_drills_reconcile(field):
    d = get("ST7301", "/api/simple-reports/company/partb-drilldown", field=field, **SPAN)
    assert d["meta"]["reconciliation_difference"] == 0
    if field == "interest_paid":
        assert d["count"] > 0 and all("mool" in r["basis"] for r in d["rows"])


def test_principal_and_lender_mirrors_never_kharcha():
    d = get("ST7301", "/api/simple-reports/company/partb-drilldown", field="non_supplier_cost", **SPAN)
    assert not [r for r in d["rows"] if "lender" in r["source"].lower()]
    t = card("ST7301")["company_totals"]
    assert t["total_interest_accrued"] is not None   # byaaj bana stays information only, outside the total


def test_lender_ledger_has_the_block():
    cid = DB.companies.find_one({"code": "ST7301"})["id"]
    loan = DB.loan_payments_v2.find_one({"company_id": cid, "allocation_interest": {"$gt": 0}, **NOT_REJECTED})
    party = DB.loans_v2.find_one({"id": loan["loan_id"]})["lender_party_id"]
    led = get("ST7301", f"/api/ledgers/{party}")
    summary = led.get("summary") or led
    for key in ("principal_received", "principal_repaid_net", "principal_outstanding", "interest_accrued", "interest_paid_net", "interest_accrued_unpaid"):
        assert key in summary, key


def test_plain_lender_payment_is_refused():
    cid = DB.companies.find_one({"code": "ST7301"})["id"]
    lender = DB.parties.find_one({"company_id": cid, "party_type": "lender"}, {"_id": 0, "id": 1})
    site = DB.sites.find_one({"company_id": cid, "status": {"$nin": ["inactive", "closed"]}, "is_office": {"$ne": True}}, {"_id": 0, "id": 1})
    bank = DB.bank_accounts.find_one({"company_id": cid}, {"_id": 0, "id": 1})
    before = DB.payments.count_documents({"company_id": cid, "party_id": lender["id"]})
    r = session("ST7301").post(f"{BASE_URL}/api/payments", json={"payment_date": "2026-12-01", "payment_type": "supplier", "site_id": site["id"],
                               "party_id": lender["id"], "party_type": "lender", "bank_account_id": bank["id"], "amount": 10}, timeout=60)
    assert r.status_code == 409 and "loan" in r.json()["detail"].lower(), (r.status_code, r.text[:200])
    wallet = DB.roznamcha_wallets.find_one({"company_id": cid, "is_active": {"$ne": False}}, {"_id": 0, "id": 1})
    w = session("ST7301").post(f"{BASE_URL}/api/roznamcha/expense", json={"wallet_id": wallet["id"], "site_id": site["id"], "amount": 10, "entry_date": "2026-12-01",
                               "payment_mode": "cash", "spend_type": "individual", "linked_party_id": lender["id"], "paid_to_name": "x", "category": "x"}, timeout=60)
    assert w.status_code == 409 and "loan" in w.json()["detail"].lower(), (w.status_code, w.text[:200])
    assert DB.payments.count_documents({"company_id": cid, "party_id": lender["id"]}) == before


def test_insights_loan_cards_and_note():
    kpis = get("ST7301", "/api/simple-reports/company/detailed-analysis", **SPAN)["kpis"]
    active = next(k for k in kpis if k["drilldown_type"] == "loan_aggregate" and k["label"].startswith("Active Loans"))
    book = next(k for k in kpis if k["drilldown_type"] == "loan_aggregate" and k["label"].startswith("Loan Aggregate"))
    assert active["loan_summaries"] == book["loan_summaries"] and active["loan_summaries"]
    note = " ".join(str(v) for k in kpis if "OTHER COST" in str(k).upper() for v in [k.get("details")])
    assert "earned day by day" not in note
