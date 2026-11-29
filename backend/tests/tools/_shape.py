"""Diagnostic (read-only): prints the summary keys of the reports Salary TDS touches (ST7301)."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402

D = "date_from=2026-04-01&date_to=2026-12-31"
R = "from_date=2026-04-01&to_date=2026-12-31"
s = login_session("ST7301", "9111107301")
for path in sys.argv[1:] or [
        f"/reports/financial/outstanding-payables?{R}", f"/simple-reports/company/money-summary?{D}", f"/reports/financial/tax-summary?{R}",
        f"/simple-reports/sites/money-snapshot?{D}", f"/simple-reports/company/cashflow?{D}", f"/reports/financial/cash-flow?{R}",
        f"/detailed-reports/total-expense?{D}", f"/dues-advance-book?{D}", f"/simple-reports/company/total-party-dues?{D}",
        f"/salary-v2/reports/staff-ledger-summary", f"/reports/financial/summary?{R}", f"/reports/parties/credit-analysis"]:
    r = s.get(f"{BASE_URL}/api{path}", timeout=180)
    print("==", path.split("?")[0], r.status_code)
    if r.status_code != 200:
        print(r.text[:300]); continue
    body = r.json()
    sections = body.get("sections") or {}
    print("  top:", list(body)[:14])
    print("  sections:", {k: (len(v) if isinstance(v, list) else "dict") for k, v in sections.items()})
    summary = sections.get("summary") or body.get("summary") or body.get("tiles") or {}
    print("  summary:", json.dumps(summary)[:900])
