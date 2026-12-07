"""Read-only Pehle / Baad check for Kharcha Pocket 4 (staff): kharcha = salary paid + staff advance given (refund minus) + wallet to staff +
Salary TDS deposited; salary earned is only the staff's baaki. Usage: python3 pocket4_staff_kharcha_check.py CODE PHONE"""
import json
import sys

from pymongo import MongoClient

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

CODE, PHONE = sys.argv[1:3]
s = login_session(CODE, PHONE)
SPAN = {"from_date": "2020-01-01", "to_date": "2026-12-31"}
env = dict(line.strip().split("=", 1) for line in open("/app/backend/.env") if "=" in line and not line.startswith("#"))
DB = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]
CID = DB.companies.find_one({"code": CODE})["id"]
NOT_REJECTED = {"$nor": [{"checked_status": "rejected"}]}


def get(path, **p):
    r = s.get(f"{BASE_URL}{path}", params=p, timeout=240)
    return r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else {})


code, card = get("/api/dashboard/company-report/current_status_v1", **SPAN)
t = card.get("company_totals", {})
sites = card.get("site_table") or []
ids = [x["site_id"] for x in sites]
print("P4_card", code, json.dumps({k: t.get(k) for k in ("non_supplier_cost", "other_cost", "total_expense", "salary_earned", "salary_paid", "status_value")}))
print("P4_card_salary_component", round(sum((x.get("cost_components") or {}).get("salary", 0) for x in sites), 2))

days = {"$gte": SPAN["from_date"], "$lte": SPAN["to_date"]}
paid = 0.0
for p in DB.salary_payments.find({"company_id": CID, "payment_date": days, **NOT_REJECTED}, {"_id": 0, "amount": 1, "site_costs": 1}):
    paid += sum(p["amount"] * (c.get("allocation_pct") or 0) / 100 for c in p.get("site_costs") or [] if c.get("site_id") in ids)
tds = 0.0
for d in DB.salary_tds_deposits.find({"company_id": CID, "deposit_date": days, "is_deleted": {"$ne": True}, **NOT_REJECTED}, {"_id": 0, "lines": 1}):
    tds += sum(x.get("amount") or 0 for x in d.get("lines") or [] if x.get("site_id") in ids)
adv = {}
for p in DB.payments.find({"company_id": CID, "payment_date": days, "site_id": {"$in": ids}, **NOT_REJECTED,
                           "source_module": {"$in": ["staff_advance", "staff_advance_refund", "staff_advance_refund_reversal"]}}, {"_id": 0, "amount": 1, "source_module": 1}):
    adv[p["source_module"]] = round(adv.get(p["source_module"], 0) + p["amount"], 2)
print("P4_expected salary_paid", round(paid, 2), "salary_tds_deposited", round(tds, 2), "advance_moves", adv, "advance_net", round(sum(adv.values()), 2))

for field in ("non_supplier_cost", "other_cost", "total_expense"):
    code, dd = get("/api/simple-reports/company/partb-drilldown", field=field, date_from=SPAN["from_date"], date_to=SPAN["to_date"])
    m = dd.get("meta") or {}
    print("P4_drill", field, code, "count", dd.get("count"), {k: m.get(k) for k in ("total", "headline_total", "reconciliation_difference")})
code, an = get("/api/simple-reports/company/detailed-analysis", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
eb = next((k.get("expense_breakdown") for k in an.get("kpis", []) if k.get("expense_breakdown")), {}) or {}
print("P4_analysis", code, (an.get("grand_totals") or {}).get("total_expense"), {k: eb.get(k) for k in ("total", "salary", "advance", "payments_non_supplier")})
code, es = get("/api/expense-reports/summary", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
sm = (es.get("sections") or {}).get("summary") or {}
print("P4_expense_report", code, {k: sm.get(k) for k in ("total_expense", "salary", "advance", "payments")})
code, tr = get("/api/simple-reports/company/site-trace", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
print("P4_site_trace", code, "broken", len([b for b in (tr.get("bridges") or []) if not b.get("ok", True) or b.get("matches") is False]))
code, ck = get("/api/owner-app/v1/check/current-status")
print("P4_owner_app_check", code, ck.get("ok"))
