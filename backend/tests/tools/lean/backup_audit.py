"""Lean backup audit (reads; the recovery test only stamps last_check on the backup it opens, like the Owner's button).
For every company: health says protected; the newest nightly copy is ready (server copy + verified off-server copy); it holds
every list the company has now (nothing of the company is never copied); the recovery test opens it and every count matches;
nothing older than 30 days is kept; expired copies left no server file. Plus: night runs of the last 14 days.
usage: python3 backup_audit.py [CODE ...]"""
import json
import os
import sys
from collections import Counter
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session  # noqa: E402

sys.path.insert(0, "/app/backend")
from backup_format import NEVER_COPIED, copied  # noqa: E402

TODAY = datetime.now(ZoneInfo("Asia/Kolkata")).date()


def main(codes):
    db, counts, problems, notes = database(), Counter(), [], []
    names = copied(db.list_collection_names())
    for company, owner in people(db, codes or None, owners=True):
        cid, code = company["id"], company["code"]
        s = session(company, owner)
        health = s.get(f"{API}/admin/backups", timeout=60).json()
        counts[f"health_{health['status']}"] += 1
        if health["status"] != "protected":
            problems.append(f"{code}: backup health {health['status']}")
        daily = db.backup_records.find_one({"company_id": cid, "kind": "daily", "expired": False}, sort=[("created_at", -1)])
        if not daily:
            problems.append(f"{code}: no nightly backup")
            continue
        if not (daily["status"] == "ready" and daily.get("local_ok") and daily.get("remote_verified")):
            problems.append(f"{code}: newest nightly copy {daily['status']} (server {daily.get('local_ok')}, off-server {daily.get('remote_verified')})")
        made = daily["created_at"]
        for n in names:
            q = {"id": cid} if n == "companies" else {"company_id": cid}
            if n not in daily["counts"] and db[n].count_documents(q, limit=1):
                older = db[n].count_documents({**q, "created_at": {"$lt": made}}, limit=1)
                (problems if older else notes).append(f"{code}: list '{n}' has company rows {'from before the copy ' if older else ''}but is not in it")
        counts["lists_in_newest_copy"] += len(daily["counts"])
        check = s.post(f"{API}/admin/backups/{daily['id']}/verify", timeout=280).json()["check"]
        counts[f"recovery_{'passed' if check.get('passed') else 'failed'}"] += 1
        counts["records_reopened"] += check.get("records", 0)
        if not check.get("passed") or check.get("server_copy") != "ok" or check.get("off_server_copy") != "ok":
            problems.append(f"{code}: recovery test {check}")
        for r in db.backup_records.find({"company_id": cid}, {"_id": 0, "day": 1, "expired": 1, "local_path": 1}):
            old = (TODAY - date.fromisoformat(r["day"])).days >= 30
            if old and not r.get("expired"):
                problems.append(f"{code}: a {r['day']} copy is kept past 30 days")
            if r.get("expired") and r.get("local_path") and os.path.exists(r["local_path"]):
                problems.append(f"{code}: an expired copy still has its server file")
            counts["records_expired" if r.get("expired") else "records_kept"] += 1
        counts["companies"] += 1
    since = (TODAY - timedelta(days=13)).isoformat()
    nights = {}
    for r in db.cron_runs.find({"job": "nightly-backup", "day": {"$gte": since}}, {"_id": 0, "day": 1, "status": 1}):
        nights[r["day"]] = r["status"] if nights.get(r["day"]) != "succeeded" else "succeeded"
    days = [(TODAY - timedelta(days=i)).isoformat() for i in range(13, -1, -1)]
    counts["nights_succeeded"] = sum(1 for d in days if nights.get(d) == "succeeded")
    counts["nights_missing_or_cut"] = len(days) - counts["nights_succeeded"]
    notes.append("nights (14 days, preview): " + " ".join(f"{d[5:]}:{(nights.get(d) or '-')[0]}" for d in days))
    print(json.dumps(dict(sorted(counts.items()))))
    print(f"problems {len(problems)} notes {len(notes)} never_copied {sorted(NEVER_COPIED)[:3]}...")
    for line in problems[:20] + notes[:12]:
        print(" ", line[:220])
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
