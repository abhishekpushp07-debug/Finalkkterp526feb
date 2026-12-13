"""O51 Approval Workflow: everything waiting for someone's decision on the cutoff day, oldest first.

Checking (unchecked / flagged / rejected back), challans still to be billed, site transfers mid-way, pending stock counts /
old stock transfers, draft openings and new users waiting for access."""
import asyncio

from control_sources import PENDING, control_rows, days, ist, names, pending_at, site_ids_of, today_ist
from financial_report_common import complete, report, scoped
from rejected_rule import counting
from register_reports import challan_rows
from supplier_settlement import money

STEPS = {  # stage -> (step, who decides)
    "checking": ("Check the entry", "Checker"),
    "senior_review": ("2nd opinion of a first reject or flag", "Another checker (not the maker, not the first checker)"),
    "correction": ("Correct and send again (rejected after 2nd opinion)", "Entry operator"),
    "billing": ("Make the bill for this challan", "Purchase / accounts"),
    "transfer_approval": ("Approve the site transfer", "Owner / approver"),
    "transfer_dispatch": ("Dispatch from the source site", "Source site"),
    "transfer_receipt": ("Receive at the destination site", "Destination site"),
    "transfer_close": ("Close the received transfer", "Accounts"),
    "stock_count": ("Approve the stock count", "Owner / store head"),
    "stock_transfer": ("Approve the stock transfer", "Owner / store head"),
    "opening": ("Verify and post the opening balance", "Owner / accounts"),
    "new_user": ("Approve the new user and give access", "Owner"),
}
TRANSFER_STAGE = {"requested": "transfer_approval", "approved": "transfer_dispatch", "dispatched": "transfer_receipt",
                  "in_transit": "transfer_receipt", "partially_received": "transfer_receipt", "received": "transfer_close"}
# Every entry type of the Checking screen (its own list + the Step-4 types the person may check)
CHECKABLE = {"challans", "bills", "payments", "expenses", "govt_receipts", "staff_advances", "salary_slips"}


def row(stage, ref, party, site, day, end, amount, source_type=None, source_id=None, since=None, entry=None):
    step, who = STEPS[stage]
    return {"stage": stage.replace("_", " "), "step": step, "decider": who, "ref": ref or "", "party": party or "", "site": site or "",
            "date": day, "waiting_days": max(0, days(since or day, end) or 0), "amount": money(amount or 0),
            "source_type": source_type, "source_id": source_id, **({"source_entry_id": entry} if entry else {})}


async def checking_items(user, end, site_ids, rows=None):
    """rows: the caller's own (already asked) control_rows(user, None, None, site_ids), so the same list is not read twice."""
    import checking_types
    out, checkable = [], CHECKABLE | set(checking_types.allowed(user))
    for r in await (rows if rows is not None else control_rows(user, None, None, site_ids)):
        if r["checked_status"] == "rejected" and (r["checked_on"] or "") <= end and r["reversal"] != "cancelled":  # cancelled later = already corrected
            stage = "correction"
        elif pending_at(r, end):
            stage = "senior_review" if r["checked_status"] == "flagged" else "checking"
        else:
            continue
        since = r["checked_on"] if stage == "correction" else r["entered_on"]
        out.append(row(stage, f"{r['kind']} {r['ref']}".strip(), r["party"], r["site"], r["date"], end, r["amount"], r["source_type"], r["source_id"], since, r["source_entry_id"]))
        if stage != "correction" and r["checked_status"] in PENDING and r["module"] in checkable and not (r["module"] == "roznamcha_expenses" and r["party_id"]):   # a party wallet spend: its Payment
            # owner plan 13: Check straight from this report (the maker's own entry is marked, never checkable by him)
            out[-1].update(check_module=r["module"], check_id=r["entry_id"], check_label=r["kind"], check_mine=user["id"] in (r.get("_makers") or ()),
                           check_first_mine=bool(r.get("_first")) and r.get("_first") == user["id"])
    return out


async def transfer_items(user, end, site_ids):
    cid, ids = user["company_id"], site_ids_of(user, site_ids)
    scope = {"source_site_id": {"$in": ids}, "destination_site_id": {"$in": ids}} if ids else {}
    transfers = await complete("site_transfers_v2", counting({"company_id": cid, **scope, "status": {"$in": list(TRANSFER_STAGE)}, "transfer_date": {"$lte": end}}))
    olds = await complete("stock_transfers", {"company_id": cid, "status": "pending", "transfer_date": {"$lte": end},
                                              **({"from_site_id": {"$in": ids}, "to_site_id": {"$in": ids}} if ids else {})})
    out = [row(TRANSFER_STAGE[t["status"]], t.get("transfer_no"), f"{t.get('source_site_name') or ''} → {t.get('destination_site_name') or ''}",
               t.get("destination_site_name") if TRANSFER_STAGE[t["status"]] == "transfer_receipt" else t.get("source_site_name"),
               t.get("transfer_date"), end, t.get("total_amount"), "transfer", t["id"]) for t in transfers]
    out += [row("stock_transfer", t.get("transfer_no"), f"{t.get('from_site_name') or ''} → {t.get('to_site_name') or ''}", t.get("from_site_name"),
                t.get("transfer_date"), end, 0) for t in olds]
    return out


async def master_items(user, end, site_ids):
    cid, scope = user["company_id"], scoped(user, site_ids)
    counts, openings = await asyncio.gather(
        complete("stock_counts", counting({**scope, "status": "pending", "count_date": {"$lte": end}})),
        complete("opening_balances", counting({**scope, "status": "draft"})))
    sites = await names(cid, "sites", [d.get("site_id") for d in counts + openings])
    out = [row("stock_count", c.get("count_no"), f"{c.get('total_items') or 0} items · {c.get('items_with_variance') or 0} differ",
               sites.get(c.get("site_id")), c.get("count_date"), end, c.get("total_variance_value")) for c in counts]
    out += [row("opening", o.get("reference") or o.get("kind", "").replace("_", " "), o.get("entity_name"), sites.get(o.get("site_id")) or "Company",
                o.get("effective_date"), end, o.get("amount"), "opening", o["id"], ist(o.get("created_at"))) for o in openings]
    if "site_id" not in scope:  # new users have no site yet: only company-wide readers see them
        users = await complete("users", {"company_id": cid, "status": "pending"}, projection={"_id": 0, "name": 1, "phone": 1, "created_at": 1})
        out += [row("new_user", u.get("phone"), u.get("name"), "—", ist(u.get("created_at")), end, 0) for u in users]
    return out


async def approval_workflow(user, end=None, site_ids=None, rows=None):
    end = end or today_ist()
    parts = await asyncio.gather(checking_items(user, end, site_ids, rows), transfer_items(user, end, site_ids), master_items(user, end, site_ids),
                                 challan_rows(user, None, end, site_ids))
    _, challans = parts[3]
    rows = parts[0] + parts[1] + parts[2] + [row("billing", " · ".join(x for x in (f"Challan {c['challan_no'] or ''}".strip(), c["company_challan_no"] and f"Company No {c['company_challan_no']}") if x), c["party"], c["site"], c["date"], end,
                                                 c["remaining_amount"], "challan", c["source_id"]) for c in challans if c["billing"] != "billed" and not c["_held"]]
    rows.sort(key=lambda r: (-r["waiting_days"], r["date"] or ""))
    stages = {}
    for r in rows:
        g = stages.setdefault(r["stage"], {"stage": r["stage"], "step": r["step"], "decider": r["decider"], "count": 0, "amount": 0.0, "oldest_days": 0})
        g["count"] += 1
        g["amount"] = money(g["amount"] + r["amount"])
        g["oldest_days"] = max(g["oldest_days"], r["waiting_days"])
    count = lambda *s: sum(r["stage"] in s for r in rows)  # noqa: E731
    summary = {"waiting_count": len(rows), "oldest_days": max((r["waiting_days"] for r in rows), default=0),
               "over_7_count": sum(r["waiting_days"] > 7 for r in rows), "checking_count": count("checking"), "flagged_count": count("senior review"),
               "rejected_count": count("correction"), "billing_count": count("billing"),
               "to_bill_amount": money(sum(r["amount"] for r in rows if r["stage"] == "billing")),
               "transfer_count": count("transfer approval", "transfer dispatch", "transfer receipt", "transfer close", "stock transfer"),
               "stock_count_count": count("stock count"), "opening_count": count("opening"), "new_user_count": count("new user")}
    return report("Approval Workflow", None, end, summary, by_stage=sorted(stages.values(), key=lambda g: -g["oldest_days"]), waiting=rows,
                  basis=(f"Everything waiting for a decision on {end}, oldest first. Checking = entries not yet looked at; 2nd opinion = "
                         "a first checker rejected or flagged it and another checker decides; correction = rejected after the 2nd opinion, back "
                         "with the operator (waiting since the rejection). Billing = challan "
                         "value still to be invoiced. Transfers wait at the step they are on. Waiting days = days since it reached that step."))
