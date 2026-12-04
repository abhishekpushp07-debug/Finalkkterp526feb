"""T1 read-only probe: govt receipt summary by status + other income totals (ST7301)."""
import sys
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

API = f"{BASE_URL}/api"
o = login_session("ST7301", "9111107301")
for st in (None, "rejected", "checked", "unchecked"):
    r = o.get(f"{API}/govt-receipts-summary", params={"checked_status": st} if st else {})
    print("SUMMARY", st, r.status_code, r.text[:600])
r = o.get(f"{API}/govt-receipts", params={"checked_status": "rejected"})
for x in r.json().get("receipts", r.json().get("items", [])):
    print("REJ", {k: x.get(k) for k in ("receipt_no", "gross_amount", "net_amount", "retention_deduction", "record_type")})
e = o.get(f"{API}/other-income/entries").json()
rows = e.get("entries", [])
print("OI keys", [k for k in e.keys()])
print("OI sum non-rejected", round(sum(x.get("total_amount") or 0 for x in rows if x.get("checked_status") != "rejected"), 2),
      "sum all", round(sum(x.get("total_amount") or 0 for x in rows), 2), "count", len(rows))
led = o.get(f"{API}/other-income/reports/ledger").json()
print("LEDGER", str(led)[:500])
