"""Iter354 UI fixture helper: `make` = 1 TEST entry on TEST S5 Fixture Work (ids to /tmp/i354.json); `cancel` = cancel it if still un-billed."""
import json
import sys

sys.path.insert(0, "/app/backend/tests")
import test_subcontract_s5_s6_iter354 as t  # noqa: E402

s = t._login.__wrapped__("9111107301") if hasattr(t._login, "__wrapped__") else t._login("9111107301")
site = next(x for x in s.get(f"{t.SW}/sites", timeout=60).json()["sites"] if x["name"] == "TEST P13 Photo Site")
party = next(c for c in s.get(f"{t.LR}/contractors", timeout=60).json()["contractors"] if c["name"] == "Ramesh hz24270")
work = next(w for w in s.get(t.SW, params={"site_id": site["id"]}, timeout=60).json()["works"] if w["name"] == t.WORK)
theka = next(x for x in s.get(f"{t.SC}/site/{site['id']}", timeout=60).json()["thekas"] if x["work_id"] == work["id"] and x["party_id"] == party["id"])
fx = {"s": s, "site": site, "party": party, "work": work, "theka": theka, "w": party["services"][0], "a": party["services"][1], "made": []}
if sys.argv[1] == "make":
    e = t._entry(fx)
    out = {"site": site["id"], "party": party["id"], "theka": theka["id"], "entry": e["id"], "entry_no": e["entry_no"],
           "bills": [b["id"] for b in theka["billing"]["bills"]][-3:], "bill_nos": [b["bill_no"] for b in theka["billing"]["bills"]][-3:]}
    json.dump(out, open("/tmp/i354.json", "w"))
    print(out)
else:
    d = json.load(open("/tmp/i354.json"))
    doc = t.DB.labour_register.find_one({"id": d["entry"]})
    if doc and not doc.get("bill_id") and doc["status"] == "active":
        print(s.post(f"{t.LR}/entries/{d['entry']}/cancel", json={"reason": "TEST iter354 UI cleanup"}, timeout=60).status_code)
    else:
        print("billed or gone", doc.get("bill_no") if doc else None)
