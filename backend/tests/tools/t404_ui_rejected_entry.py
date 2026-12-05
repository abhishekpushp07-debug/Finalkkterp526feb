"""Iter 404 UI helper: one TEST final Rejected labour register entry in ST7301 (S1 Site) for the UI check; prints its id."""
import sys
import uuid
from datetime import date

sys.path[:0] = ["/app/backend", "/app/backend/tests"]
from test_rejected_labour_register_t2t_iter404 import API, LR, call, login_session, ok, round_of  # noqa: E402

TAG = f"T404UI{uuid.uuid4().hex[:4].upper()}"
s = login_session("ST7301", "9111107301")
first, second = login_session("ST7301", "9111107303"), login_session("ST7301", "9111107304")
unit = next(u for u in ok(call(s.get, f"{API}/masters/units"))["units"] if u.get("status", "active") == "active")
cat = ok(call(s.post, f"{API}/masters/item-categories", json={"name": f"Kaam {TAG}", "kind": "service", "unit_ids": [unit["id"]]}))["category"]
item = ok(call(s.post, f"{API}/items", json={"name": f"Beldar {TAG}", "category_id": cat["id"]}))["item"]
party = ok(call(s.post, f"{API}/parties", json={"name": f"TEST Thekedar {TAG}", "party_type": "labour_contractor", "item_category_ids": [cat["id"]],
                                             "opening_balance": 0, "opening_balance_type": "cr"}))["party"]
site = next(x for x in ok(call(s.get, f"{API}/sites"))["sites"] if x["name"] == "S1 Site")
e = ok(call(s.post, f"{LR}/entries", json={"entry_date": date.today().isoformat(), "site_id": site["id"], "party_id": party["id"], "charge_on": "attendance",
                                          "remarks": f"TEST {TAG}", "attendance": [{"item_id": item["id"], "day_type": "full", "count": 2, "rate": 650}]}))["entry"]
print("r1", round_of(first, {e["id"]: "rejected"})[e["id"]].json().get("checked_status"))
print("r2", round_of(second, {e["id"]: "rejected"})[e["id"]].json().get("checked_status"))
print("ENTRY", e["id"], e["entry_no"], "PARTY", party["id"], party["name"])
