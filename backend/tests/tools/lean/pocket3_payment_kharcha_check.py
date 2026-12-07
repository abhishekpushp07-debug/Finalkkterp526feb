"""Read-only Pehle / Baad check for Kharcha Pocket 3: every payment to a labour contractor / subcontractor / bank / govt / new type
(bank, cash or wallet; Payment + TDS = its full amount) is kharcha; supplier payment stays only shown (Supplier type only).
Usage: python3 pocket3_payment_kharcha_check.py CODE PHONE"""
import json
import os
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
MIRRORS = ["salary", "salary_payout_reversal", "loan", "staff_advance", "staff_advance_refund", "staff_advance_refund_reversal"]


def get(path, **p):
    r = s.get(f"{BASE_URL}{path}", params=p, timeout=240)
    return r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else {})


code, card = get("/api/dashboard/company-report/current_status_v1", **SPAN)
t = card.get("company_totals", {})
keys = ("non_supplier_cost", "total_cost", "total_expense", "supplier_payment", "advance_to_supplier", "status_value")
print("P3_card", code, json.dumps({k: t.get(k) for k in keys}))
site_ids = [x["site_id"] for x in card.get("site_table") or []]

# What the settled-liability payments of the Pocket 3 types add (same population as kharcha_live.payment_query, minus the old exclusion).
base = {"company_id": CID, "payment_date": {"$gte": SPAN["from_date"], "$lte": SPAN["to_date"]}, "site_id": {"$in": site_ids},
        "party_type": {"$nin": ["supplier", "lender", "staff"]}, "cost_basis": "liability_settlement", "source_expense_id": {"$in": [None, ""]},
        "source_module": {"$nin": MIRRORS}, "$nor": [{"checked_status": "rejected"}]}
add = {}
for p in DB.payments.find(base, {"_id": 0, "party_type": 1, "amount": 1, "source_module": 1, "tds_amount": 1}):
    k = (p.get("party_type"), "wallet" if p.get("source_module") == "wallet_spend" else "reversal" if p.get("source_module") == "payment_reversal" else "payment")
    a = add.setdefault(k, [0, 0.0, 0.0])
    a[0] += 1
    a[1] += p.get("amount") or 0
    a[2] += p.get("tds_amount") or 0
print("P3_settled_liability_payments", {f"{k[0]}/{k[1]}": [v[0], round(v[1], 2), round(v[2], 2)] for k, v in sorted(add.items())},
      "total", round(sum(v[1] for v in add.values()), 2))
sup = list(DB.payments.aggregate([{"$match": {"company_id": CID, "payment_date": base["payment_date"], "site_id": {"$in": site_ids}, "party_type": "supplier",
                                         "$nor": [{"checked_status": "rejected"}]}}, {"$group": {"_id": None, "t": {"$sum": "$amount"}}}]))
print("P3_supplier_only_payments", round(sup[0]["t"], 2) if sup else 0.0)

for field in ("non_supplier_cost", "supplier_payment", "total_expense"):
    code, dd = get("/api/simple-reports/company/partb-drilldown", field=field, date_from=SPAN["from_date"], date_to=SPAN["to_date"])
    m = dd.get("meta") or {}
    print("P3_drill", field, code, "count", dd.get("count"), {k: m.get(k) for k in ("total", "headline_total", "reconciliation_difference", "info_only")})

code, an = get("/api/simple-reports/company/detailed-analysis", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
gt = an.get("grand_totals") or an.get("part_b", {}).get("grand_totals") or {}
print("P3_analysis", code, {k: gt.get(k) for k in ("total_expense", "non_supplier_cost", "supplier_payment") if k in gt})
agg = next((k for k in an.get("kpis", []) if (k.get("expense_breakdown") or {}).get("total") is not None), {})
eb = agg.get("expense_breakdown") or {}
print("P3_kpi41", {k: eb.get(k) for k in ("total", "payments_non_supplier", "supplier_payments_excl")})
code, es = get("/api/expense-reports/summary", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
sm = (es.get("sections") or {}).get("summary") or {}
print("P3_expense_report", code, {k: sm.get(k) for k in ("total_expense", "payments", "advance", "supplier_bills")})
code, tr = get("/api/simple-reports/company/site-trace", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
print("P3_site_trace", code, "broken", len([b for b in (tr.get("bridges") or []) if not b.get("ok", True)]))
code, ck = get("/api/owner-app/v1/check/current-status")
print("P3_owner_app_check", code, json.dumps(ck)[:300])
