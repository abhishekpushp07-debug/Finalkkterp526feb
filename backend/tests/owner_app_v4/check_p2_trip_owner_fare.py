"""Phase 2 A5 (ST7301, Jaanch only): the Trip "Dohra bhaada" warning shows the owner the earlier challan's transport charge with its date and
number; a create-only person still gets the number and date only."""
import sys
import probe

db = probe.db
BAD = []
D = "/api/owner-app/v1"
cid = db.companies.find_one({"code": "ST7301"})["id"]
SIX = "2ea338ed-6ee7-4632-9119-507b97486aa9"   # TEST v42 Create Only Six


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


ch = db.challans.find_one({"company_id": cid, "party_type": "supplier", "transport_charge": {"$gt": 0}, "checked_status": {"$ne": "rejected"}},
                          {"_id": 0, "challan_no": 1, "challan_date": 1, "transport_charge": 1})
party = probe.get("ST7301", f"{D}/create/trip/options/parties", SIX).json()["options"]
pick = next(((p, s) for p in party for s in [probe.get("ST7301", f"{D}/create/trip/options/services?party_id={p['id']}", SIX).json()["options"]] if s), None)
v = {"entry_date": "2026-12-12", "site_id": "4784f552-7518-428b-9b16-f7ef423f3cf7", "party_id": pick[0]["id"], "vehicle_no": "TEST P2A5",
     "lines": [{"item_id": pick[1][0]["id"], "quantity": 1}], "supplier_challan_no": ch["challan_no"]}
charge = f"Rs {ch['transport_charge']:,.2f}"
own = probe.post("ST7301", f"{D}/create/trip/jaanch", {"values": v}).json().get("warning") or {}
print("owner:", own.get("message"))
ok(own.get("code") == "double_fare" and ch["challan_no"] in own["message"] and str(ch.get("challan_date")) in own["message"] and charge in own["message"],
   "owner: number, date and the earlier transport charge")
six = probe.post("ST7301", f"{D}/create/trip/jaanch", {"values": v}, SIX).json().get("warning") or {}
print("create-only:", six.get("message"))
ok(six.get("code") == "double_fare" and ch["challan_no"] in six["message"] and "Rs" not in six["message"], "create-only: number and date, no rupee figure")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
