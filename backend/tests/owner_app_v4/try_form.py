"""Try one Create form through the door: python3 try_form.py WA2606 payment '{"...": ...}' [save].
Jaanch must leave every count unchanged; save must add exactly one entry."""
import json
import sys
import uuid

import probe

db = probe.db
COLLECTIONS = ["expenses", "payments", "challans", "bills", "govt_receipts", "p2_deals", "p2_receipts", "audit_logs", "roznamcha_entries",
               "business_commands", "number_series", "documents", "stock_transactions", "inventory_stock"]


def counts(cid):
    return {c: db[c].count_documents({"company_id": cid}) for c in COLLECTIONS}


def run(code, key, values, save=False, raw=False):
    cid = db.companies.find_one({"code": code})["id"]
    before = counts(cid)
    path = f"/api/owner-app/v1/create/{key}" + ("" if save else "/jaanch" + ("?raw=1" if raw else ""))
    r = probe.post(code, path, {"values": values}, key=("t" + uuid.uuid4().hex) if save else None)
    after = counts(cid)
    delta = {c: after[c] - before[c] for c in COLLECTIONS if after[c] != before[c]}
    return r.status_code, r.json(), delta


if __name__ == "__main__":
    status, out, delta = run(sys.argv[1], sys.argv[2], json.loads(sys.argv[3]), len(sys.argv) > 4 and sys.argv[4] == "save",
                             len(sys.argv) > 4 and sys.argv[4] == "raw")
    out.pop("pipeline", None)
    out.pop("guide_version", None)
    print(status, json.dumps(out, default=str)[:3000])
    print("changed:", delta)
