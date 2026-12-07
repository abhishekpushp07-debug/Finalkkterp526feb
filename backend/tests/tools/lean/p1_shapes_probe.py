"""Read-only shape probe for Pocket 1 (supplier advance info-only). GET only."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

s = login_session("ST7301", "9111107301")
SP = {"date_from": "2020-01-01", "date_to": "2026-12-31"}


def g(path, **p):
    r = s.get(f"{BASE_URL}{path}", params=p, timeout=240)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, {}


c, card = g("/api/dashboard/company-report/current_status_v1", from_date="2020-01-01", to_date="2026-12-31")
print("card keys", list(card.keys())[:30])
st = card.get("site_table") or []
print("site_table", len(st), json.dumps(st[0])[:600] if st else None)
c, dd = g("/api/simple-reports/company/partb-drilldown", field="total_expense", **SP)
print("dd keys", list(dd.keys()), json.dumps(dd.get("meta"))[:600])
print("dd sources", sorted({r.get("source") for r in dd.get("rows", [])}))
c, da = g("/api/simple-reports/company/partb-drilldown", field="advance_to_supplier", **SP)
print("da meta", json.dumps(da.get("meta"))[:500])
c, an = g("/api/simple-reports/company/detailed-analysis", **SP)
print("an keys", list(an.keys()))
c, tr = g("/api/simple-reports/company/site-trace", **SP)
print("trace keys", list(tr.keys()), json.dumps(tr.get("bridges"))[:900])
c, rp = g("/api/owner-app/v1/reports/current-status")
print("owner report", c, json.dumps(rp)[:2500])
