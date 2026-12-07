"""Read-only HTTP half of individual_audit.py: card, dues book, Insights individual / supplier aggregates (GET only)."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

CODE, PHONE = (sys.argv[1:3] if len(sys.argv) > 2 else ("ST7301", "9111107301"))
s = login_session(CODE, PHONE)
get = lambda path, **p: s.get(f"{BASE_URL}{path}", params=p, timeout=180)
card = get("/api/dashboard/company-report/current_status_v1", from_date="2020-01-01", to_date="2026-12-31").json()["company_totals"]
print("X_card", json.dumps({k: card.get(k) for k in ("total_bill_value", "advance_to_supplier", "non_supplier_cost", "other_cost", "pc_cost",
                                                    "total_expense", "supplier_payment", "supplier_paid", "calculation_basis") if k in card}))
print("X_card_keys", sorted(card.keys()))
book = get("/api/dues-advance-book").json()
print("V_dues_by_type", json.dumps({t["type"]: {k: t["total"][k] for k in ("count", "billed", "paid", "dues", "advance")} for t in book.get("types", [])}))
ind = get("/api/simple-reports/company/party-individual-aggregate", from_date="2020-01-01", to_date="2026-12-31")
sup = get("/api/simple-reports/company/supplier-aggregate", from_date="2020-01-01", to_date="2026-12-31")
for name, r in (("Y_individual", ind), ("Y_supplier", sup)):
    d = r.json() if r.status_code == 200 else {}
    rows = d.get("parties") or d.get("suppliers") or d.get("individuals") or []
    kinds = {}
    for x in rows:
        k = x.get("party_type") or "-"
        kinds[k] = kinds.get(k, 0) + 1
    print(name, r.status_code, "types", kinds, "grand_total", d.get("grand_total"))
