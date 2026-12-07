"""Kharcha Pocket 4 (owner 2026-12-07): staff kharcha = salary paid + Salary TDS deposited + staff advance given (refund minus) +
wallet / Payment-module money to staff; salary earned is only the staff's baaki (never kharcha). Read-only (ST7301)."""
import os
import sys

import pytest
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import profit_rules  # noqa: E402
from auth_session_helper import BASE_URL, login_session  # noqa: E402

env = dict(line.strip().split("=", 1) for line in open("/app/backend/.env") if "=" in line and not line.startswith("#"))
DB = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]
CID = DB.companies.find_one({"code": "ST7301"})["id"]
SPAN = {"date_from": "2020-01-01", "date_to": "2026-12-31"}
DAYS = {"$gte": SPAN["date_from"], "$lte": SPAN["date_to"]}
NOT_REJECTED = {"$nor": [{"checked_status": "rejected"}]}


@pytest.fixture(scope="module")
def s():
    return login_session("ST7301", "9111107301")


def get(s, path, **params):
    r = s.get(f"{BASE_URL}{path}", params=params, timeout=240)
    assert r.status_code == 200, (path, r.status_code, r.text[:200])
    return r.json()


@pytest.fixture(scope="module")
def card(s):
    return get(s, "/api/dashboard/company-report/current_status_v1", from_date=SPAN["date_from"], to_date=SPAN["date_to"])


def site_ids(card):
    return [x["site_id"] for x in card["site_table"]]


def test_rule_is_on():
    assert profit_rules.staff_paid_rule() and profit_rules.ADVANCE_LABEL.startswith("Staff advance")


def test_salary_kharcha_is_paid_plus_tds_deposited(card):
    ids = site_ids(card)
    paid = sum(p["amount"] * (c.get("allocation_pct") or 0) / 100 for p in DB.salary_payments.find({"company_id": CID, "payment_date": DAYS, **NOT_REJECTED})
               for c in p.get("site_costs") or [] if c.get("site_id") in ids)
    tds = sum(x.get("amount") or 0 for d in DB.salary_tds_deposits.find({"company_id": CID, "deposit_date": DAYS, "is_deleted": {"$ne": True}, **NOT_REJECTED})
              for x in d.get("lines") or [] if x.get("site_id") in ids)
    salary = sum((x.get("cost_components") or {}).get("salary", 0) for x in card["site_table"])
    assert abs(salary - round(paid + tds, 2)) < 0.05, (salary, paid, tds)
    assert abs(card["company_totals"]["salary_paid"] - round(paid, 2)) < 0.05
    assert card["company_totals"]["salary_earned"] > 0   # earned is still shown (baaki), only outside the total


def test_other_cost_drill_has_paid_salary_never_earned(s, card):
    d = get(s, "/api/simple-reports/company/partb-drilldown", field="other_cost", **SPAN)
    sources = {r["source"] for r in d["rows"]}
    assert "Salary paid" in sources and "Salary earned" not in sources and "Legacy salary cash basis" not in sources
    assert d["meta"]["reconciliation_difference"] == 0 and abs(d["meta"]["total"] - card["company_totals"]["other_cost"]) < 0.01


def test_staff_advance_is_money_given_minus_refund(s, card):
    ids = site_ids(card)
    moves = list(DB.payments.find({"company_id": CID, "payment_date": DAYS, "site_id": {"$in": ids}, **NOT_REJECTED,
                                   "source_module": {"$in": ["staff_advance", "staff_advance_refund", "staff_advance_refund_reversal"]}}, {"_id": 0, "amount": 1}))
    d = get(s, "/api/simple-reports/company/partb-drilldown", field="non_supplier_cost", **SPAN)
    adv = [r for r in d["rows"] if r["source"].startswith("Staff advance")]
    assert abs(sum(r["total_amount"] for r in adv) - round(sum(m["amount"] for m in moves), 2)) < 0.01
    opening = {a["id"] for a in DB.staff_advances.find({"company_id": CID, "source_opening_balance_id": {"$nin": [None, ""]}}, {"_id": 0, "id": 1})}
    assert not [r for r in adv if r["source_id"] in opening]   # an opening advance was given before go-live: not today's kharcha
    assert d["meta"]["reconciliation_difference"] == 0


def test_one_number_everywhere(s, card):
    t = card["company_totals"]
    an = get(s, "/api/simple-reports/company/detailed-analysis", **SPAN)
    eb = next(k["expense_breakdown"] for k in an["kpis"] if k.get("drilldown_type") == "expense_aggregate")
    es = get(s, "/api/expense-reports/summary", **SPAN)["sections"]["summary"]
    assert an["grand_totals"]["total_expense"] == t["total_expense"] == eb["total"] == es["total_expense"]
    assert abs(eb["salary"] - es["salary"]) < 0.01 and abs(eb["advance"] - es["advance"]) < 0.01
    sal = get(s, "/api/simple-reports/kpi-drilldown", type="cost_salary", **SPAN)
    kpi = next(k for k in an["kpis"] if k.get("drilldown_type") == "cost_salary")
    assert sal["grand_totals"][0]["value"] == kpi["value"] == eb["salary"]
    assert "Paid" in kpi["label"]
    ck = get(s, "/api/owner-app/v1/check/current-status")
    assert ck["ok"] is True
