"""Lean trial 2 (read-only): Checking rules in the stored data, every company, every module with a checked_status.
  own      : the checker is the entry's maker (created_by)                  -> must be 0
  same2    : the 2nd Opinion decider is the first checker (flagged_by)      -> must be 0
  before   : decided before the entry existed (checked_at < created_at)     -> must be 0
  edited   : changed by someone else after the decision, status kept        -> candidates (an edit should send it back;
             workflow steps like converted / cancelled / approved are not edits)
Decisions taken before a rule existed are counted apart as "old" (maker-checker 2026-11-22, 2nd Opinion 2026-12-04).
Prints counts per module and at most 12 sample lines (entry numbers only). usage: trial_checking.py"""
import os
import sys

from dotenv import load_dotenv
from pymongo import MongoClient

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, "/app/backend")
from mask import show

load_dotenv("/app/backend/.env")
MAKER_RULE, OPINION_RULE = "2026-11-22", "2026-12-04"
WORKFLOW = {"converted", "cancelled", "approved", "pending", "invoiced"}
NUMBER = ("bill_no", "payment_no", "challan_no", "expense_no", "receipt_no", "income_no", "entry_no", "deal_no", "slip_no", "number", "id")


def label(doc):
    return next((str(doc[k]) for k in NUMBER if doc.get(k)), "?")


def main():
    from rejected_rule import RULE_ON
    db = MongoClient(os.environ["MONGO_URL"])[os.environ["DB_NAME"]]
    codes = {c["id"]: c.get("code") for c in db.companies.find({}, {"_id": 0, "id": 1, "code": 1})}
    collections = sorted(set(RULE_ON) | {c for c in db.list_collection_names() if db[c].find_one({"checked_by": {"$exists": True}}, {"_id": 1})})
    totals, samples = {}, []
    for coll in collections:
        fields = {k: 1 for k in ("company_id", "created_by", "created_at", "updated_by", "updated_at", "checked_status", "checked_by",
                                 "checked_at", "flagged_by", "flagged_at", "status", "old_deal_retired", *NUMBER)}
        decided = db[coll].find({"checked_status": {"$in": ["checked", "rejected", "flagged"]}}, {"_id": 0, **fields})
        row = {"decided": 0, "own": 0, "same2": 0, "before": 0, "edited": 0, "old_own": 0, "old_same2": 0}
        for d in decided:
            row["decided"] += 1
            who = d.get("checked_by") if d["checked_status"] != "flagged" else d.get("flagged_by")
            when = (d.get("checked_at") if d["checked_status"] != "flagged" else d.get("flagged_at")) or ""
            tag = f"{codes.get(d.get('company_id'), '?')} {coll} {label(d)} {d['checked_status']}"
            if who and who == d.get("created_by") and not d.get("old_deal_retired"):  # owner retire of old deals is not a Checking decision
                key = "own" if str(when) >= MAKER_RULE else "old_own"
                row[key] += 1
                samples.append(f"{key}: {tag}")
            if d["checked_status"] != "flagged" and d.get("flagged_by") and d.get("flagged_by") == d.get("checked_by") \
                    and (d.get("flagged_at") or "") <= (d.get("checked_at") or ""):
                key = "same2" if str(when) >= OPINION_RULE else "old_same2"
                row[key] += 1
                samples.append(f"{key}: {tag}")
            if when and d.get("created_at") and str(when) < str(d["created_at"])[:len(str(when))]:
                row["before"] += 1
                samples.append(f"before: {tag}")
            if when and d.get("updated_at") and str(d["updated_at"])[:19] > str(when)[:19] and d.get("updated_by") not in (None, "", "system", who) \
                    and str(d.get("status") or "").lower() not in WORKFLOW:
                row["edited"] += 1
                samples.append(f"edited: {tag}")
        if row["decided"]:
            totals[coll] = row
    bad = {c: {k: v for k, v in r.items() if k != "decided" and v} for c, r in totals.items()}
    print("modules", len(totals), "decided", sum(r["decided"] for r in totals.values()))
    print("findings", {c: r for c, r in bad.items() if r} or "none")
    if samples:
        print(show(sorted(samples, key=lambda x: x.startswith("old")), 12))
    return 1 if any(r.get("own") or r.get("same2") or r.get("before") for r in bad.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
