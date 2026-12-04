"""O54 Data Quality and O57 Compliance Checklist: what is missing / wrong in the masters and entries, and the tax / control
duties that need action. Every count has its rows, so each problem can be opened and fixed."""
import asyncio
from collections import defaultdict
from datetime import datetime, timezone

from control_sources import control_rows, days, ist, pending_at, site_ids_of, today_ist
from financial_report_common import complete, report, scoped
from party_control_reports import TRADE, human, parties_in_scope, tax_ids
from supplier_settlement import external_bill_query, money
from rejected_rule import counting

SEVERITY = {"high": 0, "medium": 1, "low": 2}


def check(name, severity, rows, fix):
    return {"check": name, "severity": severity, "count": len(rows), "fix": fix, "_rows": rows}


def item(what, detail, source_type=None, source_id=None, amount=None, row=None):
    """row = the control row behind the item; Roznamcha items also carry the entry id + date so the ledger can point at it."""
    focus = {"source_entry_id": row["source_entry_id"], "source_date": row["date"]} if row and row.get("source_entry_id") else {}
    return {"what": what, "detail": detail, "amount": amount, "source_type": source_type, "source_id": source_id, **focus}


def party_checks(parties):
    t = {p["id"]: tax_ids(p) for p in parties}
    label = lambda p: f"{p.get('name') or ''} ({human(p.get('party_type'))})"  # noqa: E731
    names = defaultdict(list)
    for p in parties:
        names[((p.get("name") or "").strip().casefold(), p.get("party_type"))].append(p)
    return [
        check("Party GSTIN in wrong format", "high", [item(label(p), t[p["id"]]["gstin"]) for p in parties if t[p["id"]]["gstin_status"] == "invalid"],
              "Correct the GSTIN in Parties (15 characters, e.g. 22AAAAA0000A1Z5)"),
        check("Party PAN in wrong format", "high", [item(label(p), t[p["id"]]["pan"]) for p in parties if t[p["id"]]["pan_status"] == "invalid"],
              "Correct the PAN in Parties (10 characters, e.g. AAAAA0000A)"),
        check("GSTIN and PAN do not match", "high", [item(label(p), f"GSTIN {t[p['id']]['gstin']} · PAN {t[p['id']]['pan']}") for p in parties if t[p["id"]]["pan_match"] == "mismatch"],
              "PAN must equal characters 3–12 of the GSTIN"),
        check("Same party name entered twice", "medium", [item(label(g[0]), f"{len(g)} parties with this name and type") for g in names.values() if len(g) > 1 and g[0].get("name")],
              "Merge or rename the duplicate parties"),
        check("Supplier / contractor without GSTIN", "medium", [item(label(p), "GSTIN not given") for p in parties if (p.get("party_type") in TRADE) and t[p["id"]]["gstin_status"] == "missing"],
              "Add the GSTIN (or confirm the party is not GST registered)"),
        check("Party without PAN", "medium", [item(label(p), "PAN not given") for p in parties if t[p["id"]]["pan_status"] == "missing"],
              "Add the PAN — needed for TDS"),
        check("Party without phone number", "low", [item(label(p), "Phone not given") for p in parties if not p.get("phone") and p.get("party_type") not in ("government", "bank")],
              "Add a phone number"),
    ]


def entry_checks(rows, today):
    normal = [r for r in rows if not r["reversal"]]
    ref = lambda r: f"{r['kind']} {r['ref']}".strip()  # noqa: E731
    return [
        check("Bill / challan with zero or minus value", "high", [item(ref(r), f"{r['party']} · {r['date']}", r["source_type"], r["source_id"], r["amount"], r)
                                                                for r in normal if r["module"] in ("bills", "challans") and r["amount"] <= 0], "Open the entry and correct its lines / value"),
        check("Entry without a party", "high", [item(ref(r), f"{r['site']} · {r['date']}", r["source_type"], r["source_id"], r["amount"], r)
                                               for r in normal if r["module"] in ("bills", "challans") and not r["party_id"]], "Open the entry and choose the party"),
        check("Entry without a site", "high", [item(ref(r), f"{r['party']} · {r['date']}", r["source_type"], r["source_id"], r["amount"], r)
                                              for r in rows if not r["site_id"] and r["module"] != "salary_slips"], "Open the entry and choose the site"),
        check("Entry dated in the future", "medium", [item(ref(r), f"Dated {r['date']} (today {today})", r["source_type"], r["source_id"], r["amount"], r)
                                                     for r in rows if (r["date"] or "") > today], "Check the date — it is after today"),
    ]


async def item_checks(user):
    items = await complete("items", {"company_id": user["company_id"], "status": {"$ne": "inactive"}}, projection={"_id": 0, "name": 1, "unit": 1, "hsn_code": 1})
    return [check("Item without a unit", "medium", [item(i.get("name") or "", "Unit not set") for i in items if not i.get("unit")], "Set the unit in Items"),
            check("Item without HSN code", "low", [item(i.get("name") or "", "HSN not set") for i in items if not i.get("hsn_code")], "Add the HSN code — needed on GST bills")]


def flatten(checks):
    out = []
    for c in sorted(checks, key=lambda c: (SEVERITY[c["severity"]], -c["count"])):
        out += [{"check": c["check"], "severity": c["severity"], **r} for r in c["_rows"]]
    return out


def table(checks):
    return [{"check": c["check"], "severity": c["severity"], "count": c["count"], "result": "ok" if not c["count"] else "attention", "fix": c["fix"]}
            for c in sorted(checks, key=lambda c: (c["count"] == 0, SEVERITY[c["severity"]], -c["count"]))]


async def data_quality(user, end=None, site_ids=None):
    today = today_ist()
    end = end or today
    parties, rows, items = await asyncio.gather(parties_in_scope(user, site_ids), control_rows(user, None, None, site_ids), item_checks(user))
    checks = party_checks(parties) + entry_checks([r for r in rows if (r["entered_on"] or "") <= end], today) + items
    bad = [c for c in checks if c["count"]]
    summary = {"issue_count": sum(c["count"] for c in checks), "check_count": len(checks), "clean_count": len(checks) - len(bad),
               **{f"{s}_count": sum(c["count"] for c in checks if c["severity"] == s) for s in SEVERITY},
               "party_count": len(parties), "entry_count": len(rows)}
    return report("Data Quality", None, end, summary, checks=table(checks), problems=flatten(checks),
                  basis=("Masters (parties, items) and every entry the Checking screen covers + Roznamcha, as recorded by the date. High = can "
                         "make a figure or a tax return wrong; medium = needed for compliance; low = good to have. GSTIN / PAN are format checks "
                         "only. Site users see the parties and entries of their sites; items are company masters."))


async def last_backup(user):
    docs = await complete("backup_records", {"company_id": user["company_id"], "status": "ready"}, projection={"_id": 0, "created_at": 1})
    latest = max((d["created_at"] for d in docs), default=None)
    if not latest:
        return None, None
    hours = (datetime.now(timezone.utc) - datetime.fromisoformat(latest.replace("Z", "+00:00"))).total_seconds() / 3600
    return ist(latest, True), round(hours, 1)


def line(name, status, count, amount, detail, rows=()):
    return {"check": name, "result": status, "count": count, "amount": money(amount) if amount is not None else None, "detail": detail, "_rows": list(rows)}


async def compliance_checklist(user, start=None, end=None, site_ids=None):
    from supplier_reports import supplier_report
    end = end or today_ist()
    scope, company_wide = scoped(user, site_ids), not site_ids_of(user, site_ids)
    bounds = {"$lte": end, **({"$gte": start} if start else {})}
    parties, rows, suppliers, receipts, bills, pays, users, backup = await asyncio.gather(
        parties_in_scope(user, site_ids), control_rows(user, None, None, site_ids), supplier_report(user, start, end, site_ids),
        complete("govt_receipts", counting({**scope, "receipt_date": bounds}), projection={"_id": 0, "tds_deduction": 1, "gst_deduction": 1}),
        complete("bills", {**scope, "bill_date": bounds, **external_bill_query()},
                 projection={"_id": 0, "id": 1, "bill_no": 1, "party_id": 1, "gst_amount": 1, "tax_amount": 1, "bill_date": 1}, limit=100000),
        complete("payments", counting({**scope, "payment_date": bounds}), projection={"_id": 0, "party_id": 1, "amount": 1}, limit=100000),
        complete("users", {"company_id": user["company_id"], "status": "pending"}, projection={"_id": 0, "name": 1}) if company_wide else asyncio.sleep(0, []),
        last_backup(user) if company_wide else asyncio.sleep(0, (None, None)))
    tax = {p["id"]: tax_ids(p) for p in parties}
    names = {p["id"]: p.get("name") or "" for p in parties}
    gst_of = lambda b: money((b.get("gst_amount") or 0) or (b.get("tax_amount") or 0))  # noqa: E731
    risky = [b for b in bills if gst_of(b) > 0 and tax.get(b.get("party_id"), {}).get("gstin_status") != "valid"]
    paid = defaultdict(float)
    for p in pays:
        paid[p.get("party_id")] += p.get("amount") or 0
    no_pan = [(pid, v) for pid, v in paid.items() if pid in tax and tax[pid]["needs_pan"] and tax[pid]["pan_status"] != "valid" and money(v) > 0]
    tds_due = money(sum(r.get("tax_due") or 0 for r in suppliers["table"]))
    stale = [r for r in rows if pending_at(r, end) and (days(r["entered_on"], end) or 0) > 30]
    rejected = [r for r in rows if r["checked_status"] == "rejected"]
    bad_ids = [p for p in parties if tax[p["id"]]["gstin_status"] == "invalid" or tax[p["id"]]["pan_status"] == "invalid" or tax[p["id"]]["pan_match"] == "mismatch"]
    tds = money(sum(r.get("tds_deduction") or 0 for r in receipts))
    gst_tds = money(sum(r.get("gst_deduction") or 0 for r in receipts))
    ref = lambda r: f"{r['kind']} {r['ref']}".strip()  # noqa: E731
    lines = [
        line("GST bills from parties without a valid GSTIN", "attention" if risky else "ok", len(risky), sum(gst_of(b) for b in risky),
             "Input GST credit may be lost — get the party's GSTIN", [item(f"Bill {b.get('bill_no') or ''}", names.get(b.get("party_id"), ""), "bill", b["id"], gst_of(b)) for b in risky]),
        line("Individual TDS deducted from parties, still to deposit", "attention" if tds_due > 0 else "ok", sum(1 for r in suppliers["table"] if (r.get("tax_due") or 0) > 0), tds_due,
             "Deposit by the 7th of next month (Section 194C)", [item(r["supplier"], r.get("site") or "", amount=money(r["tax_due"])) for r in suppliers["table"] if (r.get("tax_due") or 0) > 0]),
        line("Parties paid without a valid PAN", "attention" if no_pan else "ok", len(no_pan), sum(v for _, v in no_pan),
             "Individual TDS at a higher rate applies without PAN — collect the PAN", [item(names.get(pid, ""), "PAN " + tax[pid]["pan_status"], amount=money(v)) for pid, v in no_pan]),
        line("Party GSTIN / PAN in wrong format or not matching", "attention" if bad_ids else "ok", len(bad_ids), None, "Correct in Parties (see Data Quality)",
             [item(names[p["id"]], f"GSTIN {tax[p['id']]['gstin_status']} · PAN {tax[p['id']]['pan_status']} · {tax[p['id']]['pan_match']}") for p in bad_ids]),
        line("Govt TDS deducted on our receipts (claim in income tax)", "info", sum(1 for r in receipts if r.get("tds_deduction")), tds, "Match with Form 26AS before filing"),
        line("GST TDS deducted by govt on receipts (claim in GST)", "info", sum(1 for r in receipts if r.get("gst_deduction")), gst_tds, "Match with GSTR-2X before filing"),
        line("Entries waiting for checking for over 30 days", "attention" if stale else "ok", len(stale), sum(r["amount"] for r in stale), "Ask the checker to clear the oldest first",
             [item(ref(r), f"{r['party']} · {r['site']} · entered {r['entered_on']}", r["source_type"], r["source_id"], r["amount"], r) for r in stale]),
        line("Rejected entries not corrected yet", "attention" if rejected else "ok", len(rejected), sum(r["amount"] for r in rejected), "Operator must correct and send again",
             [item(ref(r), f"{r['party']} · {r['site']} · rejected {r['checked_on'] or ''}", r["source_type"], r["source_id"], r["amount"], r) for r in rejected]),
    ]
    if company_wide:
        when, hours = backup
        lines.append(line("New users waiting for access", "attention" if users else "ok", len(users), None, "Approve or reject in Users", [item(u["name"], "Waiting") for u in users]))
        lines.append(line("Company backup in the last 26 hours", "not recorded" if hours is None else "ok" if hours <= 26 else "attention", 1 if hours is not None else 0, None,
                          f"Last backup {when} ({hours} h ago)" if hours is not None else "No backup found — open Settings › Backups"))
    attention = [r for r in lines if r["result"] == "attention"]
    summary = {"check_count": len(lines), "ok_count": sum(r["result"] == "ok" for r in lines), "attention_count": len(attention),
               "info_count": sum(r["result"] == "info" for r in lines), "gst_at_risk_amount": lines[0]["amount"], "tds_to_deposit_amount": tds_due,
               "govt_tds_amount": tds, "govt_gst_tds_amount": gst_tds}
    details = [{"check": r["check"], **x} for r in attention for x in r["_rows"]]
    return report("Compliance Checklist", start, end, summary, checklist=[{k: v for k, v in r.items() if k != "_rows"} for r in lines], details=details,
                  basis=("GST / TDS duties and internal controls for the period (bills, payments, govt receipts dated in it); TDS to deposit and "
                         "checking position are on the end date. GSTIN / PAN are format checks only, not a portal verification or a filing "
                         "certificate. Backup and new-user checks show only to company-wide users."))

