# Probe for iteration 335 UI checks: Checking list order, entries beyond the first 50, deep-search targets.
import sys, json
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session

s = login_session("ST7301", "9111107303")
r = s.get(f"{BASE_URL}/api/checking/pending", params={"light": "true"}, timeout=120).json()
ents = r["entries"]
unc = sorted([e for e in ents if e.get("checked_status") == "unchecked"], key=lambda e: e.get("created_at") or "")
fl = [e for e in ents if e.get("checked_status") == "flagged"]
no = lambda e: e.get("_ref") or e.get("bill_no") or e.get("challan_no") or e.get("payment_no") or e.get("expense_no") or e.get("receipt_no") or "-"
print("total", r["total"], "entries", len(ents), "unchecked", len(unc), "flagged", len(fl), "capped", r["capped"])
print("first5", [(e["_module"], e["id"], no(e), e["created_at"]) for e in unc[:5]])
print("51-53", [(e["_module"], e["id"], no(e), e.get("operator_name")) for e in unc[50:53]])
print("last3", [(e["_module"], e["id"], no(e)) for e in unc[-3:]])
pays = sorted([no(e) for e in ents if e["_module"] == "payments"])
print("pays loaded", len(pays), pays[:2], pays[-2:])
tds = [(e["id"], e.get("payment_kind"), no(e)) for e in unc if e["_module"] == "payments" and e.get("payment_kind") not in (None, "payment")]
print("tds", tds[:5], "idx", [i for i, e in enumerate(unc) if e["_module"] == "payments" and e.get("payment_kind") not in (None, "payment")][:5])
drive = [(i, e["id"], e.get("operator_name"), e.get("file_name") or e.get("name")) for i, e in enumerate(unc) if e["_module"] == "uploaded_files"]
print("drive", drive[:5])
mods = {}
for e in unc: mods[e["_module"]] = mods.get(e["_module"], 0) + 1
print("mods", mods)
print("types", r["types"])
me = s.get(f"{BASE_URL}/api/auth/me", timeout=30).json()
uid = (me.get("user") or me).get("id")
print("my entries", [(i, e["_module"], no(e)) for i, e in enumerate(unc + fl) if uid in (e.get("created_by"), e.get("updated_by"))][:5])
deep = s.get(f"{BASE_URL}/api/checking/pending", params={"light": "true", "search": "PAY00600"}, timeout=120).json()
print("deep PAY00600", [(e["_module"], no(e), e["checked_status"]) for e in deep["entries"]][:5], "PAY00600 in normal list:", "PAY00600" in pays)
