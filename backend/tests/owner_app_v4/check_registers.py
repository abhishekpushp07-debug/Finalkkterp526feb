"""Pipeline v4 registers: every new register opens and its Report check ties to the website, in the test companies (read-only).
python tests/owner_app_v4/check_registers.py [report ids...]"""
import json
import sys
import time

import probe

DOOR = "/api/owner-app/v1"
IDS = sys.argv[1:] or ["register.bills", "register.payments", "register.challans", "register.govt-receipts", "register.other-income", "register.daily-kharch",
                       "register.site-transfers", "register.salary", "register.labour", "register.fee", "register.kiraya", "register.trip", "stock-ledger"]
bad = 0
for code in ("ST7301", "WA2606"):
    for rid in IDS:
        t = time.time()
        r = probe.get(code, f"{DOOR}/check/{rid}")
        ms = int((time.time() - t) * 1000)
        if r.status_code != 200:
            bad += 1
            print("FAIL", code, rid, r.status_code, r.text[:300])
            continue
        d = r.json()
        d = d.get("result", d)
        wrong = [x for x in d.get("checks", []) if not x["ok"]]
        ok = d.get("opens") and (d.get("ok") or (d.get("nothing_to_compare") and not wrong)) and not d.get("error")   # 4.2.1: nothing to compare is no fault
        bad += 0 if ok else 1
        print(("OK  " if d.get("ok") else "NONE") if ok else "FAIL", code, rid, f"{ms}ms", f"checks={len(d.get('checks', []))}", d.get("error") or "", json.dumps(wrong, default=str)[:600])
print("BAD", bad)
sys.exit(1 if bad else 0)
