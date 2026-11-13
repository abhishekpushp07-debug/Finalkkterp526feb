# GET-only probe: V48 Transaction Summary API with party_id (iteration 198)
import os, requests, json
BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
s = requests.Session()
r = s.post(f"{BASE}/api/auth/login", json={"company_code": "FU1750", "phone": "9017532522"})
print("login", r.status_code)
tok = r.json().get("token") or r.json().get("access_token")
s.headers["Authorization"] = f"Bearer {tok}"
p = s.get(f"{BASE}/api/masters/smart/parties", params={"search": "B1TradeUi", "limit": 50}).json()
items = p if isinstance(p, list) else (p.get("parties") or p.get("items") or p.get("data") or [])
p2 = s.get(f"{BASE}/api/masters/smart/parties", params={"search": "Full175 Supplier"}).json()
items += p2 if isinstance(p2, list) else (p2.get("parties") or p2.get("items") or p2.get("data") or [])
for it in items:
    print(it.get("id"), it.get("name") or it.get("label"))
for it in items:
    name = it.get("name") or it.get("label") or ""
    if name in ("B1TradeUi labour_contractor", "Full175 Supplier"):
        r = s.get(f"{BASE}/api/reports/parties/transaction-summary", params={"party_id": it["id"], "from_date": "2026-04-01", "to_date": "2026-11-13"})
        print(name, r.status_code, json.dumps(r.json().get("sections", r.json()), default=str)[:900])
r = s.get(f"{BASE}/api/reports/parties/transaction-summary", params={"period": "fy"})
print("no party", r.status_code, r.text[:300])
