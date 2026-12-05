"""Speed map, saves (plan pocket 1): the everyday entry flow timed in the throwaway company PR1212 (junk by design).
usage: speed_writes.py OUT.json"""
import json
import re
import statistics
import sys
import time
import uuid

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

API = "http://localhost:8001/api"
TODAY = time.strftime("%Y-%m-%d")


def main(out):
    s = login_session("PR1212", "9313112120")
    times = {}

    def call(name, method, path, body=None):
        t = time.perf_counter()
        r = s.request(method, API + path, json=body, timeout=60)
        took = (time.perf_counter() - t) * 1000
        m = re.search(r"dur=([\d.]+)", r.headers.get("server-timing", ""))
        assert r.status_code == 200, f"{name} {r.status_code} {r.text[:200]}"
        times.setdefault(name, []).append((round(took, 1), float(m.group(1)) if m else None))
        return r.json()

    for _ in range(3):
        tag = uuid.uuid4().hex[:6].upper()
        project = call("project create", "POST", "/projects", {"name": f"Speed P {tag}", "code": f"SP{tag}"})["project"]
        site = call("site create", "POST", "/sites", {"project_id": project["id"], "name": f"Speed S {tag}", "code": f"SS{tag}"})["site"]
        unit = call("unit create", "POST", "/masters/units", {"name": f"Bag {tag}", "symbol": f"b{tag.lower()}", "unit_type": "count"})["unit"]
        cat = call("category create", "POST", "/masters/item-categories", {"name": f"Cem {tag}", "kind": "material", "unit_ids": [unit["id"]]})["category"]
        item = call("item create", "POST", "/items", {"name": f"OPC {tag}", "unit": unit["symbol"], "category_id": cat["id"]})["item"]
        party = call("party create", "POST", "/parties", {"party_type": "supplier", "name": f"TEST Speed Supplier {tag}", "assigned_site_id": site["id"],
                                                          "item_category_ids": [cat["id"]]})["party"]
        bank = call("bank create", "POST", "/bank-accounts", {"bank_name": f"Speed Bank {tag}", "account_name": "Speed", "account_no": f"8{uuid.uuid4().int % 10**11:011d}",
                                                             "ifsc_code": "SBIN0000001", "opening_balance": 1000, "opening_balance_date": TODAY})["account"]
        challan = call("challan create", "POST", "/challans", {"challan_date": TODAY, "site_id": site["id"], "party_id": party["id"], "party_type": "supplier",
                                                               "company_challan_no": f"SP-{tag}", "line_items": [{"item_id": item["id"], "item_name": item["name"],
                                                               "unit": unit["symbol"], "quantity": 2, "rate": 10, "amount": 20}]})["challan"]
        call("challan approve", "POST", f"/challans/{challan['id']}/approve")
        call("challan to bill", "POST", f"/challans/{challan['id']}/convert-to-bill", {"bill_date": TODAY})
        call("payment create", "POST", "/payments", {"payment_date": TODAY, "payment_type": "supplier", "site_id": site["id"], "party_id": party["id"],
                                                     "party_type": "supplier", "bank_account_id": bank["id"], "amount": 5, "reference_no": f"UTR{tag}"})
        call("party ledger after save", "GET", f"/ledgers/{party['id']}")
        call("bills list after save", "GET", "/bills")
        call("payments list after save", "GET", "/payments")
    rows = [{"step": k, "ms": statistics.median(t for t, _ in v), "server_ms": statistics.median(s for _, s in v if s is not None)} for k, v in times.items()]
    with open(out, "w") as f:
        json.dump({"company": "PR1212", "made_at": time.strftime("%Y-%m-%d %H:%M"), "steps": rows}, f, indent=1)
    for r in rows:
        print(f"{r['ms']:7.1f} ms (server {r['server_ms']:6.1f})  {r['step']}")


if __name__ == "__main__":
    main(sys.argv[1])
