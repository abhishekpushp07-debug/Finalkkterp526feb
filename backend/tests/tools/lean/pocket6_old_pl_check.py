"""Kharcha Pocket 6 (read-only): do the older P&L screens (Site-wise P&L, Site Performance) show the card's kharcha?
(Profit Settings routes are not mounted: /api/profit-settings/* answers 404, so there is no such screen.)
python3 tests/tools/lean/pocket6_old_pl_check.py ST7301 WA2606"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from auth_session_helper import BASE_URL, login_session

PHONES = {"ST7301": "9111107301", "WA2606": "9111102606"}
F, T = "2026-04-01", "2026-12-31"


def run(code):
    s = login_session(code, PHONES[code])
    get = lambda p, **q: s.get(f"{BASE_URL}{p}", params=q, timeout=300).json()
    card = get("/api/dashboard/company-report/current_status_v1", from_date=F, to_date=T)
    ct, rows = card["company_totals"], {r["site_id"]: r for r in card["site_table"]}
    an = get("/api/simple-reports/company/detailed-analysis", date_from=F, date_to=T)
    eb = next(k["expense_breakdown"] for k in an["kpis"] if k.get("expense_breakdown"))
    legacy = get("/api/reports/site-profit", from_date=F, to_date=T)
    perf = get("/api/reports/projects/site-performance", period="custom", from_date=F, to_date=T)["sections"]["by_site"]
    print(f"== {code}  card total_expense {ct['total_expense']}  Insights {eb['total']}")
    print("   Site-wise P&L total_cost", legacy["total_cost"], "| Site Performance sum", round(sum(p["total_expense"] for p in perf), 2),
          "| card − transfers + FD loss", round(ct["total_expense"] + sum(p["fd_principal_loss"] for p in perf), 2))
    bad = 0
    for x in perf:
        r = rows.get(x["site_id"])
        if not r:
            continue
        want = round(r["total_expense"] - r["transfer_kharcha"] + x["fd_principal_loss"], 2)
        if abs(x["total_expense"] - want) > 0.01:
            bad += 1
            print(f"   site {x['name'][:28]:28} old {x['total_expense']:>14,.2f}  card {want:>14,.2f}  diff {x['total_expense'] - want:>12,.2f}"
                  f"  (sal {x['salary']} vs {r['cost_components']['salary']}, int {x['interest']} vs {r['cost_components']['interest_paid']},"
                  f" nsc {x['non_supplier_payments']} vs {r['non_supplier_cost']}, bills {x['supplier_bills']} vs {r['total_bill_value']})")
    print(f"   sites not matching card: {bad}")
    return bad


if __name__ == "__main__":
    sys.exit(1 if sum(run(c) for c in (sys.argv[1:] or PHONES)) else 0)
