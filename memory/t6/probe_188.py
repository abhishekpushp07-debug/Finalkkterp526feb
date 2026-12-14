import json, sys
sys.path.append("/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

m = json.load(open("/app/test_reports/full175/manifest.json"))
proc = json.load(open("/app/test_reports/full175/procurement_stock.json"))
a, b = m["masters"]["F175A"]["id"], m["masters"]["F175B"]["id"]
s = login_session("FU1750", "9017532522")
R = f"{BASE_URL}/api/simple-reports"
print("bills", proc["source_ids"].get("bill_1"), proc["source_ids"].get("bill_2"))
for cut in ("2026-02-28", "2026-03-31", "2026-04-30", "2026-12-31"):
    j = s.get(f"{R}/sites/due-snapshot", params={"date_from": "2026-01-01", "date_to": cut, "site_ids": f"{a},{b}"}, timeout=180).json()
    print(cut, "keys", sorted(j)[:30])
    print("  table", j.get("table"))
    print("  sections", {k: (len(v) if isinstance(v, list) else v) for k, v in (j.get("sections") or {}).items()})
    print("  tiles", j.get("tiles"))
j = s.get(f"{R}/sites/due-snapshot", params={"date_from": "2026-01-01", "date_to": "2026-12-31", "site_ids": f"{a},{b}"}, timeout=180).json()
for k, v in j.items():
    if isinstance(v, list) and v:
        print("LIST", k, len(v), v[0])
for k, v in (j.get("sections") or {}).items():
    if isinstance(v, list) and v:
        print("SEC", k, len(v), v[0])
for label, p in (("company", {}), ("siteA", {"site_ids": a})):
    j = s.get(f"{R}/company/money-summary", params={"date_from": "2026-01-01", "date_to": "2026-12-31", **p}, timeout=180).json()
    print(label, "keys", sorted(j))
    print("  summary", j.get("sections", {}).get("summary"))
    print("  tiles", j.get("tiles"))
    print("  sections", {k: (len(v) if isinstance(v, list) else type(v).__name__) for k, v in (j.get("sections") or {}).items()})
    for bnk in j.get("sections", {}).get("bank_positions", [])[:5]:
        print("  bank", bnk)
    print("  basis", str(j.get("basis"))[:300], j.get("bank_scope"), j.get("scope"))
