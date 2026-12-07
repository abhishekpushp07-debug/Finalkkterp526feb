"""Kharcha Pocket 2 Pehle / Baad probe (read-only): per supplier, ledger baaki today vs + un-billed challan (challan minus the part its
bills replaced, the same split the kharcha rule uses). Run: cd /app/backend && python3 tests/tools/lean/pocket2_unbilled_challan_check.py"""
import asyncio
import os
import sys
from collections import defaultdict

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402

COMPANY, PHONE = "ST7301", "9111107301"


async def unbilled_of(cid):
    from kharcha_live import supplier_events
    events = await supplier_events(cid, {}, {})
    left = defaultdict(float)
    for e in events:
        if e["source_type"] == "challan" or e["amount"] < 0:      # challan amount, minus the part a bill replaced
            left[e["party_id"]] += e["amount"]
    return {k: round(v, 2) for k, v in left.items() if round(v, 2)}


def main():
    s = login_session(COMPANY, PHONE)
    book = s.get(f"{BASE_URL}/api/dues-advance-book", params={"party_types": "supplier"}, timeout=120).json()
    from pymongo import MongoClient
    env = dict(line.strip().split("=", 1) for line in open("/app/backend/.env") if "=" in line and not line.startswith("#"))
    cid = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')].companies.find_one({"code": COMPANY}, {"id": 1})["id"]
    left = asyncio.run(unbilled_of(cid))
    rows = [p for t in book["types"] for p in t["parties"]]
    before_dues = sum(p["baaki"] for p in rows if p["status"] == "DUES")
    before_adv = sum(p["baaki"] for p in rows if p["status"] == "ADVANCE")
    after_dues = after_adv = 0.0
    changed = []
    for p in rows:
        bal = p["balance"] - left.get(p["id"], 0)           # balance: minus = DUES
        after_dues += -bal if bal < 0 else 0
        after_adv += bal if bal > 0 else 0
        if left.get(p["id"]):
            changed.append((p["name"], p["balance"], round(bal, 2), left[p["id"]]))
    print(f"suppliers {len(rows)} · with un-billed challan {len(changed)} · un-billed total {round(sum(left.values()), 2)}")
    print(f"Supplier DUES  pehle {round(before_dues, 2)}  baad {round(after_dues, 2)}")
    print(f"Supplier ADVANCE pehle {round(before_adv, 2)}  baad {round(after_adv, 2)}")
    for name, b, a, c in sorted(changed, key=lambda r: -r[3])[:8]:
        print(f"  {name}: balance {b} -> {a} (challan baaki {c})")
    missing = set(left) - {p["id"] for p in rows}
    print("suppliers with challan but not in book:", len(missing))


if __name__ == "__main__":
    main()
