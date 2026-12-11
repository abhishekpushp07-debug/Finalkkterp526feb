"""Jaanch leaves nothing behind: counts and the wallet / number series before and after one dry run (WA2606, read + undone save only)."""
import json
import sys

import probe

db = probe.db
c = db.companies.find_one({"code": "WA2606"})
cid = c["id"]
SITE = "776830be-c00a-43b3-818a-ddc1ecca3746"


def snapshot():
    return {"expenses": db.expenses.count_documents({"company_id": cid}), "audit": db.audit_logs.count_documents({"company_id": cid}),
            "series": [(s.get("series_type"), s.get("current") or s.get("value") or s.get("last_number") or s.get("seq")) for s in db.number_series.find({"company_id": cid}, {"_id": 0})],
            "wallets": [(w.get("name"), w.get("balance")) for w in db.cash_wallets.find({"company_id": cid}, {"_id": 0})],
            "roz": db.roznamcha_entries.count_documents({"company_id": cid}) if "roznamcha_entries" in db.list_collection_names() else None,
            "locks": db.business_locks.count_documents({"_id": cid})}


cats = probe.get("WA2606", "/api/owner-app/v1/create/daily-kharch/options/categories").json()["options"]
wallets = probe.get("WA2606", "/api/owner-app/v1/create/daily-kharch/options/wallets").json()["options"]
values = {"wallet_id": wallets[0]["id"], "paid_to": "TEST v4 Jaanch", "site_id": SITE, "kharch_category_id": cats[0]["id"], "amount": 12.5, "remarks": "TEST pipeline v4 jaanch"}
before = snapshot()
r = probe.post("WA2606", "/api/owner-app/v1/create/daily-kharch/jaanch", {"values": values})
after = snapshot()
print(r.status_code, json.dumps(r.json(), default=str)[:1500])
print("SAME" if before == after else "CHANGED", json.dumps(before, default=str)[:600])
if before != after:
    print("AFTER", json.dumps(after, default=str)[:600])
    sys.exit(1)
bad = probe.post("WA2606", "/api/owner-app/v1/create/daily-kharch/jaanch", {"values": {**values, "amount": 99999999}})
print("too much:", bad.status_code, json.dumps(bad.json(), default=str)[:400])
empty = probe.post("WA2606", "/api/owner-app/v1/create/daily-kharch/jaanch", {"values": {"site_id": SITE}})
print("empty:", empty.status_code, json.dumps(empty.json(), default=str)[:400])
