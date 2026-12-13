"""Review iteration_19 fixes (ST7301 read + Jaanch only): R-BUG-311 Other Income row opens read-only for a viewer without Checking;
R-BUG-350 Trip double-fare warning carries no rupee figure; R-BUG-326 Detailed Salary Payments cards keep only the last 4 digits."""
import sys
import probe

db = probe.db
BAD = []
D = "/api/owner-app/v1"
SIX = "2ea338ed-6ee7-4632-9119-507b97486aa9"
cid = db.companies.find_one({"code": "ST7301"})["id"]


def expect(name, ok, *seen):
    print("PASS" if ok else "FAIL", name, *([] if ok else seen))
    ok or BAD.append(name)


viewer = next((u for u in db.users.find({"company_id": cid, "status": "approved", "is_owner": {"$ne": True}}, {"_id": 0, "id": 1, "name": 1, "permission_keys": 1})
               if "operations.other_income.view" in (u.get("permission_keys") or []) and "workflow.checking.view" not in (u.get("permission_keys") or [])
               and not u.get("site_ids")), None)
oi = db.other_income.find_one({"company_id": cid, "site_id": {"$nin": [None, ""]}, "checked_status": {"$ne": "rejected"}}, {"_id": 0, "id": 1, "entry_no": 1})
if viewer:
    r = probe.get("ST7301", f"{D}/entries/other_income/{oi['id']}", viewer["id"])
    j = r.json() if r.status_code == 200 else {}
    labels = [f["label"] for f in j.get("facts") or []]
    expect("311: Other Income row opens read-only for a viewer without Checking", r.status_code == 200 and j.get("read_only") and not j.get("can_decide")
           and "Entry no" in labels and "Kul income" in labels, r.status_code, r.text[:200], viewer["name"])
else:
    print("SKIP 311: no ST7301 person with Other Income view but no Checking view")
o = probe.get("ST7301", f"{D}/entries/other_income/{oi['id']}").json()
expect("311: Owner still gets the checker detail", o.get("read_only") is False and o.get("facts"), o.get("read_only"))

ch = db.challans.find_one({"company_id": cid, "party_type": "supplier", "transport_charge": {"$gt": 0}, "checked_status": {"$ne": "rejected"}}, {"_id": 0, "challan_no": 1})
party = probe.get("ST7301", f"{D}/create/trip/options/parties", SIX).json()["options"]
pick = next(((p, s) for p in party for s in [probe.get("ST7301", f"{D}/create/trip/options/services?party_id={p['id']}", SIX).json()["options"]] if s), None)
v = {"entry_date": "2026-12-12", "site_id": "4784f552-7518-428b-9b16-f7ef423f3cf7", "party_id": pick[0]["id"], "vehicle_no": "TEST R350",
     "lines": [{"item_id": pick[1][0]["id"], "quantity": 1}], "supplier_challan_no": ch["challan_no"]}
w = probe.post("ST7301", f"{D}/create/trip/jaanch", {"values": v}, SIX).json().get("warning") or {}
expect("350: double fare warning names the challan, no rupee figure", w.get("code") == "double_fare" and ch["challan_no"] in w.get("message", "")
       and "Rs" not in w.get("message", "") and "₹" not in w.get("message", ""), w)

cards = probe.get("ST7301", "/api/detailed-reports/salary-payments?limit=100").json().get("cards") or []
full = [c["party_bank"]["account_no"] for c in cards if isinstance(c.get("party_bank"), dict) and c["party_bank"].get("account_no")
        and not str(c["party_bank"]["account_no"]).startswith("••")]
expect("326: Detailed Salary Payments keep only the last 4 digits", not full and cards, len(cards), len(full))
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
