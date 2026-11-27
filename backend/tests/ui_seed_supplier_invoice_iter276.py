"""Iter276 UI data: a new ST7301 supplier with 3 approved challans (2 on S1 Site, 1 on S1 Site 230741), billed later via UI."""
import json
import sys
import time
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402

TAG = f"ui{int(time.time()) % 100000}"
TODAY = (datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)).date().isoformat()
SITE_A, SITE_B = "19d839b6-160b-4059-a39b-fbf5d0488528", "4784f552-7518-428b-9b16-f7ef423f3cf7"
s = login_session("ST7301", "9111107301")
unit = next(u for u in s.get(f"{BASE_URL}/api/masters/units").json()["units"] if u.get("status", "active") == "active")
cat = s.post(f"{BASE_URL}/api/masters/item-categories", json={"name": f"Bricks {TAG}", "unit_ids": [unit["id"]]}).json()["category"]
item = s.post(f"{BASE_URL}/api/items", json={"name": f"Red brick {TAG}", "category_id": cat["id"]}).json()
item = item.get("item", item)
party = s.post(f"{BASE_URL}/api/parties", json={"name": f"TEST_UI Supplier {TAG}", "party_type": "supplier", "item_category_ids": [cat["id"]],
                                                "opening_balance": 0, "opening_balance_type": "cr"}).json()["party"]
out = {"party_id": party["id"], "party_name": party["name"], "token": s.headers.get("Authorization", "")[7:], "challans": []}
for site, no, qty, rate in ((SITE_A, "U1", 100, 8), (SITE_A, "U2", 50, 9), (SITE_B, "U3", 20, 10)):
    body = {"challan_date": TODAY, "site_id": site, "party_id": party["id"], "party_type": "supplier", "company_challan_no": f"{no}-{TAG}",
            "vehicle_no": "GJ01 AB 1234", "line_items": [{"item_id": item["id"], "item_name": item["name"], "unit": unit["symbol"],
                                                          "quantity": qty, "rate": rate, "amount": qty * rate}], "grand_total": qty * rate}
    c = s.post(f"{BASE_URL}/api/challans", json=body).json()["challan"]
    assert s.post(f"{BASE_URL}/api/challans/{c['id']}/approve").status_code == 200
    out["challans"].append({"id": c["id"], "site_id": site, "amount": qty * rate})
print(json.dumps(out))
