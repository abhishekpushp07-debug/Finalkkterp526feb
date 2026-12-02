import json
import sys
sys.path.insert(0, "/app/backend/tests")
from test_subcontract_s4_iter352 import BASE_URL, SW, SC, LR  # noqa
import requests

r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ST7301", "phone": "9111107301", "pin": "4643"}, timeout=60)
s = requests.Session(); s.headers["Authorization"] = f"Bearer {r.json()['token']}"
site = next(x for x in s.get(f"{SW}/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
print(json.dumps(party["services"], indent=1))
for t in s.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"]:
    print(t["id"], t["work_name"], t["status"], t["party_name"], json.dumps(t["progress"]),
          [(l["kind"], l["item_name"], l["unit"], l["status"], [(v["rate"], v["from_date"]) for v in l["versions"]]) for l in t["lines"]])
p = s.get(f"{SC}", params={"party_id": party["id"]}, timeout=60)
print("party view", p.status_code, len(p.json()["thekas"]), all("progress" in t for t in p.json()["thekas"]))
