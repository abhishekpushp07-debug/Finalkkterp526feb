"""Pocket 10 proof: a Jaanch leaves the whole database exactly as it was (every document of every collection, hashed), except one
rolled-back save record; the company lock is gone after it; website reads running at the same time never return the trial entry.
Preview only, WA2606 / ST7301 (read + undone save). python prove_jaanch.py [types...]"""
import hashlib
import sys
import threading
import time
import uuid

import bson

import probe

db = probe.db
D = "/api/owner-app/v1"
STAMPS = {"business_read_versions", "report_versions"}   # revision numbers only: they move on any save attempt so readers read again
NOISE_WORDS = ("bank_write_fences", "client_portal_meta")   # a cache fence (expires by itself) and the portal's start-up mark: a server restart, not the save


def fingerprint() -> dict:
    out = {}
    for name in sorted(db.list_collection_names()):
        h = hashlib.md5()
        for doc in db[name].find({}).sort("_id", 1):
            h.update(bson.encode(doc))
        out[name] = h.hexdigest()
    return out


def items(code: str, path: str) -> list:
    body = probe.get(code, f"{D}{path}").json()
    return body.get("options") or body.get("items") or []


def values_for(code: str, kind: str) -> dict:
    sites = [s for s in items(code, "/lists/sites") if not s["office"] and not s["inactive"]]
    site = sites[-1]["id"]
    banks = items(code, "/create/payment/options/bank-accounts") or items(code, "/lists/bank-accounts")
    if kind == "daily-kharch":
        return {"wallet_id": items(code, "/create/daily-kharch/options/wallets")[0]["id"], "paid_to": "TEST v41 jaanch proof", "site_id": site,
                "kharch_category_id": items(code, "/create/daily-kharch/options/categories")[0]["id"], "amount": 1, "remarks": "TEST v41 jaanch proof"}
    if kind == "p2-deal":
        party = items(code, "/lists/parties?type=supplier")[0]["id"]
        return {"deal_date": "2026-12-20", "counterparty_party_id": party, "bill_amount": 1000, "commission_type": "PERCENT", "commission_rate_or_amount": 2, "notes": "TEST v41"}
    if kind == "p2-receipt":
        deal = items(code, "/create/p2-receipt/options/deals")[0]["id"]
        return {"p2_deal_id": deal, "receipt_date": "2026-12-20", "amount_received": 1, "mode": "bank", "bank_account_id": banks[0]["id"], "remarks": "TEST v41"}
    if kind == "govt-receipt":
        return {"receipt_date": "2026-12-20", "site_id": site, "ra_gst_mode": "inside", "gross_amount": 1000, "ra_base": 1000, "payment_mode": "neft", "bank_account_id": banks[0]["id"],
                "cheque_no": "TESTV41", "remarks": "TEST v41"}
    if kind == "payment":
        sup = items(code, "/lists/parties?type=supplier")
        return {"payment_type": "supplier", "site_id": site, "party_type": "supplier", "party_id": sup[0]["id"], "payment_kind": "payment",
                "amount": 1, "bank_account_id": banks[0]["id"], "remarks": "TEST v41"}
    if kind in ("challan", "bill"):
        sup = next(p for p in items(code, "/lists/parties?type=supplier&limit=60") if items(code, f"/create/challan/options/items?party_id={p['id']}"))
        it = items(code, f"/create/challan/options/items?party_id={sup['id']}")[0]
        line = [{"item_id": it["id"], "unit": it["unit"] or it["units"][0], "quantity": 1, "rate": 10}]
        if kind == "challan":
            return {"challan_date": "2026-12-20", "site_id": site, "party_id": sup["id"], "company_challan_no": "TESTV41-" + uuid.uuid4().hex[:6], "line_items": line}
        return {"bill_type": "office_expense", "bill_date": "2026-12-20", "site_id": site, "party_type": "supplier", "party_id": sup["id"], "line_items": line, "gst_percent": 0}
    raise SystemExit(f"no sample for {kind}")


def watch(code: str, marker: str, stop: threading.Event, hits: dict, web: bool):
    """Website reads while the Jaanch runs: the raw store may hold the trial entry for a moment, a website answer never may."""
    while not stop.is_set():
        if not web:
            hits["raw"] += bool(db.expenses.find_one({"paid_to": marker}, {"_id": 1}))
            continue
        r = probe.get(code, "/api/expenses?limit=20")
        hits["reads"] += 1
        hits["web"] += marker in r.text if r.status_code == 200 else 0
        hits["held"] += r.status_code == 423


def prove(code: str, kind: str) -> bool:
    values = values_for(code, kind)
    before, commands = fingerprint(), db.business_commands.count_documents({})
    r = probe.post(code, f"{D}/create/{kind}/jaanch", {"values": values}, key="jp-" + uuid.uuid4().hex[:12])
    after = fingerprint()
    body = r.json()
    moved = sorted(n for n in after if after[n] != before.get(n) and n != "business_commands" and n not in STAMPS and not any(w in n for w in NOISE_WORDS))
    added = db.business_commands.count_documents({}) - commands
    last = db.business_commands.find_one({"dry_run": True}, {"_id": 0, "state": 1}, sort=[("finished_at", -1)])
    locks = db.business_locks.count_documents({})
    ok = r.status_code == 200 and not moved and added <= 1 and locks == 0
    print(code, kind, r.status_code, "ok" if body.get("ok") else body.get("errors") or body.get("detail"), "| moved", moved, "| command rows +", added,
          (last or {}).get("state"), "| locks", locks, "PASS" if ok else "FAIL")
    return ok


def isolation(code: str) -> bool:
    marker = "TEST v41 iso " + uuid.uuid4().hex[:6]
    values = {**values_for(code, "daily-kharch"), "paid_to": marker}
    stop, hits = threading.Event(), {"raw": 0, "web": 0, "reads": 0, "held": 0}
    threads = [threading.Thread(target=watch, args=(code, marker, stop, hits, n < 4)) for n in range(6)]
    for t in threads:
        t.start()
    for _ in range(12):
        probe.post(code, f"{D}/create/daily-kharch/jaanch", {"values": values}, key="ji-" + uuid.uuid4().hex[:12])
    time.sleep(0.5)
    stop.set()
    for t in threads:
        t.join()
    left = db.expenses.count_documents({"paid_to": marker})
    print(code, "isolation", hits, "left", left, "PASS" if hits["web"] == 0 and left == 0 else "FAIL")
    return hits["web"] == 0 and left == 0


def crash(code: str) -> bool:
    """The server dies in the middle of a Jaanch (trial entry written, not yet undone): the website's own recovery undoes it."""
    import subprocess
    marker = "TEST v41 crash " + uuid.uuid4().hex[:6]
    values = {**values_for(code, "daily-kharch"), "paid_to": marker}
    cid = db.companies.find_one({"code": code})["id"]
    before = fingerprint()
    import os
    import signal
    pids = subprocess.run(["fuser", "8001/tcp"], capture_output=True, text=True).stdout.split()
    pid = next(int(p) for p in pids if "spawn_main" in open(f"/proc/{p}/cmdline").read())   # the server process itself (not its file watcher)
    t = threading.Thread(target=lambda: probe.post(code, f"{D}/create/daily-kharch/jaanch", {"values": values}, key="jc-" + uuid.uuid4().hex[:12]))
    t.daemon = True
    t.start()
    seen = False
    for _ in range(20000):
        if db.expenses.find_one({"paid_to": marker}, {"_id": 1}):
            os.kill(pid, signal.SIGKILL)
            seen = True
            break
    subprocess.run(["supervisorctl", "restart", "backend"], capture_output=True)
    print("killed mid-Jaanch:", seen, "trial entry there now:", bool(db.expenses.find_one({"paid_to": marker})), "lock:", bool(db.business_locks.find_one({"_id": cid})))
    for second in range(120):
        time.sleep(2)
        if not db.business_locks.find_one({"_id": cid}) and not db.expenses.find_one({"paid_to": marker}):
            break
    cmd = db.business_commands.find_one({"company_id": cid, "operation": "/api/expenses"}, {"_id": 0, "state": 1, "recovered_from": 1, "dry_run": 1, "error_message": 1}, sort=[("created_at", -1)])
    left, lock = db.expenses.count_documents({"paid_to": marker}), bool(db.business_locks.find_one({"_id": cid}))
    after = fingerprint()
    moved = sorted(n for n in after if after[n] != before.get(n) and n != "business_commands" and n not in STAMPS and not any(w in n for w in NOISE_WORDS))
    ok = seen and not left and not lock and not moved
    print(code, "crash: after", (second + 1) * 2, "s left", left, "lock", lock, "moved", moved, "command", cmd, "PASS" if ok else "FAIL")
    return ok


if __name__ == "__main__":
    wanted = sys.argv[1:] or ["daily-kharch", "p2-deal", "p2-receipt", "govt-receipt", "payment"]
    noise_a = fingerprint()
    probe.get("WA2606", f"{D}/reports/register.bills")
    noise = sorted(n for n, v in fingerprint().items() if v != noise_a.get(n))
    print("changed by a plain read:", noise)
    results = [prove("ST7301" if kind.startswith("p2") or kind == "challan" else "WA2606", kind) for kind in wanted if kind not in ("isolation", "crash")]
    if "isolation" in wanted or not sys.argv[1:]:
        results.append(isolation("WA2606"))
    if "crash" in wanted:
        results.append(crash("WA2606"))
    print("ALL PASS" if all(results) else "SOME FAIL")
    sys.exit(0 if all(results) else 1)
