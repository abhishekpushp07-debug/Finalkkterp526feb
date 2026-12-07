"""T1 iteration 426 - Kharcha Pocket 3 independent checks (read-only, ST7301 / WA2606).
Every payment to a non-supplier individual (bank / cash / wallet, Payment + TDS in full) is kharcha; supplier payment info = supplier only;
no double count with contractor bills / TDS deposits; staff + lender unchanged; owner app total-party-dues guards."""
import os
import sys

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

env = dict(line.strip().split("=", 1) for line in open("/app/backend/.env") if "=" in line and not line.startswith("#"))
DB = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]
SPAN = {"date_from": "2020-01-01", "date_to": "2026-12-31"}
MIRRORS = ["salary", "salary_payout_reversal", "loan", "staff_advance", "staff_advance_refund", "staff_advance_refund_reversal"]
COS = {"ST7301": "9111107301", "WA2606": "9111102606"}
_S, _C = {}, {}


def get(code, path, expect=200, **params):
    if code not in _S:
        _S[code] = login_session(code, COS[code])
    r = _S[code].get(f"{BASE_URL}{path}", params=params, timeout=240)
    assert r.status_code == expect, (path, params, r.status_code, r.text[:300])
    return r.json()


def cached(code, key, path, **params):
    if (code, key) not in _C:
        _C[(code, key)] = get(code, path, **params)
    return _C[(code, key)]


def card(code):
    return cached(code, "card", "/api/dashboard/company-report/current_status_v1", from_date=SPAN["date_from"], to_date=SPAN["date_to"])


def drill(code, field):
    return cached(code, field, "/api/simple-reports/company/partb-drilldown", field=field, **SPAN)


def cid(code):
    return DB.companies.find_one({"code": code})["id"]


# --- Card invariants ---
@pytest.mark.parametrize("code", list(COS))
def test_card_status_formula_and_total(code):
    t = card(code)["company_totals"]
    assert abs(t["status_value"] - round(t["effective_revenue"] + t["income_from_source"] + t["transfer_income"] - t["total_expense"], 2)) < 0.01, t
    assert abs(t["total_expense"] - round(t["total_bill_value"] + t["total_cost"] + t["transfer_kharcha"], 2)) < 0.01


# --- Every eligible DB payment is in the non_supplier_cost drill with its full amount; no supplier / lender / mirror row ---
@pytest.mark.parametrize("code", list(COS))
def test_every_non_supplier_payment_in_drill_full_amount(code):
    sites = [s["site_id"] for s in card(code)["site_table"]]
    q = {"company_id": cid(code), "payment_date": {"$gte": SPAN["date_from"], "$lte": SPAN["date_to"]}, "site_id": {"$in": sites},
         "party_type": {"$nin": ["supplier", "lender"]}, "source_module": {"$nin": MIRRORS}, "source_expense_id": {"$in": [None, ""]},
         "$nor": [{"checked_status": "rejected"}]}
    pays = {p["id"]: p for p in DB.payments.find(q, {"_id": 0, "id": 1, "amount": 1, "party_type": 1, "source_module": 1})}
    rows = {r["source_id"]: r for r in drill(code, "non_supplier_cost")["rows"]}
    missing = [(p["id"], p["party_type"], p["amount"]) for p in pays.values() if p["id"] not in rows]
    assert not missing, missing[:10]
    wrong = [(i, rows[i]["total_amount"], p["amount"]) for i, p in pays.items() if abs(rows[i]["total_amount"] - p["amount"]) > 0.01]
    assert not wrong, wrong[:10]
    pay_ids = set(DB.payments.distinct("id", {"company_id": cid(code), "id": {"$in": list(rows)}}))
    bad = list(DB.payments.find({"company_id": cid(code), "id": {"$in": list(pay_ids)},
                                 "$or": [{"party_type": {"$in": ["supplier", "lender"]}}, {"source_module": {"$in": ["salary", "loan", "salary_payout_reversal"]}}]},
                                {"_id": 0, "id": 1, "party_type": 1, "source_module": 1}))
    assert not bad, bad[:5]


def test_payment_tds_counts_in_full_and_tds_deposit_not_added():
    rows = {r["source_id"]: r for r in drill("ST7301", "non_supplier_cost")["rows"]}
    tds = list(DB.payments.find({"company_id": cid("ST7301"), "party_type": "labour_contractor", "payment_kind": "payment_tds",
                                 "$nor": [{"checked_status": "rejected"}]}, {"_id": 0, "id": 1, "amount": 1, "party_amount": 1, "tds_amount": 1}))
    assert tds
    for p in tds:
        assert abs((p.get("party_amount") or 0) + (p.get("tds_amount") or 0) - p["amount"]) < 0.01, p
        if p["id"] in rows:
            assert abs(rows[p["id"]]["total_amount"] - p["amount"]) < 0.01
    remit = set(DB.bill_withholding_remittances.distinct("id", {"company_id": cid("ST7301")}))
    assert remit
    te_ids = {r["source_id"] for r in drill("ST7301", "total_expense")["rows"]}
    assert not (remit & te_ids)


def test_contractor_bills_not_in_bill_value():
    bills = set(DB.bills.distinct("id", {"company_id": cid("ST7301"), "party_type": {"$in": ["labour_contractor", "subcontractor"]}}))
    assert bills
    te = drill("ST7301", "total_expense")["rows"]
    leak = [r for r in te if r["source_id"] in bills and r["source"].startswith(("Supplier", "Bill"))]
    assert not leak, leak[:5]


def test_supplier_payment_drill_only_supplier_rows():
    rows = drill("ST7301", "supplier_payment")["rows"]
    ids = [r["source_id"] for r in rows]
    types = set(DB.payments.distinct("party_type", {"company_id": cid("ST7301"), "id": {"$in": ids}}))
    assert types == {"supplier"}, types
    nsc = {r["source_id"] for r in drill("ST7301", "non_supplier_cost")["rows"]}
    assert not (set(ids) & nsc)   # one rupee in one tab


def test_staff_advance_matches_card():
    es = cached("ST7301", "es", "/api/expense-reports/summary", **SPAN)["sections"]["summary"]
    d = cached("ST7301", "ns", "/api/simple-reports/company/partb-drilldown", field="non_supplier_cost", **SPAN)
    adv = sum(r["total_amount"] for r in d["rows"] if r["source"].startswith("Staff advance"))   # Pocket 4 owns the advance rule
    assert abs(es["advance"] - adv) < 0.01, (es["advance"], adv)


@pytest.mark.parametrize("code", list(COS))
def test_analysis_kpi_and_expense_report_match(code):
    t = card(code)["company_totals"]
    an = cached(code, "an", "/api/simple-reports/company/detailed-analysis", **SPAN)
    gt = an["grand_totals"]
    assert gt["non_supplier_cost"] == t["non_supplier_cost"] and gt["supplier_payment"] == t["supplier_payment"]
    eb = next(k["expense_breakdown"] for k in an["kpis"] if (k.get("expense_breakdown") or {}).get("total") is not None)
    assert eb["supplier_payments_excl"] == t["supplier_payment"]
    es = cached(code, "es", "/api/expense-reports/summary", **SPAN)["sections"]["summary"]
    assert abs(es["payments"] + es["advance"] - t["non_supplier_cost"]) < 0.01
    # Known pre-existing gap (WA2606): analysis/expense report add lender interest accrued, card does not
    diff = round(gt["total_expense"] - t["total_expense"], 2)
    assert abs(diff - (es.get("interest") or 0)) < 0.01 if code == "WA2606" else abs(diff) < 0.01, (code, diff, es.get("interest"))


def test_wallet_subcontractor_label():
    rows = [r for r in drill("WA2606", "non_supplier_cost")["rows"] if "subcontractor" in r["source"] and "wallet se" in r["source"]]
    assert rows and sum(r["total_amount"] for r in rows) == 2000.0


@pytest.mark.parametrize("code", list(COS))
def test_owner_app_tile_and_check(code):
    t = card(code)["company_totals"]
    rp = get(code, "/api/owner-app/v1/reports/current-status", **SPAN)
    items = [i for blk in rp["blocks"] if blk.get("type") == "tiles" for i in blk["items"]]
    assert next(i for i in items if i["label"] == "Total Expense")["value"] == t["total_expense"]
    ck = get(code, "/api/owner-app/v1/check/current-status")
    assert ck["ok"] is True, [c for c in ck["checks"] if not c["ok"]]


@pytest.mark.parametrize("path,params,text", [
    ("/api/owner-app/v1/reports/total-party-dues.type", {}, "Select a party type"),
    ("/api/owner-app/v1/reports/total-party-dues.type", {"type": ""}, "Select a party type"),
    ("/api/owner-app/v1/reports/total-party-dues.party", {}, "Select a party"),
    ("/api/owner-app/v1/reports/total-party-dues.party", {"type": "supplier"}, "Select a party")])
def test_owner_app_dues_guards(path, params, text):
    body = get("ST7301", path, **params)
    assert text in str(body)


def test_owner_app_dues_type_supplier_works():
    body = get("ST7301", "/api/owner-app/v1/reports/total-party-dues.type", type="supplier")
    assert "Select a party type" not in str(body) and body.get("blocks")
