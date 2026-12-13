"""Checking through the door in WA2606 (test company) on the app-made Daily Kharch EXP00042: list, detail, own-entry refusal, 30-second clock,
Flag needs a reason, Flag, then Check after the review clock by the same checker, and the same key again = the same decision."""
import sys
import time
import uuid

import probe

DOOR = "/api/owner-app/v1"
ENTRY = sys.argv[1] if len(sys.argv) > 1 else "585c04b5-4425-482a-aef8-9f8e7d852c00"
CHECKER = "0df4f233-1058-43ee-9183-233d85403f77"
db = probe.db

listing = probe.get("WA2606", f"{DOOR}/checking?type=expenses&limit=5", CHECKER).json()
print("list", listing.get("total"), [t for t in listing.get("types", []) if t["key"] == "expenses"], listing.get("entries", [{}])[0])
detail = probe.get("WA2606", f"{DOOR}/checking/expenses/{ENTRY}", CHECKER).json()
print("detail", detail.get("facts"), "own", detail.get("own"), "photos", probe.get("WA2606", DOOR + detail["photos"], CHECKER).json().get("count"))
own = probe.post("WA2606", f"{DOOR}/checking/expenses/{ENTRY}", {"status": "checked", "confirmed": True}, key="o" + uuid.uuid4().hex).json()
print("owner checks own entry:", own)
opened = probe.post("WA2606", f"{DOOR}/checking/expenses/{ENTRY}/open", {"session_id": "app-test"}, CHECKER).json()
print("open", opened)
early = probe.post("WA2606", f"{DOOR}/checking/expenses/{ENTRY}", {"status": "checked", "confirmed": True}, CHECKER, key="e" + uuid.uuid4().hex).json()
print("check at once:", early)
no_reason = probe.post("WA2606", f"{DOOR}/checking/expenses/{ENTRY}", {"status": "flagged"}, CHECKER, key="n" + uuid.uuid4().hex).json()
print("flag without reason:", no_reason)
flag_key = "f" + uuid.uuid4().hex
flag = probe.post("WA2606", f"{DOOR}/checking/expenses/{ENTRY}", {"status": "flagged", "reason": "TEST v4 app flag"}, CHECKER, key=flag_key).json()
again = probe.post("WA2606", f"{DOOR}/checking/expenses/{ENTRY}", {"status": "flagged", "reason": "TEST v4 app flag"}, CHECKER, key=flag_key).json()
print("flag:", flag, "same key again:", again)
wait = max(0, opened.get("remaining_seconds") or 0) + 2
time.sleep(wait)
check = probe.post("WA2606", f"{DOOR}/checking/expenses/{ENTRY}", {"status": "checked", "confirmed": True}, CHECKER, key="c" + uuid.uuid4().hex).json()
print("check after review:", check)
doc = db.expenses.find_one({"id": ENTRY}, {"_id": 0, "checked_status": 1, "checked_by_name": 1})
hist = list(db.audit_logs.find({"record_id": ENTRY, "audit_version": 2}, {"_id": 0, "action": 1, "via": 1, "user_name": 1, "changed_fields.checked_status": 1}).sort("created_at", 1))
print("entry", doc)
for h in hist:
    print("  history", h)
ok = not own.get("ok") and not early.get("ok") and not no_reason.get("ok") and flag.get("ok") and again == flag and check.get("ok") and doc["checked_status"] == "checked"
print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
