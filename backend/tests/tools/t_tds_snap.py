"""Read-only snapshot of every screen / report the Salary TDS work may touch, for the 5 test companies.
python tests/tools/t_tds_snap.py <out.json>            take a snapshot
python tests/tools/t_tds_snap.py diff <a.json> <b.json> [CODE]   list differences (optionally one company)"""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
sys.path.insert(0, "/app/backend/tests/tools")
from s_salary_snap import OWNERS, PATHS as SALARY_PATHS, clean, walk  # noqa: E402

D = "date_from=2026-04-01&date_to=2026-11-30"
R = "from_date=2026-04-01&to_date=2026-11-30"
PATHS = [
    "/reports/tds-register?fy=2026-27&quarter=FY", "/reports/tds-register?fy=2026-27&quarter=Q3", "/reports/tds-register?fy=2026-27&quarter=Q2",
    f"/audit-book?{D}", f"/ca-book/reports?{D}", f"/ca-book/tally?{D}", f"/reports/bank-book?{R}",
    f"/reports/financial/tax-summary?{R}", f"/reports/financial/outstanding-payables?{R}", f"/reports/financial/outstanding-receivables?{R}",
    f"/reports/financial/cash-flow?{R}", f"/reports/financial/profitability?{R}", f"/reports/financial/summary?{R}",
    f"/simple-reports/company/where-money-went?{D}", f"/simple-reports/company/cashflow?{D}", f"/simple-reports/company/money-summary?{D}",
    f"/simple-reports/company/detailed-analysis?{D}", f"/simple-reports/company/party-individual-aggregate?{D}",
    f"/simple-reports/company/supplier-aggregate?{D}", f"/dues-advance-book?{D}", f"/detailed-reports/total-expense?{D}",
    "/checking/pending", "/payments?page_size=500", "/budget/monthly?month=2026-11-01&as_of=2026-11-28",
] + SALARY_PATHS


def snap(out):
    from auth_session_helper import BASE_URL, login_session
    result = {}
    for code, phone in OWNERS:
        session = login_session(code, phone)
        bad = {}
        for path in PATHS:
            r = session.get(f"{BASE_URL}/api{path}", timeout=180)
            try:
                body = clean(r.json()) if r.status_code == 200 else r.text[:300]
            except ValueError:
                body = f"non-json {len(r.content)} bytes"
            result[f"{code} {path}"] = {"status": r.status_code, "body": body}
            if r.status_code != 200:
                bad[path.split("?")[0]] = r.status_code
        print(code, len(PATHS), "reads; not 200:", bad, flush=True)
    json.dump(result, open(out, "w"), indent=1, sort_keys=True)


def diff(first, second, only=None):
    a, b = json.load(open(first)), json.load(open(second))
    out = []
    for key in sorted(set(a) | set(b)):
        if not only or key.startswith(only):
            walk(a.get(key), b.get(key), key, out)
    print(len(out), "differences")
    for line in out[:400]:
        print(line[:400])


if __name__ == "__main__":
    if sys.argv[1] == "diff":
        diff(*sys.argv[2:5])
    else:
        snap(sys.argv[1])
