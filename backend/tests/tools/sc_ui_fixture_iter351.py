"""iter351 UI fixtures (WpSyncDialog ticks, Theke ki kimat strip, Aaj ka rate chip). Usage: python sc_ui_fixture_iter351.py setup|cleanup"""
import json
import sys
from datetime import date, timedelta

import requests

BASE = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/")
OUT = "/tmp/sc_ui_iter351.json"
SC = f"{BASE}/api/labour-register/subcontracts"
SW = f"{BASE}/api/masters/site-works"
r = requests.post(f"{BASE}/api/auth/login", json={"company_code": "ST7301", "phone": "9111107301", "pin": "4643"}, timeout=60)
o = requests.Session()
o.headers["Authorization"] = f"Bearer {r.json()['token']}"
site = next(s for s in o.get(f"{SW}/sites", timeout=60).json()["sites"] if s["name"] == "TEST P13 Photo Site")


def work(name, **extra):
    res = o.post(SW, json={"site_id": site["id"], "name": name, **extra}, timeout=60)
    assert res.status_code == 200, res.text
    return res.json()["work"]["id"]


def theka(work_id, party, **extra):
    res = o.post(SC, json={"site_id": site["id"], "work_id": work_id, "party_id": party, **extra}, timeout=60)
    assert res.status_code == 200, res.text
    return res.json()["theka"]


if sys.argv[1] == "setup":
    unit = next(u for u in o.get(f"{BASE}/api/masters/units", timeout=60).json()["units"] if u["symbol"] == "bag")
    c = next(c for c in o.get(f"{BASE}/api/labour-register/contractors", timeout=60).json()["contractors"] if len(c["services"]) >= 2)
    svc = c["services"][0]["item_id"]
    d = {"site_id": site["id"], "party_id": c["id"], "party_name": c["name"]}
    d["w_plan"] = work("TEST i351 UI Plan", planned_qty=100, unit_id=unit["id"])
    d["w_noplan"] = work("TEST i351 UI NoPlan")
    d["w_rateonly"] = work("TEST i351 UI RateOnly", planned_qty=10, unit_id=unit["id"])
    d["w_out1"] = work("TEST i351 UI Out1")
    d["w_out2"] = work("TEST i351 UI Out2")
    line = [{"kind": "work", "item_id": svc, "unit": "bag", "rate": 18.5}]
    t1 = theka(d["w_plan"], c["id"], fixed={"amount": 100000, "milestones": [{"name": "Khudai", "percent": 20}]}, lines=line)
    future = (date.today() + timedelta(days=30)).isoformat()
    o.put(f"{SC}/{t1['id']}/lines/{t1['lines'][0]['id']}", json={"action": "rate", "rate": 21, "from_date": future, "reason": "TEST future"}, timeout=60)
    d["t_plan"], d["t_plan_line"] = t1["id"], t1["lines"][0]["id"]
    d["t_noplan"] = theka(d["w_noplan"], c["id"], fixed={"amount": 5000}, lines=line)["id"]
    d["t_rateonly"] = theka(d["w_rateonly"], c["id"], lines=[{"kind": "work", "item_id": svc, "unit": "bag", "rate": 20}])["id"]
    for k in ("a", "b"):
        st = o.post(f"{BASE}/api/work-programme/stages", params={"site_id": site["id"]}, json={"stage_name": "TEST i351 UI Dup"}, timeout=60).json()["stage"]
        d[f"stage_{k}"] = st["id"]
    json.dump(d, open(OUT, "w"))
    print(open(OUT).read())
else:
    d = json.load(open(OUT))
    for t in o.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"]:
        if t["work_name"].startswith("TEST i351"):
            print("del theka", o.post(f"{SC}/{t['id']}/delete", json={"reason": "TEST i351 cleanup"}, timeout=60).status_code)
    for w in o.get(SW, params={"site_id": site["id"]}, timeout=60).json()["works"]:
        if w["name"].startswith("TEST i351"):
            print("del work", w["name"], o.delete(f"{SW}/{w['id']}", timeout=60).status_code)
    st = o.get(f"{BASE}/api/work-programme/sites/{site['id']}/stages", timeout=60).json()
    for s in (st if isinstance(st, list) else st.get("stages", [])):
        if s["stage_name"].startswith("TEST i351"):
            print("del stage", s["stage_name"], o.delete(f"{BASE}/api/work-programme/stages/{s['id']}", timeout=60).status_code)
