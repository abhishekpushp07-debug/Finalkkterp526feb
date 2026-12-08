"""Batch15 checking reports: Q05 Supplier Unchecked List, O50 Checking Status, L08 Checking Summary, O55 Document Aging.
All read control_sources.control_rows (Checking-screen entries + Roznamcha)."""
from collections import defaultdict

from control_sources import PENDING, by, control_rows, days, ist, pending_at, public, status_counts, today_ist
from financial_report_common import complete, report
from supplier_settlement import money

COVERS = ("Entries covered: challans (a challan that became a bill is checked on its bill), bills, payments, other expenses, govt receipts, "
          "staff advances, salary slips, Roznamcha, and (from the day they were switched on) P2, salary payments, loan drawdowns / repayments / rate changes, "
          "FD, BG, other income, site transfers, stock entries, wallet top-ups / transfers and opening balances — the same entries the Checking screen shows. ")
STATES = ("Checked = passed by the checker; 2nd opinion = a first checker rejected or flagged it, another checker decides; "
          "rejected = rejected after the 2nd opinion, back with the operator; unchecked = not looked at yet. ")
BUCKETS = ((7, "0–7 days"), (15, "8–15 days"), (30, "16–30 days"), (60, "31–60 days"), (90, "61–90 days"), (None, "90+ days"))


def bucket(age):
    return next(name for limit, name in BUCKETS if limit is None or (age or 0) <= limit)


def tiles(rows):
    c = status_counts(rows)
    return {"total_amount": c["amount"], "entry_count": c["count"], "checked_count": c["checked"], "unchecked_count": c["unchecked"],
            "flagged_count": c["flagged"], "rejected_count": c["rejected"], "checked_pct": c["checked_pct"], "checked_amount": c["checked_amount"],
            "pending_amount": c["pending_amount"], "module_count": len({r["module"] for r in rows}), "site_count": len({r["site_id"] for r in rows})}


async def supplier_unchecked(user, start=None, end=None, site_ids=None, supplier_ids=None):
    """Q05: supplier / contractor challans, bills and payments not yet passed by the checker."""
    from deps import get_payable_party_types
    end = end or today_ist()
    rows = await control_rows(user, start, end, site_ids, modules=("challans", "bills", "payments"))
    types = set(await get_payable_party_types(user["company_id"])) - {"government", "bank"}
    parties = {p["id"]: p.get("party_type") for p in await complete("parties", {"company_id": user["company_id"]}, limit=100000,
                                                                        projection={"_id": 0, "id": 1, "party_type": 1})}
    wanted = set(supplier_ids or [])
    internal = {"site_transfer_bill", "site_to_site"}
    rows = [r for r in rows if r["checked_status"] != "checked" and parties.get(r["party_id"]) in types and r["bill_type"] not in internal
            and r["party_type"] != "internal" and (not wanted or r["party_id"] in wanted)]
    for r in rows:
        r["age_days"] = days(r["entered_on"], end)
    oldest = lambda g: {"oldest_days": max((r["age_days"] or 0) for r in g)}  # noqa: E731
    summary = {**tiles(rows), "supplier_count": len({r["party_id"] for r in rows}), "oldest_days": max((r["age_days"] or 0 for r in rows), default=0),
               **{f"{m}_count": sum(r["module"] == m for r in rows) for m in ("challans", "bills", "payments")}}
    return report("Supplier Unchecked List", start, end, summary, entries=public(list(reversed(rows))),
                  by_supplier=by(rows, "party_id", "party", oldest), by_kind=by(rows, "kind", extra=oldest), by_site=by(rows, "site_id", "site", oldest),
                  basis=("Supplier, labour-contractor and subcontractor challans, bills and payments that the checker has NOT passed yet "
                         "(unchecked, waiting for the 2nd opinion, or rejected back to the operator). A challan that became a bill is checked on "
                         "the bill. Internal site-transfer documents are excluded. Age = days since the entry was made in the app."))


async def checker_rows(user, rows, start, end):
    """Who checked what: checked / rejected / flagged per checker + time spent (from the checking log)."""
    from control_sources import utc_window
    ids = {r["entry_id"]: r for r in rows}
    lo, hi = utc_window(start, end)
    logs = await complete("verification_audit", {"company_id": user["company_id"], "entity_id": {"$in": list(ids)},
                                                 "created_at": {"$lt": hi, **({"$gte": lo} if lo else {})}}, limit=100000)
    people = defaultdict(lambda: {"checked": 0, "rejected": 0, "flagged": 0, "seconds": [], "blocked": 0, "last": ""})
    recent = []
    for log in logs:
        p = people[log.get("operator_name") or "Unknown"]
        if log.get("result") == "blocked":
            p["blocked"] += 1
            continue
        action = {"checked": "checked", "rejected": "rejected", "flag": "flagged"}.get(log.get("action"))
        if not action:
            continue
        p[action] += 1
        p["last"] = max(p["last"], log.get("created_at") or "")
        if log.get("time_spent_seconds") is not None:
            p["seconds"].append(log["time_spent_seconds"])
        row = ids[log["entity_id"]]
        recent.append({"when": ist(log.get("created_at"), True), "checker": log.get("operator_name") or "", "kind": row["kind"], "ref": row["ref"],
                       "party": row["party"], "site": row["site"], "amount": row["amount"], "result": action,
                       "seconds": log.get("time_spent_seconds"), "comment": log.get("comment") or "", "source_type": row["source_type"], "source_id": row["source_id"]})
    logged = {log["entity_id"] for log in logs}
    for r in rows:  # Roznamcha checked on its old screen (no checking log): counted from the entry; one checked in Checking has its log above
        if r["module"] == "roznamcha_expenses" and r["entry_id"] not in logged and r["checked_status"] in ("checked", "rejected") and r["checked_by"] and (not start or (r["checked_on"] or "") >= start) and (r["checked_on"] or "") <= end:
            people[r["checked_by"]][r["checked_status"]] += 1
    out = [{"checker": k, "checked": v["checked"], "rejected": v["rejected"], "flagged": v["flagged"], "decisions": v["checked"] + v["rejected"] + v["flagged"],
            "avg_seconds": round(sum(v["seconds"]) / len(v["seconds"]), 1) if v["seconds"] else None, "blocked": v["blocked"], "last_check": ist(v["last"], True) or ""}
           for k, v in people.items()]
    spent = [s for v in people.values() for s in v["seconds"]]
    return sorted(out, key=lambda r: -r["decisions"]), sorted(recent, key=lambda r: r["when"], reverse=True), (round(sum(spent) / len(spent), 1) if spent else None)


def monthly(rows):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["date"] or "")[:7]].append(r)
    return [{"month": m, **status_counts(g)} for m, g in sorted(groups.items())]


async def checking_status(user, start=None, end=None, site_ids=None):
    """O50: checking position of every entry dated inside the period."""
    end = end or today_ist()
    rows = await control_rows(user, start, end, site_ids)
    checkers, recent, avg = await checker_rows(user, rows, start, end)
    summary = {**tiles(rows), "checker_count": len(checkers), "blocked_count": sum(c["blocked"] for c in checkers), "avg_check_seconds": avg}
    return report("Checking Status", start, end, summary, by_module=by(rows, "kind"), by_site=by(rows, "site_id", "site"), by_checker=checkers,
                  by_month=monthly(rows), recent_checks=recent[:500],
                  basis=(COVERS + STATES + "Entries are taken by their own date inside the period. Time spent comes from the checking log "
                         "(30-second minimum review); 'blocked' = a pass tried before 30 seconds."))


async def checking_summary(user, end=None, site_ids=None):
    """L08: all recorded entries up to the date, module by module."""
    end = end or today_ist()
    rows = await control_rows(user, None, end, site_ids)
    return report("Checking Summary", None, end, tiles(rows), by_module=by(rows, "kind"), by_site=by(rows, "site_id", "site"),
                  basis=COVERS + STATES + "All recorded history up to the date.")


async def document_aging(user, end=None, site_ids=None):
    """O55: entries waiting for the checker on the cutoff, by how long they have waited."""
    end = end or today_ist()
    rows = [r for r in await control_rows(user, None, None, site_ids) if pending_at(r, end)]
    for r in rows:
        r["age_days"] = days(r["entered_on"] or r["date"], end) or 0
        r["bucket"] = bucket(r["age_days"])
        r["waiting"] = r["checked_status"] if r["checked_status"] in PENDING else "unchecked"

    def spread(g):
        return {**{f"b{i}": sum(r["bucket"] == name for r in g) for i, (_, name) in enumerate(BUCKETS)},
                "oldest_days": max(r["age_days"] for r in g), "avg_days": round(sum(r["age_days"] for r in g) / len(g), 1)}
    old = [r for r in rows if r["age_days"] > 30]
    summary = {"pending_amount": money(sum(r["amount"] for r in rows)), "pending_count": len(rows),
               "flagged_count": sum(r["waiting"] == "flagged" for r in rows), "over_30_count": len(old), "over_30_amount": money(sum(r["amount"] for r in old)),
               "over_90_count": sum(r["age_days"] > 90 for r in rows), "oldest_days": max((r["age_days"] for r in rows), default=0),
               "avg_days": round(sum(r["age_days"] for r in rows) / len(rows), 1) if rows else 0}
    buckets = [{"bucket": name, "count": sum(r["bucket"] == name for r in rows), "amount": money(sum(r["amount"] for r in rows if r["bucket"] == name))}
               for _, name in BUCKETS]
    return report("Document Aging", None, end, summary, buckets=buckets, by_module=[{"kind": k["kind"], "count": k["count"], "amount": k["amount"], **spread([r for r in rows if r["kind"] == k["kind"]])} for k in by(rows, "kind")],
                  by_site=[{"site": k["site"], "count": k["count"], "amount": k["amount"], **spread([r for r in rows if r["site_id"] == k["site_id"]])} for k in by(rows, "site_id", "site")],
                  pending=public(sorted(rows, key=lambda r: (-r["age_days"], r["date"] or ""))),
                  basis=(COVERS + f"Waiting on {end} = entered by then and not yet passed or rejected by then (unchecked or flagged). "
                         "Age = days since the entry was made in the app (the day it reached the checker). Rejected entries are back with "
                         "the operator — see Approval Workflow."))
