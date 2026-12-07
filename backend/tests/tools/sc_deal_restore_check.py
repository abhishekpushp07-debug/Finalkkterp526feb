# Read-only check of the sc_deals restart repair (2026-12-07): no entry/bill on a deleted deal, no auto deal wrongly deleted,
# unique live_key, and two more migrate() runs change nothing.
import os, sys, subprocess, hashlib, json
from collections import Counter
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv("/app/backend/.env")
DB = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]


def snap():
    out = {}
    for c, q in (("sc_deals", {}), ("labour_register", {}), ("bills", {}), ("subcontracts", {})):
        h = hashlib.sha1()
        n = 0
        for d in DB[c].find(q, {"_id": 0, "id": 1, "status": 1, "sc_deal_id": 1, "deal_id": 1, "name": 1, "live_key": 1, "delete_reason": 1, "updated_at": 1}).sort("id", 1):
            h.update(json.dumps(d, sort_keys=True, default=str).encode()); n += 1
        out[c] = (n, h.hexdigest())
    return out


def checks():
    dead = DB.sc_deals.distinct("id", {"status": "deleted"})
    lr = DB.labour_register.count_documents({"sc_deal_id": {"$in": dead}})
    bl = DB.bills.count_documents({"sc_deal_id": {"$in": dead}})
    auto_wrong = DB.sc_deals.count_documents({"kind": "auto", "status": "deleted", "delete_reason": "Sirf delete hue stage the"})
    keys = Counter(d["company_id"] + "|" + d["live_key"] for d in DB.sc_deals.find({"live_key": {"$exists": True}}, {"company_id": 1, "live_key": 1}))
    dup = [k for k, v in keys.items() if v > 1]
    restored = list(DB.sc_deals.find({"history.action": "Deal wapas chalu (galti se hat gaya tha)"}, {"_id": 0, "id": 1, "kind": 1, "status": 1, "name": 1, "live_key": 1, "delete_reason": 1}))
    rest_bad = [r for r in restored if r["status"] != "active" or "live_key" not in r or "delete_reason" in r]
    wrong_left = list(DB.sc_deals.find({"status": "deleted", "delete_reason": "Sirf delete hue stage the"}, {"_id": 0, "id": 1, "kind": 1, "company_id": 1}))
    wrong_in_use = [w for w in wrong_left if DB.labour_register.find_one({"company_id": w["company_id"], "sc_deal_id": w["id"]})
                    or DB.bills.find_one({"company_id": w["company_id"], "sc_deal_id": w["id"]})
                    or DB.payments.find_one({"company_id": w["company_id"], "sc_deal_id": w["id"]})
                    or DB.subcontracts.find_one({"company_id": w["company_id"], "deal_id": w["id"], "status": {"$ne": "deleted"}})]
    # restored with numbered name
    numbered = [r["name"] for r in restored if r["name"][-2:] in {f" {i}" for i in range(2, 40)}]
    res = dict(entries_on_deleted=lr, bills_on_deleted=bl, auto_wrongly_deleted=auto_wrong, dup_live_keys=len(dup),
               restored=len(restored), restored_bad=len(rest_bad), restored_numbered=numbered[:10],
               wrong_reason_left=len(wrong_left), wrong_left_still_in_use=len(wrong_in_use),
               active_auto=DB.sc_deals.count_documents({"kind": "auto", "status": "active"}))
    return res


if __name__ == "__main__":
    print("BEFORE", checks())
    s0 = snap()
    for i in range(2):
        r = subprocess.run([sys.executable, "-c", "import asyncio; from sc_deals import migrate; asyncio.run(migrate())"], cwd="/app/backend", capture_output=True, text=True, timeout=240)
        print("migrate", i + 1, "rc", r.returncode, r.stderr[-400:])
        s = snap()
        print("  changed:", {k: (s0[k], s[k]) for k in s if s[k] != s0[k]})
        s0 = s
    print("AFTER", checks())
