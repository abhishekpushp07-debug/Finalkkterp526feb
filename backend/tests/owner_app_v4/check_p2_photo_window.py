"""Phase 2 A2 (ST7301): a Checking-only person sees another person's entry photos only within 30 minutes of opening its review; the owner always."""
import sys
import uuid
from datetime import UTC, datetime, timedelta

import probe

db = probe.db
BAD = []
D = "/api/owner-app/v1"
cid = db.companies.find_one({"code": "ST7301"})["id"]
CHECKER = db.users.find_one({"company_id": cid, "phone": "9111107303"})["id"]   # Step Checker: Checking right, no Challan View


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


def sees():
    got = probe.get("ST7301", f"{D}/checking/challans/{eid}/photos", CHECKER)
    return got.status_code == 200 and got.json().get("all") is True and bool(got.json().get("photos"))


def thumb():
    return probe.get("ST7301", f"{D}/checking/challans/{eid}/photos/{fid}/thumb", CHECKER).status_code


rows = db.challans.find({"company_id": cid, "checked_status": {"$in": ["unchecked", None]}, "attachments.0": {"$exists": True},
                         "created_by": {"$ne": CHECKER}}, {"_id": 0, "id": 1, "challan_no": 1}).limit(20)
row = next(r for r in rows if (probe.get("ST7301", f"{D}/checking/challans/{r['id']}/photos").json().get("count") or 0) > 0)
eid = row["id"]
fid = next(p["id"] for p in probe.get("ST7301", f"{D}/checking/challans/{eid}/photos").json()["photos"] if (p.get("type") or "").startswith("image"))
print("entry", row["challan_no"])
opened = probe.post("ST7301", f"{D}/checking/challans/{eid}/open", {"session_id": "w" + uuid.uuid4().hex[:8]}, CHECKER)
ok(opened.status_code == 200, f"review opened ({opened.status_code})")
stamp = db.challans.find_one({"id": eid}, {"_id": 0, "last_opened_at": 1, "opened_by": 1})
ok(stamp.get("opened_by") == CHECKER and bool(stamp.get("last_opened_at")), "the open is stamped (last_opened_at)")
ok(sees() and thumb() == 200, "just after opening: every photo, and it opens")
old = (datetime.now(UTC) - timedelta(minutes=31)).isoformat()
db.challans.update_one({"id": eid}, {"$set": {"last_opened_at": old}})
ok(not sees() and thumb() in (403, 404), "31 minutes after his open: photos closed again")
db.challans.update_one({"id": eid}, {"$unset": {"last_opened_at": ""}, "$set": {"first_opened_at": old}})
ok(not sees(), "an old open without the new stamp (first open 31 min ago): closed")
ok(probe.get("ST7301", f"{D}/checking/challans/{eid}/photos").json().get("all") is True, "Owner sees every photo all the time")
again = probe.post("ST7301", f"{D}/checking/challans/{eid}/open", {"session_id": "w" + uuid.uuid4().hex[:8]}, CHECKER)
ok(again.status_code == 200 and sees() and thumb() == 200, "opening the review again opens them again")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
