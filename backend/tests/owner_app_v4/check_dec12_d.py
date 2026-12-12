"""Plan 12 Dec D checklist (read-only): the phone's draft rules from the pipeline, and save keys kept at least 30 days on the server."""
import sys

import probe

db = probe.db
bad = []


def expect(label, ok, *info):
    print(("PASS " if ok else "FAIL ") + label, *info)
    if not ok:
        bad.append((label, info))


v = probe.get("ST7301", "/api/owner-app/v1/version").json()
drafts = v.get("drafts") or {}
expect("/version: draft rules (20 drafts, 7 days, save key 30+ days, Jaanch again)", drafts == {"most": 20, "days": 7, "save_key_days": 30, "jaanch_again": True}, drafts)
ttl = [(i["name"], i["expireAfterSeconds"]) for i in db.business_commands.list_indexes() if "expireAfterSeconds" in i]
expect("save keys never expire before 30 days (no shorter TTL)", all(s >= 30 * 86400 for _, s in ttl), ttl)
old = db.business_commands.find_one({"state": "succeeded", "result": {"$exists": True}}, {"_id": 0, "created_at": 1}, sort=[("created_at", 1)])
expect("oldest saved answers are still kept", bool(old), old)
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
