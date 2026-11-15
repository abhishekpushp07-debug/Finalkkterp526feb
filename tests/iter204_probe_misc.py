import sys
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL
SB = "773bec4c-ef2f-417a-a70d-353efdfb07d7"
a = login_session("FU1750", "9017532602")
r = a.get(f"{BASE_URL}/api/detailed-reports/p2-deals", params={"sites": SB})
print("viewerA p2-deals sites=SiteB:", r.status_code, r.json().get("total"))
r = a.get(f"{BASE_URL}/api/sites")
d = r.json(); d = d.get("sites", d) if isinstance(d, dict) else d
print("viewerA /api/sites:", r.status_code, [s.get("name") for s in d])
n = login_session("JO2026", "9000000209")
for ep in ["bills", "payments", "p2-deals", "total-expense", "salary-payments"]:
    print("noaccess", ep, n.get(f"{BASE_URL}/api/detailed-reports/{ep}").status_code)
print("noaccess p2-reports", n.get(f"{BASE_URL}/api/p2-reports/deal-summary").status_code, "p2 dashboard?", n.get(f"{BASE_URL}/api/other-expenses/summary").status_code)
x = login_session("JO2026", "9000000201")
print("JO owner on FU deal", x.get(f"{BASE_URL}/api/p2/deals/a8c2c93c-c4c2-4336-a6b1-0f6c24ae3d57").status_code)
