"""Read-only: the same money (party dues, staff advance, salary due) as told by different website reports, per company. Usage: python3 money_cross.py"""
import json
import os
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

B = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0]
WHO = [("JO2026", "9000000201"), ("FU1750", "9017532522"), ("ST7301", "9111107301"), ("WA2606", "9111102606")]
PATHS = [
    "/api/simple-reports/company/total-party-dues",
    "/api/dues-advance-book",
    "/api/simple-reports/suppliers/due-summary",
    "/api/simple-reports/sites/due-snapshot",
    "/api/outstanding/payables",
    "/api/outstanding/receivables",
    "/api/reports/financial/outstanding-payables",
    "/api/reports/financial/outstanding-receivables",
    "/api/reports/parties/outstanding-summary",
    "/api/p2-reports/pending",
    "/api/simple-reports/people/staff-advance",
    "/api/simple-reports/payments/due-vs-paid",
    "/api/salary-v2/reports/staff-ledger-summary",
    "/api/salary-v2/reports/payment-status",
]


def tops(j, depth=0):
    """Numbers at the top (and in a summary / totals dict) of an answer."""
    out = {}
    if not isinstance(j, dict):
        return out
    for k, v in j.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            out[k] = v
        elif isinstance(v, dict) and depth < 1 and k in ("summary", "totals", "total", "grand_total", "grand", "overall", "stats", "company"):
            out.update({f"{k}.{a}": b for a, b in tops(v, depth + 1).items()})
    return out


def main() -> None:
    result = {}
    for code, phone in WHO:
        s = login_session(code, phone)
        for path in PATHS:
            r = s.get(B + path, timeout=200)
            result[f"{code} {path}"] = tops(r.json()) if r.status_code == 200 else {"status": r.status_code}
            print(code, path, r.status_code, json.dumps(result[f"{code} {path}"])[:600], flush=True)
    json.dump(result, open("/app/memory/t9/money_cross.json", "w"), indent=1)


main()
os._exit(0)
