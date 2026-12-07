"""Read-only GET check for Phase 1 Pocket 1: Advance to Supplier is shown but never inside Total Expense."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

CODE, PHONE = sys.argv[1:3]
s = login_session(CODE, PHONE)
SPAN = {"from_date": "2020-01-01", "to_date": "2026-12-31"}


def get(path, **p):
    r = s.get(f"{BASE_URL}{path}", params=p, timeout=240)
    return r.status_code, (r.json() if r.headers.get("content-type", "").startswith("application/json") else {})


code, card = get("/api/dashboard/company-report/current_status_v1", **SPAN)
t = card.get("company_totals", {})
keys = ("total_bill_value", "advance_to_supplier", "total_cost", "transfer_kharcha", "total_expense", "status_value", "calculation_basis")
print("C1_card", code, json.dumps({k: t.get(k) for k in keys}))
formula = round((t.get("total_bill_value") or 0) + (t.get("total_cost") or 0) + (t.get("transfer_kharcha") or 0), 2)
print("C1_formula_without_advance", formula, "diff", round((t.get("total_expense") or 0) - formula, 2))
bad = [x.get("site_name") for x in card.get("sites", []) if abs((x.get("total_expense") or 0) - ((x.get("total_bill_value") or 0)
       + (x.get("total_cost") or 0) + (x.get("transfer_kharcha") or 0))) > 1]
print("C1_sites", len(card.get("sites", [])), "sites_with_advance_inside", len(bad))

code, dd = get("/api/simple-reports/company/partb-drilldown", field="total_expense", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
print("C2_drill_total_expense", code, {k: dd.get(k) for k in ("total", "card_total", "count", "reconciles", "matches") if k in dd})
code, da = get("/api/simple-reports/company/partb-drilldown", field="advance_to_supplier", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
print("C2_drill_advance", code, {k: da.get(k) for k in ("total", "count", "info_only") if k in da})

code, an = get("/api/simple-reports/company/detailed-analysis", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
gt = an.get("grand_totals") or an.get("part_b", {}).get("grand_totals") or {}
print("C3_analysis", code, {k: gt.get(k) for k in ("total_expense", "advance_to_supplier", "supplier_advance_in_total") if k in gt})

code, tr = get("/api/simple-reports/company/site-trace", date_from=SPAN["from_date"], date_to=SPAN["to_date"])
br = [b for b in (tr.get("bridges") or []) if not b.get("ok", True)]
print("C4_site_trace", code, "bridges", len(tr.get("bridges") or []), "broken", json.dumps(br)[:400])

code, ck = get("/api/owner-app/v1/check/current-status")
print("C5_owner_app_check", code, json.dumps(ck)[:400])
