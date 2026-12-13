"""Guardian: the phone pipeline's own Report check (pipeline = website) for stock and a few money reports, ST7301 owner."""
import json, sys
sys.path.insert(0, "/tmp/audit/env1/backend/tests/owner_app_v4")
import probe
bad = []
for rid in ("real-stock-status", "register.other-expenses", "register.inventory-transactions", "inventory.valuation", "full.inventory.stock-summary", "wp.S1-stock-vs-planned"):
    r = probe.get("ST7301", f"/api/owner-app/v1/check/{rid}")
    j = r.json() if r.status_code == 200 else {}
    fails = [c for c in j.get("checks", []) if not c.get("ok")]
    print(rid, r.status_code, "ok" if j.get("ok") else ("nothing to compare" if j.get("nothing_to_compare") else "NOT OK"), len(j.get("checks", [])), "checks", json.dumps(fails)[:200])
    if r.status_code != 200 or fails or j.get("error"):
        bad.append(rid)
print("BAD", len(bad), bad)
