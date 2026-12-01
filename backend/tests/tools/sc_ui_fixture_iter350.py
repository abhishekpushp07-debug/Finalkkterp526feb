"""iter350 UI fixtures: setup / cleanup. Usage: python sc_ui_fixture_iter350.py setup|cleanup"""
import json
import sys
import requests

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/")
OUT = "/tmp/sc_ui_iter350.json"
r = requests.post(f"{BASE}/api/auth/login", json={"company_code": "ST7301", "phone": "9111107301", "pin": "4643"}, timeout=60)
o = requests.Session()
o.headers["Authorization"] = f"Bearer {r.json()['token']}"
site = next(s for s in o.get(f"{BASE}/api/masters/site-works/sites", timeout=60).json()["sites"] if s["name"] == "TEST P13 Photo Site")

if sys.argv[1] == "setup":
    unit = next(u for u in o.get(f"{BASE}/api/masters/units", timeout=60).json()["units"] if u["symbol"] == "bag")
    w = o.post(f"{BASE}/api/masters/site-works", json={"site_id": site["id"], "name": "TEST i350 UI Work", "planned_qty": 100, "unit_id": unit["id"]}, timeout=60).json()["work"]
    st = o.post(f"{BASE}/api/work-programme/stages", params={"site_id": site["id"]}, json={"stage_name": "TEST i350 UI Stage"}, timeout=60).json()["stage"]
    json.dump({"site_id": site["id"], "work_id": w["id"], "stage_id": st["id"]}, open(OUT, "w"))
    print(open(OUT).read())
else:
    d = json.load(open(OUT))
    for t in o.get(f"{BASE}/api/labour-register/subcontracts/site/{site['id']}", timeout=60).json()["thekas"]:
        if t["work_name"].startswith("TEST i350"):
            print("del theka", o.post(f"{BASE}/api/labour-register/subcontracts/{t['id']}/delete", json={"reason": "TEST i350 cleanup"}, timeout=60).status_code)
    works = o.get(f"{BASE}/api/masters/site-works", params={"site_id": site["id"]}, timeout=60).json()["works"]
    for w in works:
        if w["name"].startswith("TEST i350"):
            print("del work", w["name"], o.delete(f"{BASE}/api/masters/site-works/{w['id']}", timeout=60).status_code)
    st = o.get(f"{BASE}/api/work-programme/sites/{site['id']}/stages", timeout=60).json()
    for s in (st if isinstance(st, list) else st.get("stages", [])):
        if s["stage_name"].startswith("TEST i350"):
            print("del stage", s["stage_name"], o.delete(f"{BASE}/api/work-programme/stages/{s['id']}", timeout=60).status_code)
