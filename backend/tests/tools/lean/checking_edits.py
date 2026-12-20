"""Lean Phase 2 Checking audit (read-only): an Edit sends a decided entry back to Checking.
For every entry now Checked / 2nd Opinion / Rejected (all modules with the Rejected rule), look in the history (audit v2) for a
content change made AFTER that decision. If one exists, the entry should not still carry the old decision.
Bookkeeping fields (check / flag / time stamps / links / status words, RA bill GST info) are not content. usage: checking_edits.py"""
import os
import re
import sys
from collections import Counter

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/app/backend")
from mask import show

load_dotenv("/app/backend/.env")
BOOKKEEPING = re.compile(r"check|flag|updated|_at$|opened|viewed|revision|version|journal|lock|^status$|_bill_id|invoice|allocat|settle|"
                         r"linked|source_|mirror|sync|history|attachments|first_|last_|count$|seen|cache|ledger_|remark_html|_ids$|"
                         r"reversal|reversed|page_session|withdrawn|cancel|pending_amount|^active$|received_total|total_charges|"
                         r"_name$|approved_by|approve_remarks|moved_since_count|balance|outstanding|closed|matured|renew|consumed|used_|legacy_rule_fix|retired|paid_amount|payment_status|remaining_amount|^ra_bill_gst$|^ra_gst_mode$|^ra_gst_rate$")


def content_fields(changed):
    if not isinstance(changed, dict):
        return []
    return [k for k in changed if not BOOKKEEPING.search(k)]


def main():
    from rejected_rule import RULE_ON
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    codes = {c["id"]: c.get("code") for c in db.companies.find({}, {"_id": 0, "id": 1, "code": 1})}
    counts, problems, fields_seen = Counter(), [], Counter()
    for coll in sorted(RULE_ON):
        for d in db[coll].find({"checked_status": {"$in": ["checked", "flagged", "rejected"]}},
                               {"_id": 0, "id": 1, "company_id": 1, "checked_status": 1, "checked_at": 1, "flagged_at": 1}):
            counts["decided"] += 1
            when = str((d.get("checked_at") if d["checked_status"] != "flagged" else d.get("flagged_at")) or "")
            if not when:
                counts["no_decision_time"] += 1
                continue
            edits = db.audit_logs.find({"collection": coll, "record_id": d["id"], "action": "updated", "created_at": {"$gt": when}},
                                       {"_id": 0, "changed_fields": 1, "created_at": 1})
            for e in edits:
                real = content_fields(e.get("changed_fields"))
                if real:
                    fields_seen.update(real)
                    counts["edited_after_decision"] += 1
                    problems.append(f"{codes.get(d['company_id'])} {coll} {d['id'][:8]} {d['checked_status']} edited {str(e['created_at'])[:16]} {real[:4]}")
                    break
    print("counts", dict(counts), "fields", fields_seen.most_common(8))
    print("problems", len(problems))
    if problems:
        print(show(problems, 12))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
