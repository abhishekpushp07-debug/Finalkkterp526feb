"""UI fixture: a final Rejected posted stock opening and a final Rejected draft (TEST T2T UI ...), for the OpeningBalancesPage checks."""
import sys, time, uuid
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session
from test_rejected_openings_iter396 import call, ok, one, verify
from test_opening_reject_cross_t2t import TAG, opening, party

API = f"{BASE_URL}/api"
owner = login_session("ST7301", "9111107301")
first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
sites = ok(call(owner.get, f"{API}/sites"))
site = {s["name"]: s["id"] for s in (sites.get("sites", sites) if isinstance(sites, dict) else sites)}["S1 Site"]
row = next(r for r in ok(call(owner.get, f"{API}/site-transfers/available-stock/{site}"))["items"] if not r["source_wp_stage_id"])
item = ok(call(owner.post, f"{API}/items", json={"name": f"TEST {TAG} UI Item", "unit": "bag", "category_id": one("items", row["item_id"]).get("category_id")}))
item = item.get("item", item)
o = {"stock": opening(owner, "stock", item["id"], 300, site_id=site, quantity=3, unit="bag"),
     "draft": opening(owner, "party", party(owner, "supplier", site, "UI Draft")["id"], 40, post=False, site_id=site)}
for person, n in ((first, 1), (second, 2)):
    sid = str(uuid.uuid4())
    for e in o.values():
        ok(call(person.post, f"{API}/checking/opening_balances/{e['id']}/open", json={"page_session_id": sid}))
    time.sleep(31)
    for k, e in o.items():
        r = verify(person, "opening_balances", e["id"], "rejected", f"TEST {TAG} UI reject {n}")
        print(n, k, r.status_code, r.text[:150])
for k, e in o.items():
    print("ID", k, e["id"], one("opening_balances", e["id"])["checked_status"], "item", item["id"])
