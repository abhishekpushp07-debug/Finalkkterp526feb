"""Review 19 R-BUG-347: a Checking-only person sees another person's entry photos on the phone only after opening its review (ST7301)."""
import sys
import uuid

import probe

db = probe.db
BAD = []
D = "/api/owner-app/v1"
cid = db.companies.find_one({"code": "ST7301"})["id"]
CHECKER = db.users.find_one({"company_id": cid, "phone": "9111107303"})["id"]   # Step Checker: Checking right, no Challan View


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


rows = db.challans.find({"company_id": cid, "checked_status": {"$in": ["unchecked", None]}, "attachments.0": {"$exists": True},
                         "created_by": {"$ne": CHECKER}, "opened_by": {"$ne": CHECKER}}, {"_id": 0, "id": 1, "challan_no": 1, "attachments": 1}).limit(20)
row = next(r for r in rows if (probe.get("ST7301", f"{D}/checking/challans/{r['id']}/photos").json().get("count") or 0) > 0)
eid = row["id"]
print("entry", row["challan_no"])
first = probe.get("ST7301", f"{D}/checking/challans/{eid}/photos", CHECKER)
before = first.json()
print("before open", first.status_code, {k: before.get(k) for k in ("all", "count", "detail")})
ok(first.status_code == 403 or (before.get("all") is False and not before.get("photos")), "before opening the review: no photos")
fid = next(p["id"] for p in probe.get("ST7301", f"{D}/checking/challans/{eid}/photos").json()["photos"] if (p.get("type") or "").startswith("image"))
pic = probe.get("ST7301", f"{D}/checking/challans/{eid}/photos/{fid}/thumb", CHECKER)
ok(pic.status_code in (403, 404), f"before opening: the photo itself is refused ({pic.status_code})")
opened = probe.post("ST7301", f"{D}/checking/challans/{eid}/open", {"session_id": "r347" + uuid.uuid4().hex[:8]}, CHECKER)
print("open", opened.status_code, opened.text[:160])
after = probe.get("ST7301", f"{D}/checking/challans/{eid}/photos", CHECKER).json()
print("after open", {k: after.get(k) for k in ("all", "count")}, len(after.get("photos") or []))
ok(opened.status_code == 200 and after.get("all") is True and len(after.get("photos") or []) >= after.get("count") > 0, "after opening his review: every photo")
other = probe.get("ST7301", f"/api/owner-app/v1/photos/challan/{eid}", CHECKER)
ok(other.status_code == 403 or other.json().get("all") is False, f"the plain photo door (not Checking) never shows them ({other.status_code})")
pic2 = probe.get("ST7301", f"{D}/checking/challans/{eid}/photos/{fid}/thumb", CHECKER)
ok(pic2.status_code == 200, f"after opening: the photo opens ({pic2.status_code})")
owner = probe.get("ST7301", f"{D}/checking/challans/{eid}/photos").json()
ok(owner.get("all") is True, "Owner sees every photo")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
