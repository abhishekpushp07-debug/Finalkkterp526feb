"""One real Daily Kharch from the app door in WA2606 (test company): saved once, the same key again = the same entry, Unchecked, history 'App se'."""
import json
import sys
import uuid

import probe

db = probe.db
cid = db.companies.find_one({"code": "WA2606"})["id"]
SITE = "776830be-c00a-43b3-818a-ddc1ecca3746"
cats = probe.get("WA2606", "/api/owner-app/v1/create/daily-kharch/options/categories").json()["options"]
wallets = probe.get("WA2606", "/api/owner-app/v1/create/daily-kharch/options/wallets").json()["options"]
values = {"wallet_id": wallets[0]["id"], "paid_to": "TEST v4 app save", "site_id": SITE, "kharch_category_id": cats[0]["id"], "amount": 3, "remarks": "TEST pipeline v4 save"}
key = "t" + uuid.uuid4().hex
before = db.expenses.count_documents({"company_id": cid})
no_key = probe.post("WA2606", "/api/owner-app/v1/create/daily-kharch", {"values": values})
print("no key:", no_key.status_code, no_key.json().get("detail"))
one = probe.post("WA2606", "/api/owner-app/v1/create/daily-kharch", {"values": values}, key=key).json()
two = probe.post("WA2606", "/api/owner-app/v1/create/daily-kharch", {"values": values}, key=key).json()
other = probe.post("WA2606", "/api/owner-app/v1/create/daily-kharch", {"values": {**values, "amount": 4}}, key=key).json()
after = db.expenses.count_documents({"company_id": cid})
print("one", json.dumps(one)[:400]); print("two", json.dumps(two)[:300]); print("changed values, same key", json.dumps(other)[:300])
e = db.expenses.find_one({"company_id": cid, "id": one["entry"]["id"]}, {"_id": 0, "checked_status": 1, "expense_no": 1, "amount": 1})
hist = list(db.audit_logs.find({"company_id": cid, "record_id": one["entry"]["id"], "audit_version": 2}, {"_id": 0, "via": 1, "action": 1, "user_name": 1}))
print("entry", e, "history", hist)
ok = after == before + 1 and one["entry"]["id"] == two["entry"]["id"] and not other["ok"] and e["checked_status"] == "unchecked" and any(h.get("via") == "app" for h in hist)
print("PASS" if ok else "FAIL", before, after)
sys.exit(0 if ok else 1)
