"""T1 iter426 exploration (read-only): card keys, drill row shapes, WA2606 analysis vs card diff."""
import json
import sys
from collections import Counter, defaultdict

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

SP = {"date_from": "2020-01-01", "date_to": "2026-12-31"}
for code, phone in (("ST7301", "9111107301"), ("WA2606", "9111102606")):
    s = login_session(code, phone)
    g = lambda p, **k: s.get(f"{BASE_URL}{p}", params=k, timeout=240)
    card = g("/api/dashboard/company-report/current_status_v1", from_date=SP["date_from"], to_date=SP["date_to"]).json()
    t = card["company_totals"]
    print(code, "TOTALS", json.dumps({k: v for k, v in t.items() if isinstance(v, (int, float))}))
    d = g("/api/simple-reports/company/partb-drilldown", field="non_supplier_cost", **SP).json()
    print(code, "nsc row keys", list(d["rows"][0].keys()) if d["rows"] else None)
    print(code, "nsc sources", Counter(r["source"].split(" (")[0][:60] for r in d["rows"]).most_common(15))
    sp = g("/api/simple-reports/company/partb-drilldown", field="supplier_payment", **SP).json()
    print(code, "sp sources", Counter(r["source"][:40] for r in sp["rows"]).most_common(5))
    te = g("/api/simple-reports/company/partb-drilldown", field="total_expense", **SP).json()
    fam = defaultdict(float)
    for r in te["rows"]:
        fam[r["source"].split(" (")[0][:50]] += r.get("total_amount") or 0
    print(code, "te by source", {k: round(v, 2) for k, v in fam.items()})
    an = g("/api/simple-reports/company/detailed-analysis", **SP).json()
    print(code, "analysis gt", json.dumps(an.get("grand_totals"))[:1500])
    es = g("/api/expense-reports/summary", **SP).json()
    print(code, "expense summary", json.dumps(es["sections"]["summary"])[:1200])
    for path, params in (("/api/owner-app/v1/reports/total-party-dues.type", {}), ("/api/owner-app/v1/reports/total-party-dues.party", {}),
                         ("/api/owner-app/v1/reports/total-party-dues.party", {"type": "supplier"}),
                         ("/api/owner-app/v1/reports/total-party-dues.type", {"type": "supplier"}),
                         ("/api/owner-app/v1/reports/total-party-dues.type", {"type": ""})):
        r = g(path, **params)
        print(code, path, params, r.status_code, r.text[:250])
