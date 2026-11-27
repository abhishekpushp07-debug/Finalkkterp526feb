"""Pocket 7, read-only: the two company-level heads (loan interest, FD principal loss) against their own entries."""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
fy = today.year if today.month >= 4 else today.year - 1
PERIODS = {"aaj": (today, today), "is mahine": (today.replace(day=1), today), "pichhla saal": (datetime.date(fy - 1, 4, 1), datetime.date(fy, 3, 31)),
           "chuni tareekh": (datetime.date(fy, 6, 10), datetime.date(fy, 9, 20)), "is saal": (datetime.date(fy, 4, 1), today)}
for code, phone in [a.split(":") for a in sys.argv[1:]]:
    s = login_session(code, phone)
    for name, (a, b) in PERIODS.items():
        q = {"date_from": str(a), "date_to": str(b)}
        eb = next(k for k in s.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params=q, timeout=110).json()["kpis"]
                  if k.get("drilldown_type") == "expense_aggregate")["expense_breakdown"]
        d = s.get(f"{BASE_URL}/api/simple-reports/company/partb-drilldown", params={"field": "interest_accrued", **q}, timeout=110).json()
        rows = d.get("rows") or []
        own = round(sum(r.get("total_amount") or r.get("amount") or 0 for r in rows), 2)
        print(code, name, "| interest head", eb.get("interest"), "| own entries", own, "rows", len(rows), "meta total", (d.get("meta") or {}).get("total"), "| fd_loss head", eb.get("fd_loss"), flush=True)
        if name == "is saal" and rows:
            print("   sample row", {k: rows[0][k] for k in list(rows[0])[:9]})
