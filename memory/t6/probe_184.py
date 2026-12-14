import json, sys
sys.path.append("/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

m = json.load(open("/app/test_reports/full175/manifest.json"))
a, b = m["masters"]["F175A"]["id"], m["masters"]["F175B"]["id"]
s = login_session("FU1750", "9017532522")
W = f"{BASE_URL}/api/wp-reports"


def get(path, **p):
    r = s.get(f"{W}/{path}", params=p, timeout=180)
    return r.status_code, r.json()


for label, p in (("S4 all", {"site_id": a}), ("S4 Mar", {"site_id": a, "date_from": "2026-03-01", "date_to": "2026-03-31"}),
                 ("S4 May", {"site_id": a, "date_from": "2026-05-01", "date_to": "2026-05-31"}),
                 ("S4 B Mar", {"site_id": b, "date_from": "2026-03-01", "date_to": "2026-03-31"})):
    code, j = get("S4-movement-variance", **p)
    print(label, code, "rows", len(j.get("data") or []), "months", [(x["month"], x["actual_value"], x["coverage"]) for x in j["sections"]["months"]])
    for r in (j.get("data") or [])[:4]:
        print("   ", r)
code, j = get("M3-monthly-trend", site_id=a)
print("M3", code, len(j["data"]), j["data"][:2])
tx = s.get(f"{BASE_URL}/api/detailed-reports/inventory-transactions", params={"sites": a, "txn_types": "consumption,issue,return_in",
           "date_from": "2026-03-01", "date_to": "2026-03-31", "page": 1, "limit": 200}, timeout=180).json()
for c in tx.get("cards") or []:
    print("TX", c.get("id"), c.get("txn_type"), c.get("txn_date"), c.get("total_amount"), c.get("source_consumption_id"))
