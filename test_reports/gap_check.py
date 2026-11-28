"""Pocket 7: verify Aggregate.total - CurrentStatusCard.total_expense == interest + fd_loss + salary_company_level."""
import datetime, os, sys
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
fy = today.year if today.month >= 4 else today.year - 1
CASES = [
    ("FU1750", "9017532522", "is saal", datetime.date(fy, 4, 1), today),
    ("FU1750", "9017532522", "pichhla saal", datetime.date(fy - 1, 4, 1), datetime.date(fy, 3, 31)),
    ("JO2026", "9000000201", "pichhla saal", datetime.date(fy - 1, 4, 1), datetime.date(fy, 3, 31)),
    ("WA2606", "9111102606", "is mahine", today.replace(day=1), today),
]
for code, phone, name, a, b in CASES:
    s = login_session(code, phone)
    q = {"date_from": str(a), "date_to": str(b)}
    da = s.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params=q, timeout=110).json()
    eb = next(k for k in da["kpis"] if k.get("drilldown_type") == "expense_aggregate")["expense_breakdown"]
    sal_cl = da.get("profit_components", {}).get("salary_company_level", 0) or 0
    cs = s.get(f"{BASE_URL}/api/dashboard/company-report/current_status_v1", params={"from_date": str(a), "to_date": str(b)}, timeout=110).json()
    card = cs["company_totals"]["total_expense"]
    expected_gap = (eb.get("interest") or 0) + (eb.get("fd_loss") or 0) + sal_cl
    actual_gap = round(eb["total"] - card, 2)
    delta = round(actual_gap - expected_gap, 2)
    print(f"{code} {name}: aggregate={eb['total']} card={card} gap={actual_gap} expected(int+fd+sal_cl)={round(expected_gap,2)} delta={delta}  [int={eb.get('interest')} fd={eb.get('fd_loss')} sal_cl={sal_cl}]")
