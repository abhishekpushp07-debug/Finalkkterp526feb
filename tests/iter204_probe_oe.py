import sys, json
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session, BASE_URL
SB = "773bec4c-ef2f-417a-a70d-353efdfb07d7"
o = login_session("FU1750", "9017532522")
b = login_session("FU1750", "9017532603")
for name, s, p in [("owner_siteB", o, {"site_id": SB}), ("viewerB", b, {}), ("owner_all", o, {})]:
    r = s.get(f"{BASE_URL}/api/other-expenses/summary", params=p).json()
    print(name, r.get("filters"), r.get("by_site"), {k: (v["total"], v.get("by_site")) for k, v in r.get("details", {}).items()})
for name, s in [("owner", o), ("viewerB", b)]:
    r = s.get(f"{BASE_URL}/api/detailed-reports/total-expense", params={"sites": SB} if name == "owner" else {}).json()
    print(name, "total-expense", r["summary"], [(c.get("expense_module"), c.get("amount")) for c in r["cards"]][:15])
