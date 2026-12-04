"""O56 Exception Report: entries that need a second look, each with the rule that caught it.

Rules (owner's choice): late entry (made 7+ days after its date), possible duplicate (same type, party, amount and date), biggest
5% (per entry type, types with 10+ entries), rejected / flagged by the checker, cancelled / reversed entries, deleted entries."""
import math
from collections import defaultdict

from control_sources import MODULES, control_rows, days, ist, names, site_ids_of, today_ist, utc_window
from deps import db as raw_db
from financial_report_common import report
from supplier_settlement import money

LATE_DAYS = 7
TOP_SHARE, TOP_MIN = 0.05, 10
REF = ["bill_no", "payment_no", "challan_no", "receipt_no", "expense_no", "advance_no", "purpose", "staff_name"]


def hit(rule, r, reason, **extra):
    return {"rule": rule, "kind": r["kind"], "ref": r["ref"], "party": r["party"], "site": r["site"], "date": r["date"], "entered_on": r["entered_on"],
            "days_late": None, "amount": r["amount"], "checked_status": r["checked_status"], "reason": reason, "source_type": r["source_type"],
            "source_id": r["source_id"], "_entry": r["entry_id"], **({"source_entry_id": r["source_entry_id"]} if r["source_entry_id"] else {}), **extra}


def late(rows):
    out = []
    for r in rows:
        gap = days(r["date"], r["entered_on"])
        if gap is not None and gap > LATE_DAYS:
            out.append(hit("late entry", r, f"Entered on {r['entered_on']}, {gap} days after its date", days_late=gap))
    return out


def duplicates(rows):
    groups = defaultdict(list)
    for r in rows:
        if r["amount"] and not r["reversal"]:
            groups[(r["module"], r["party_id"] or r["party"], r["amount"], r["date"])].append(r)
    out = []
    for group in (g for g in groups.values() if len(g) > 1):
        for r in group:
            others = ", ".join(o["ref"] or o["entered_on"] or "" for o in group if o is not r)
            out.append(hit("possible duplicate", r, f"{len(group)} {r['kind'].lower()} entries with the same party, amount and date ({others})"))
    return out


def biggest(rows):
    out = []
    for module in MODULES:
        mine = sorted((r for r in rows if r["module"] == module and not r["reversal"] and r["amount"] > 0), key=lambda r: -r["amount"])
        if len(mine) < TOP_MIN:
            continue
        floor = mine[math.ceil(len(mine) * TOP_SHARE) - 1]["amount"]
        out += [hit("biggest 5%", r, f"Top 5% of {len(mine)} {r['kind'].lower()} entries (₹{floor:,.2f} and above)") for r in mine if r["amount"] >= floor]
    return out


def checker(rows):
    words = {"rejected": "Rejected by the checker — back with the operator", "flagged": "Waiting for 2nd opinion (a first checker rejected or flagged it)"}
    return [hit(r["checked_status"], r, words[r["checked_status"]] + (f" ({r['checked_by']})" if r["checked_by"] else "")) for r in rows if r["checked_status"] in words]


def undone(rows):
    words = {"reversal": "Minus / undo row of an earlier entry", "cancelled": "Cancelled later by a reversal row"}
    return [hit(r["reversal"], r, words[r["reversal"]]) for r in rows if r["reversal"]]


async def deleted(user, start, end, site_ids):
    lo, hi = utc_window(start, end)
    q = {"company_id": user["company_id"], "audit_version": 2, "action": "deleted", "module_name": {"$in": list(MODULES)},
         "created_at": {"$lt": hi, **({"$gte": lo} if lo else {})}}
    ids = site_ids_of(user, site_ids)
    if ids:
        q["site_id"] = {"$in": ids}
    docs = await raw_db.audit_logs.find(q, {"_id": 0, "module_name": 1, "record_id": 1, "site_id": 1, "user_name": 1, "created_at": 1, "old_values": 1}).to_list(10000)
    sites = await names(user["company_id"], "sites", [d.get("site_id") for d in docs])
    out = []
    for d in docs:
        old = d.get("old_values") or {}
        label, field = MODULES[d["module_name"]][:2]
        out.append({"rule": "deleted", "kind": label, "ref": next((old[f] for f in REF if old.get(f)), ""), "party": "", "site": sites.get(d.get("site_id")) or "",
                    "date": old.get(field), "entered_on": ist(d["created_at"]), "days_late": None,
                    "amount": money(old.get("grand_total") or old.get("amount") or old.get("total_amount") or 0), "checked_status": old.get("checked_status") or "",
                    "reason": f"Deleted by {d.get('user_name') or 'someone'} on {ist(d['created_at'], True)}", "_entry": d["record_id"]})
    return out


def grouped(rows, key):
    out = defaultdict(lambda: {"count": 0, "entries": set(), "amount": 0.0})
    for r in rows:
        g = out[r[key]]
        g["count"] += 1
        if r["_entry"] not in g["entries"]:
            g["entries"].add(r["_entry"])
            g["amount"] += r["amount"]
    return sorted(({key: k, "count": v["count"], "entries": len(v["entries"]), "amount": money(v["amount"])} for k, v in out.items()), key=lambda r: -r["count"])


async def exception_report(user, start=None, end=None, site_ids=None):
    end = end or today_ist()
    rows = await control_rows(user, start, end, site_ids)
    hits = late(rows) + duplicates(rows) + biggest(rows) + checker(rows) + undone(rows) + await deleted(user, start, end, site_ids)
    hits.sort(key=lambda h: (h["date"] or "", h["kind"], h["ref"] or ""), reverse=True)
    entries = {}
    for h in hits:
        entries.setdefault(h["_entry"], h["amount"])
    count = lambda *rules: sum(h["rule"] in rules for h in hits)  # noqa: E731
    summary = {"exception_count": len(hits), "entry_count": len(entries), "exception_amount": money(sum(entries.values())), "checked_entry_count": len(rows),
               "late_count": count("late entry"), "duplicate_count": count("possible duplicate"), "biggest_count": count("biggest 5%"),
               "rejected_count": count("rejected"), "flagged_count": count("flagged"), "reversal_count": count("reversal", "cancelled"),
               "deleted_count": count("deleted")}
    return report("Exception Report", start, end, summary, exceptions=[{k: v for k, v in h.items() if k != "_entry"} for h in hits],
                  by_rule=grouped(hits, "rule"), by_kind=grouped(hits, "kind"), by_site=grouped(hits, "site"),
                  basis=("Entries dated in the period (the same entries the Checking screen covers + Roznamcha). One row per rule hit — an entry can "
                         f"appear under two rules; value counts each entry once. Late = made more than {LATE_DAYS} days after its date. Possible "
                         "duplicate = same entry type, party, amount and date. Biggest 5% = the top 5% by value within each entry type that has "
                         f"{TOP_MIN}+ entries. Reversal rows and the entries they cancel are listed separately. Deleted = removed from the app "
                         "(from the change history)."))
