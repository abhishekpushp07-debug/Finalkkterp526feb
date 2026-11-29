"""Read-only snapshot of every wallet-total screen/report for the 5 test companies: python tests/tools/w_wallet_snap.py <out.json> | diff <a.json> <b.json>."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/tests/tools")
from s_salary_snap import OWNERS, clean, diff  # noqa: E402

FIXED = "date_from=2026-04-01&date_to=2026-10-31"
PATHS = ["/roznamcha/wallets?include_inactive=true", "/roznamcha/wallets", "/roznamcha/low-limit", "/roznamcha/factory-cash", "/daily-kharch/options",
    f"/roznamcha-reports/wallet-balances?{FIXED}", "/roznamcha-reports/wallet-balances?date_to=2026-11-30",
    f"/roznamcha-reports/transfers-summary?{FIXED}", f"/reports/cash-day-book?{FIXED}", "/reports/cash-day-book?date_from=0001-01-01&date_to=2026-11-30",
    f"/simple-reports/company/money-summary?{FIXED}", f"/simple-reports/company/where-money-went?{FIXED}", f"/simple-reports/company/cashflow?{FIXED}",
    "/simple-reports/company/cashflow?date_to=2026-11-30", "/reports/financial/cash-flow?from_date=2026-04-01&to_date=2026-10-31",
    "/reports/financial/summary?from_date=2026-04-01&to_date=2026-10-31"]


def snap(out):
    from auth_session_helper import BASE_URL, login_session
    result = {}
    for code, phone in OWNERS:
        session = login_session(code, phone)
        def read(path):
            r = session.get(f"{BASE_URL}/api{path}", timeout=120)
            result[f"{code} {path}"] = {"status": r.status_code, "body": clean(r.json()) if r.status_code == 200 else r.text[:300]}
            return r
        wallets = []
        for path in PATHS:
            r = read(path)
            if path.endswith("include_inactive=true") and r.status_code == 200:
                wallets = r.json().get("wallets", [])
        for w in wallets[:25]:
            read(f"/roznamcha/ledger/{w['id']}?limit=50")
        print(code, "read", len(wallets), "wallets", sum(not w.get("active", True) for w in wallets), "disabled", flush=True)
    json.dump(result, open(out, "w"), indent=1, sort_keys=True)


if __name__ == "__main__":
    if sys.argv[1] == "diff":
        diff(sys.argv[2], sys.argv[3])
    else:
        snap(sys.argv[1])
