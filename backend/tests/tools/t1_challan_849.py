# T1 iter343: create TEST challan with rate 8.49 x3 and 8.5 x2 in ST7301 for display-bug check
import json, urllib.request, datetime, sys
API = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL")][0]
TOK = open("/tmp/tok_t1").read().strip()


def call(m, p, b=None):
    r = urllib.request.Request(API + p, method=m, data=json.dumps(b).encode() if b is not None else None,
                               headers={"Authorization": f"Bearer {TOK}", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0 t1"})
    try:
        with urllib.request.urlopen(r) as x:
            return x.status, json.loads(x.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


TODAY = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
SITE = "19d839b6-160b-4059-a39b-fbf5d0488528"
units = call("GET", "/api/masters/units")[1]["units"]
unit = next(u for u in units if u["symbol"] == "bag")
items = call("GET", "/api/items?search=TEST%20P10%20Cement&limit=20")[1]
items = items if isinstance(items, list) else items.get("items") or items.get("data")
item = next(i for i in items if i["name"] == "TEST P10 Cement")
ps = call("GET", "/api/parties?search=TEST%20P10%20TDS%20Supplier&limit=10")[1]
ps = ps if isinstance(ps, list) else ps.get("parties") or ps.get("data")
party = next(p for p in ps if p["name"] == "TEST P10 TDS Supplier")
body = {"challan_date": TODAY, "site_id": SITE, "party_id": party["id"], "party_type": "supplier", "company_challan_no": "TEST-T1-849",
        "vehicle_no": "UP32 T1 849", "remarks": "TEST T1 rate 8.49 display", "grand_total": 42.47,
        "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": unit["symbol"], "quantity": 3, "rate": 8.49, "amount": 25.47},
                       {"item_id": item["id"], "item_name": item["name"], "unit": unit["symbol"], "quantity": 2, "rate": 8.5, "amount": 17.0}]}
s, r = call("POST", "/api/challans", body)
print(s, json.dumps(r)[:600])
if s == 200:
    c = r["challan"]
    print("ID", c["id"], c["challan_no"], c["grand_total"], [(l["rate"], l["amount"]) for l in c["line_items"]])
