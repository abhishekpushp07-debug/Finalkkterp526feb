"""iter353 UI helper: make (or cancel) TEST entries on the Foundation theka. Usage: python ui_entries_iter353.py make|cancel"""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
import requests
from test_subcontract_s4_iter352 import BASE_URL, LR, SC, SW  # noqa

IDS = "/tmp/i353_ui_ids.json"
r = requests.post(f"{BASE_URL}/api/auth/login", json={"company_code": "ST7301", "phone": "9111107301", "pin": "4643"}, timeout=60)
s = requests.Session(); s.headers["Authorization"] = f"Bearer {r.json()['token']}"
if sys.argv[1] == "cancel":
    for eid in json.load(open(IDS)):
        print(eid, s.post(f"{LR}/entries/{eid}/cancel", json={"reason": "TEST iter353 UI cleanup"}, timeout=60).status_code)
    sys.exit()
site = next(x for x in s.get(f"{SW}/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
party = next(c for c in s.get(f"{LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
m, p = party["services"][0], party["services"][1]
t = next(t for t in s.get(f"{SC}/site/{site['id']}", timeout=60).json()["thekas"] if t["work_name"] == "TEST WP 7F2B Foundation")
ids = []
for day, att, work in (("2026-12-01", [{"item_id": p["item_id"], "day_type": "full", "count": 2, "rate": 0}, {"item_id": p["item_id"], "day_type": "half", "count": 1, "rate": 0},
                                       {"item_id": p["item_id"], "day_type": "overtime", "count": 1, "rate": 0}],
                        [{"item_id": m["item_id"], "unit": "bag", "quantity": 30, "rate": 0}, {"item_id": p["item_id"], "unit": "bag", "quantity": 4, "rate": 0}]),
                       ("2026-12-02", [], [{"item_id": m["item_id"], "unit": "bag", "quantity": 10, "rate": 0}])):
    r = s.post(f"{LR}/entries", json={"entry_date": day, "site_id": site["id"], "party_id": party["id"], "work_id": t["work_id"], "remarks": "TEST iter353 UI",
                                      "attendance": att, "work": work}, timeout=60)
    print(r.status_code, r.json().get("entry", {}).get("warnings"), r.json().get("entry", {}).get("entry_number"))
    ids.append(r.json()["entry"]["id"])
json.dump(ids, open(IDS, "w"))
print("theka", t["id"], "mistri", m["item_id"], "plaster", p["item_id"], "site", site["id"], "party", party["id"], "ids", ids)
