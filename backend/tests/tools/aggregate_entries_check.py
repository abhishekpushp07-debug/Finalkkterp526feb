"""Pocket 7, read-only: every head of Aggregate All Expense against its own entries (the entry list behind Total Expense)."""
import collections
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
fy = today.year if today.month >= 4 else today.year - 1
PERIODS = {"aaj": (today, today), "is mahine": (today.replace(day=1), today), "pichhla saal": (datetime.date(fy - 1, 4, 1), datetime.date(fy, 3, 31)),
           "chuni tareekh": (datetime.date(fy, 6, 10), datetime.date(fy, 9, 20)), "is saal": (datetime.date(fy, 4, 1), today)}
out = []
for code, phone in [a.split(":") for a in sys.argv[1:]]:
    s = login_session(code, phone)
    for name, (a, b) in PERIODS.items():
        q = {"date_from": str(a), "date_to": str(b)}
        eb = next(k for k in s.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params=q, timeout=110).json()["kpis"]
                  if k.get("drilldown_type") == "expense_aggregate")["expense_breakdown"]
        d = s.get(f"{BASE_URL}/api/simple-reports/company/partb-drilldown", params={"field": "total_expense", **q}, timeout=110).json()
        by = collections.defaultdict(float)
        for row in d.get("rows") or []:
            by["Bill ne challan ki jagah li" if (row.get("source") or "").startswith("Bill ne challan") else row.get("source")] += row.get("total_amount") or 0
        by = {k: round(v, 2) for k, v in by.items() if round(v, 2)}
        out.append({"company": code, "period": name, **q, "aggregate": {k: v for k, v in eb.items() if isinstance(v, (int, float)) and v},
                    "entries_by_source": by, "entries_total": d.get("meta", {}).get("total"), "rows_complete": d.get("rows_complete")})
        print(code, name, "| aggregate", out[-1]["aggregate"], "| entries", by, "| entries total", out[-1]["entries_total"], flush=True)
json.dump(out, open(f"/app/test_reports/aggregate_entries_pocket7_{'_'.join(a.split(':')[0] for a in sys.argv[1:])}.json", "w"), indent=1)
