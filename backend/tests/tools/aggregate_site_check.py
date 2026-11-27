import sys, os
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session
HEADS = ["bills", "payments_non_supplier", "advance", "pc", "p2_commission", "interest", "daily_kharch", "wallet", "salary", "bg_charges", "fd_loss", "govt_expense"]
s = login_session("FU1750", "9017532522")
DF, DT = "2026-04-01", "2026-11-30"
SITE_B = "773bec4c-ef2f-417a-a70d-353efdfb07d7"
for params in ({}, {"site_ids": SITE_B}):
    r = s.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params={"date_from": DF, "date_to": DT, **params}, timeout=110)
    k = r.json()["kpis"]
    eb = next(x for x in k if x.get("drilldown_type") == "expense_aggregate")["expense_breakdown"]
    print(params, "total", eb["total"], "heads", round(sum(eb.get(h) or 0 for h in HEADS), 2), "adv_sup", eb["advance_to_supplier"], "t_kh", eb["transfer_kharcha"])
    cs = s.get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": DF, "to_date": DT, **({"site_id": SITE_B} if params else {})}, timeout=110).json()
    t = cs["company_totals"]
    print("  current status total_expense", t.get("total_expense"), "adv_sup", t.get("advance_to_supplier"), "t_kh", t.get("transfer_kharcha"))
