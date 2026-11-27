"""Pocket 7, read-only: Aggregate All Expense on four periods. Sum of the popup's heads vs its total vs the Total Expense card."""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from auth_session_helper import BASE_URL, login_session  # noqa: E402

HEADS = ["bills", "supplier_advance_in_total", "transfer_kharcha", "payments_non_supplier", "advance", "pc", "p2_commission", "interest", "daily_kharch", "wallet", "salary", "bg_charges", "fd_loss", "govt_expense"]
today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
fy = today.year if today.month >= 4 else today.year - 1
PERIODS = {
    "aaj": (today, today),
    "is mahine": (today.replace(day=1), today),
    "pichhla saal": (datetime.date(fy - 1, 4, 1), datetime.date(fy, 3, 31)),
    "chuni tareekh": (datetime.date(fy, 6, 10), datetime.date(fy, 9, 20)),
    "is saal (default)": (datetime.date(fy, 4, 1), today),
}
out = []
for code, phone in [a.split(":") for a in sys.argv[1:]]:
    s = login_session(code, phone)
    for name, (a, b) in PERIODS.items():
        r = s.get(f"{BASE_URL}/api/simple-reports/company/detailed-analysis", params={"date_from": str(a), "date_to": str(b)}, timeout=110)
        if r.status_code != 200:
            out.append({"company": code, "period": name, "http": r.status_code, "body": r.text[:200]})
            continue
        kpis = r.json()["kpis"]
        eb = next(k for k in kpis if k.get("drilldown_type") == "expense_aggregate")["expense_breakdown"]
        card = next((k["value"] for k in kpis if k["label"].strip().lower().startswith("total expense") and "special" not in k["label"].lower()), None)
        heads = round(sum(eb.get(h) or 0 for h in HEADS), 2)
        out.append({"company": code, "period": name, "from": str(a), "to": str(b), "total": eb["total"], "heads_sum": heads, "gap": round(eb["total"] - heads, 2),
                    "advance_to_supplier": eb.get("advance_to_supplier"), "transfer_kharcha": eb.get("transfer_kharcha"), "card_total_expense": card,
                    "heads": {h: eb.get(h) for h in HEADS}})
        print(code, name, "total", eb["total"], "heads", heads, "gap", out[-1]["gap"], "| adv_sup", eb.get("advance_to_supplier"), "t_kharcha", eb.get("transfer_kharcha"), "| card", card, flush=True)
json.dump(out, open(f"/app/test_reports/aggregate_check_pocket7_{'_'.join(a.split(':')[0] for a in sys.argv[1:])}.json", "w"), indent=1)
