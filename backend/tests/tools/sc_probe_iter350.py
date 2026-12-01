"""Probe ST7301 data for S2/S3 testing (read only)."""
import json
import os
import requests

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/")


def login(phone):
    r = requests.post(f"{BASE}/api/auth/login", json={"company_code": "ST7301", "phone": phone, "pin": "4643"}, timeout=60)
    print(phone, r.status_code, r.text[:150] if r.status_code != 200 else "")
    s = requests.Session()
    if r.status_code == 200:
        s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


o = login("9111107301")
sites = o.get(f"{BASE}/api/masters/site-works/sites", timeout=60).json()["sites"]
print([(s["name"], s["id"], s["works"]) for s in sites])
cons = o.get(f"{BASE}/api/labour-register/contractors", timeout=60).json()["contractors"]
for c in cons:
    print(c["id"], c["name"], [(x["name"], x["item_id"], x.get("units"), x.get("rate_unit")) for x in c["services"]])
units = o.get(f"{BASE}/api/masters/units", timeout=60)
print("units", units.status_code, json.dumps(units.json())[:600])
