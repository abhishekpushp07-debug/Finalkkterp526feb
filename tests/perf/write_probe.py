"""Write-path probe in an isolated fictional company (PERF PROBE, preview only): DB ops per save + latency old vs new.

Creates its own company/site/party/bank once (idempotent by name), then per run posts one bill and one payment
through each target (8001 profiler count, 8921 old tree, 8922 new tree via the Mongo latency proxy).
"""
import sys
import time
import uuid

import requests
from pymongo import MongoClient

env = dict(l.split("=", 1) for l in open('/app/backend/.env').read().split() if "=" in l)
mdb = MongoClient(env["MONGO_URL"].strip('"'))[env["DB_NAME"].strip('"')]
LOCAL = "http://127.0.0.1:8001"
CODE, PHONE = "PE9301", "9093010001"


def login(base=LOCAL):
    r = requests.post(f"{base}/api/auth/login", json={"company_code": CODE, "phone": PHONE}, timeout=30)
    if r.status_code != 200:
        s = requests.post(f"{base}/api/auth/signup/company", json={"company_name": "PErf Probe Fictional", "phone": PHONE,
                                                                   "owner_name": "Perf Probe Owner", "owner_digits_4": "9301"}, timeout=30)
        assert s.status_code == 200, s.text
        r = requests.post(f"{base}/api/auth/login", json={"company_code": CODE, "phone": PHONE}, timeout=30)
    return {"Authorization": "Bearer " + r.json()["token"]}


def ensure(h):
    requests.get(f"{LOCAL}/api/party-types", headers=h, timeout=30)
    sites = requests.get(f"{LOCAL}/api/sites", headers=h, timeout=30).json()["sites"]
    project_id = sites[0]["project_id"]
    site = next((x for x in sites if x["name"] == "Perf Site"), None) or requests.post(
        f"{LOCAL}/api/sites", headers=h, json={"name": "Perf Site", "code": "PERF1", "address": "fictional", "project_id": project_id}, timeout=30).json()
    site_id = site.get("id") or site.get("site", {}).get("id")
    parties = requests.get(f"{LOCAL}/api/parties", headers=h, params={"search": "Perf Supplier", "limit": 50}, timeout=30).json()["data"]
    party = next((x for x in parties if x["name"] == "Perf Supplier"), None)
    if not party:
        party = requests.post(f"{LOCAL}/api/parties", headers=h, json={"party_type": "supplier", "name": "Perf Supplier", "code": "PERFSUP",
                                                                        "assigned_site_id": site_id, "opening_balance": 0, "opening_balance_type": "cr"}, timeout=30).json()["party"]
    types = requests.get(f"{LOCAL}/api/bill-types", headers=h, timeout=30).json()["bill_types"]
    bt = next(t["code"] for t in types if t.get("is_active") and t.get("party_type_code") == "supplier")
    return site_id, party["id"], bt


def post(base, h, path, body):
    hh = {**h, "Idempotency-Key": str(uuid.uuid4())}
    t0 = time.perf_counter()
    r = requests.post(f"{base}{path}", headers=hh, json=body, timeout=120)
    return r.status_code, round((time.perf_counter() - t0) * 1000), r.text[:160]


def bodies(site_id, pid, bt):
    bill = {"bill_date": "2026-11-10", "bill_type": bt, "party_id": pid, "party_type": "supplier", "site_id": site_id,
            "line_items": [{"item_name": "Perf service", "track_inventory": False, "quantity": 1, "rate": 10, "amount": 10, "total_amount": 10}],
            "subtotal": 10, "grand_total": 10, "remarks": "perf probe"}
    pay = {"payment_date": "2026-11-10", "payment_type": "supplier", "party_id": pid, "party_type": "supplier", "site_id": site_id,
           "is_cash": True, "amount": 5, "reference_no": "perf", "remarks": "perf probe"}
    return bill, pay


if __name__ == "__main__":
    h = login()
    site_id, pid, bt = ensure(h)
    bill, pay = bodies(site_id, pid, bt)
    for path, body in (("/api/bills", bill), ("/api/payments", pay)):
        mdb.command("profile", 0); mdb.system.profile.drop(); mdb.command("profile", 2)
        code, ms, txt = post(LOCAL, h, path, body)
        mdb.command("profile", 0)
        ops = list(mdb.system.profile.find({"ns": {"$not": {"$regex": r"\.system\."}}}, {"op": 1, "ns": 1}))
        by = {}
        for o in ops:
            k = f"{o['op']}:{o['ns'].split('.', 1)[1]}"
            by[k] = by.get(k, 0) + 1
        print(path, code, ms, "ms", "ops", len(ops), sorted(by.items(), key=lambda x: -x[1])[:14], txt if code != 200 else "")
    for port in [int(p) for p in sys.argv[1:]]:
        hp = login(f"http://127.0.0.1:{port}")
        for path, body in (("/api/bills", bill), ("/api/payments", pay)):
            print(port, path, post(f"http://127.0.0.1:{port}", hp, path, body)[:2])
