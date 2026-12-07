"""Kharcha Pocket 3 (owner 2026-12-07): every payment to a labour contractor / subcontractor / bank / govt / new type (bank, cash or
wallet; Payment + TDS in full) is kharcha even though it settles their bill. 'Supplier payment (sirf jaankari)' = Supplier type only.
Read-only on the API side (ST7301, WA2606)."""
import os
import sys

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import feature_flags  # noqa: E402
import kharcha_live  # noqa: E402
from auth_session_helper import BASE_URL, login_session  # noqa: E402

env = dict(line.strip().split("=", 1) for line in open("/app/backend/.env") if "=" in line and not line.startswith("#"))
DB = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]
SPAN = {"date_from": "2020-01-01", "date_to": "2026-12-31"}
_S = {}


def session(code, phone):
    if code not in _S:
        _S[code] = login_session(code, phone)
    return _S[code]


def get(code, phone, path, **params):
    r = session(code, phone).get(f"{BASE_URL}{path}", params=params, timeout=240)
    assert r.status_code == 200, (path, r.status_code, r.text[:200])
    return r.json()


def drill(code, phone, field):
    return get(code, phone, "/api/simple-reports/company/partb-drilldown", field=field, **SPAN)


CONTRACTOR = {"party_type": "labour_contractor", "cost_basis": "liability_settlement", "amount": 20000, "tds_amount": 200}


def test_rule_counts_settled_payments_and_flag_brings_back_old_rule(monkeypatch):
    assert kharcha_live.is_kharcha_payment(CONTRACTOR)
    assert kharcha_live.is_kharcha_payment({**CONTRACTOR, "source_module": "wallet_spend"})
    assert not kharcha_live.is_kharcha_payment({**CONTRACTOR, "party_type": "supplier"})
    assert not kharcha_live.is_kharcha_payment({**CONTRACTOR, "source_expense_id": "x"})
    assert not kharcha_live.is_kharcha_payment({"party_type": "lender", "source_module": "wallet_spend", "amount": 5})
    q = kharcha_live.payment_query("c", "2020-01-01", "2026-12-31", ["s"])
    assert "cost_basis" not in str(q)
    assert kharcha_live.info_payment_types(["supplier", "labour_contractor"]) == ["supplier"]
    monkeypatch.setitem(feature_flags.FLAG_REGISTRY, "KHARCHA_ALL_INDIVIDUAL_PAYMENTS_V27", ("DISABLED", "", ""))
    assert not kharcha_live.is_kharcha_payment(CONTRACTOR)
    assert "liability_settlement" in str(kharcha_live.payment_query("c", "2020-01-01", "2026-12-31", ["s"]))
    assert kharcha_live.info_payment_types(["supplier", "labour_contractor"]) == ["supplier", "labour_contractor"]


@pytest.mark.parametrize("code,phone", [("ST7301", "9111107301"), ("WA2606", "9111102606")])
def test_one_number_card_drill_and_expense_report(code, phone):
    card = get(code, phone, "/api/dashboard/company-report/current_status_v1", from_date=SPAN["date_from"], to_date=SPAN["date_to"])
    t = card["company_totals"]
    for field in ("non_supplier_cost", "supplier_payment", "total_expense"):
        m = drill(code, phone, field)["meta"]
        assert m["reconciliation_difference"] == 0 and abs(m["total"] - t[field]) < 0.01, (field, m, t[field])
    es = get(code, phone, "/api/expense-reports/summary", **SPAN)["sections"]["summary"]
    assert abs(es["payments"] + es["advance"] - t["non_supplier_cost"]) < 0.01, (es, t["non_supplier_cost"])
    assert abs(t["total_expense"] - round(t["total_bill_value"] + t["total_cost"] + t["transfer_kharcha"], 2)) < 0.01


def test_supplier_payment_info_is_supplier_type_only():
    card = get("ST7301", "9111107301", "/api/dashboard/company-report/current_status_v1", from_date=SPAN["date_from"], to_date=SPAN["date_to"])
    sites = [s["site_id"] for s in card["site_table"]]
    cid = DB.companies.find_one({"code": "ST7301"})["id"]
    rows = list(DB.payments.aggregate([{"$match": {"company_id": cid, "site_id": {"$in": sites}, "party_type": "supplier",
                                                   "payment_date": {"$gte": SPAN["date_from"], "$lte": SPAN["date_to"]},
                                                   "$nor": [{"checked_status": "rejected"}]}},
                                       {"$group": {"_id": None, "t": {"$sum": "$amount"}}}]))
    assert abs(card["company_totals"]["supplier_payment"] - round(rows[0]["t"], 2)) < 0.01
    assert all(r["source"].startswith("Supplier payment") for r in drill("ST7301", "9111107301", "supplier_payment")["rows"])


def test_contractor_payment_with_tds_counts_in_full():
    cid = DB.companies.find_one({"code": "ST7301"})["id"]
    p = DB.payments.find_one({"company_id": cid, "party_type": "labour_contractor", "payment_kind": "payment_tds", "tds_amount": {"$gt": 0},
                              "source_module": None, "$nor": [{"checked_status": "rejected"}]}, {"_id": 0, "id": 1, "amount": 1, "tds_amount": 1, "party_amount": 1})
    if not p:
        pytest.skip("no contractor Payment + TDS in ST7301")
    assert round((p.get("party_amount") or 0) + p["tds_amount"], 2) == p["amount"]
    rows = [r for r in drill("ST7301", "9111107301", "non_supplier_cost")["rows"] if r["source_id"] == p["id"]]
    assert [r["total_amount"] for r in rows] == [p["amount"]]


def test_wallet_payment_to_subcontractor_is_kharcha():
    cid = DB.companies.find_one({"code": "WA2606"})["id"]
    p = DB.payments.find_one({"company_id": cid, "party_type": "subcontractor", "source_module": "wallet_spend", "amount": {"$gt": 0},
                              "$nor": [{"checked_status": "rejected"}]}, {"_id": 0, "id": 1, "amount": 1})
    if not p:
        pytest.skip("no wallet payment to a subcontractor in WA2606")
    rows = [r for r in drill("WA2606", "9111102606", "non_supplier_cost")["rows"] if r["source_id"] == p["id"]]
    assert len(rows) == 1 and rows[0]["total_amount"] == p["amount"] and "wallet se" in rows[0]["source"]
