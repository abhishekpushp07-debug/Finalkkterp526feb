"""Read-only Pehle / Baad check for Kharcha Pocket 5 (lender): kharcha = interest actually paid (loan payment's interest part;
reversal / lender refund minus) at the loan's site; principal never. Usage: python3 pocket5_interest_check.py CODE PHONE"""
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
ids = [x["site_id"] for x in card.get("site_table") or []]
print("P5_card", code, json.dumps({k: t.get(k) for k in ("other_cost", "total_cost", "total_expense", "interest_paid", "total_interest_accrued", "status_value")}))
loans = {l["id"]: l for l in DB.loans_v2.find({"company_id": CID, "site_id": {"$in": ids}, **NOT_REJECTED}, {"_id": 0, "id": 1, "site_id": 1})}
paid, principal = 0.0, 0.0
for p in DB.loan_payments_v2.find({"company_id": CID, "loan_id": {"$in": list(loans)}, "date": {"$gte": SPAN["from_date"], "$lte": SPAN["to_date"]}, **NOT_REJECTED}):
    paid += p.get("allocation_interest") or 0
    principal += p.get("allocation_principal") or 0
plain = DB.payments.count_documents({"company_id": CID, "party_type": "lender", "source_module": {"$nin": ["loan"]}, **NOT_REJECTED})
print("P5_expected interest_paid", round(paid, 2), "principal_repaid (never kharcha)", round(principal, 2), "plain lender payments", plain)
for field in ("interest_paid", "total_cost", "total_expense"):
    code, dd = get("/api/simple-reports/company/partb-drilldown", field=field, date_from=SPAN["from_date"], date_to=SPAN["to_date"])
    m = dd.get("meta") or {}
    print("P5_drill", field, code, "count", dd.get("count"), {k: m.get(k) for k in ("total", "headline_total", "reconciliation_difference")})
code, an = get("/api/simple-reports/company/detailed-analysis", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
eb = next((k.get("expense_breakdown") for k in an.get("kpis", []) if k.get("expense_breakdown")), {}) or {}
print("P5_analysis", code, (an.get("grand_totals") or {}).get("total_expense"), {k: eb.get(k) for k in ("total", "interest")})
code, es = get("/api/expense-reports/summary", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
sm = (es.get("sections") or {}).get("summary") or {}
print("P5_expense_report", code, {k: sm.get(k) for k in ("total_expense", "interest")})
code, tr = get("/api/simple-reports/company/site-trace", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
print("P5_site_trace", code, "broken", len([b for b in (tr.get("bridges") or []) if not b.get("ok", True) or b.get("matches") is False]))
code, ck = get("/api/owner-app/v1/check/current-status")
print("P5_owner_app_check", code, ck.get("ok"))
