"""Step 21 backup rehearsal on throwaway NI0901: fingerprint -> backup -> verify -> change data -> restore -> fingerprint again.
Every business collection must come back exactly (ids + content hash). Run: python3 tests/phase2/backup_rehearsal.py"""
import hashlib
import json
import sys
import time

from dotenv import dotenv_values
from pymongo import MongoClient

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import BASE_URL, login_session  # noqa: E402
from backup_service import KEPT_ON_RESTORE, NEVER_COPIED  # noqa: E402

env = dotenv_values("/app/backend/.env")
DB = MongoClient(env["MONGO_URL"])[env["DB_NAME"]]
CID = DB.companies.find_one({"code": "NI0901"})["id"]
# Restore itself writes its own command journal row and history; those are expected to differ.
SELF_WRITTEN = {"business_commands", "audit_logs"}


def fingerprint():
    out = {}
    for name in sorted(DB.list_collection_names()):
        if name in NEVER_COPIED or name in KEPT_ON_RESTORE or name in SELF_WRITTEN or name.startswith("system."):
            continue
        docs = list(DB[name].find({"company_id": CID}, {"_id": 0}))
        if not docs:
            continue
        docs.sort(key=lambda d: str(d.get("id") or json.dumps(d, sort_keys=True, default=str)))
        out[name] = (len(docs), hashlib.sha256(json.dumps(docs, sort_keys=True, default=str).encode()).hexdigest()[:16])
    return out


def main():
    owner = login_session("NI0901", "9111100901")
    before = fingerprint()
    t = time.monotonic()
    run = owner.post(BASE_URL + "/api/admin/backups/run")
    assert run.status_code == 200, run.text
    backup = run.json()["backup"]
    took_backup = round(time.monotonic() - t, 1)
    check = owner.post(f"{BASE_URL}/api/admin/backups/{backup['id']}/verify").json()["check"]
    site = DB.sites.find_one({"company_id": CID, "status": {"$ne": "inactive"}}, {"_id": 0, "id": 1})
    change = owner.post(BASE_URL + "/api/other-income/entries", json={
        "site_id": site["id"], "income_source": "Service Income", "received_from": "REHEARSAL CHANGE", "income_date": time.strftime("%Y-%m-%d"),
        "payment_mode": "cash", "cash_amount": 1, "bank_amount": 0, "reference_no": "", "remarks": "backup rehearsal"})
    changed = fingerprint() != before
    t = time.monotonic()
    restored = owner.post(f"{BASE_URL}/api/admin/backups/{backup['id']}/restore", json={"confirm_text": "RESTORE"})
    took_restore = round(time.monotonic() - t, 1)
    after = fingerprint()
    differs = {k: (before.get(k), after.get(k)) for k in set(before) | set(after) if before.get(k) != after.get(k)}
    result = {"at": time.strftime("%Y-%m-%d %H:%M"), "company": "NI0901", "collections": len(before),
              "records": sum(n for n, _ in before.values()), "backup_seconds": took_backup, "verify": check,
              "change_made": change.status_code == 200 and changed, "restore_status": restored.status_code,
              "restore_seconds": took_restore, "restore_result": restored.json() if restored.status_code == 200 else restored.text[:300],
              "differences_after_restore": differs, "pass": restored.status_code == 200 and not differs}
    json.dump(result, open("/app/test_reports/phase2/step21_backup_rehearsal.json", "w"), indent=1, default=str)
    print(json.dumps({k: result[k] for k in ("collections", "records", "backup_seconds", "change_made", "restore_status", "restore_seconds", "pass")}))
    print("differences:", differs)


if __name__ == "__main__":
    main()
