"""Batch15 party controls: V43 Credit Analysis, V44 New Parties, V45 Inactive Parties (1800 days), V47 Party Compliance Status.
Party master is read through the scoped report reader (site users see only parties used on their sites)."""
import asyncio
import re
from collections import defaultdict
from datetime import date, timedelta

from access_control.salary_scope import salary_scope
from control_sources import days, ist, today_ist, utc_window
from deps import db as raw_db
from financial_report_common import reader, report, requested_sites, scoped
from supplier_settlement import external_bill_query, money
from rejected_rule import counted

BILL_GST = {"$cond": [{"$gt": [{"$ifNull": ["$gst_amount", 0]}, 0]}, "$gst_amount", {"$ifNull": ["$tax_amount", 0]}]}

INACTIVE_DAYS = 1800
GSTIN = re.compile(r"^[0-3][0-9][A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$")
PAN = re.compile(r"^[A-Z]{5}[0-9]{4}[A-Z]$")
TRADE = {"supplier", "subcontractor", "labour_contractor"}
NO_TAX_ID = {"government", "bank", "staff", "internal"}
ACTIVITY = (("bills", "party_id", "bill_date", "Bill"), ("payments", "party_id", "payment_date", "Payment"), ("challans", "party_id", "challan_date", "Challan"),
            ("expenses", "party_id", "expense_date", "Other expense"), ("roznamcha_expenses", "party_id", "expense_date", "Roznamcha"),
            ("staff_advances", "staff_party_id", "advance_date", "Staff advance"), ("salary_slips", "party_id", "salary_date", "Salary slip"))
PROJECTION = {"_id": 0, "id": 1, "name": 1, "party_type": 1, "phone": 1, "gstin": 1, "pan": 1, "bank_account_no": 1, "status": 1, "created_at": 1, "created_by": 1}


async def parties_in_scope(user, site_ids=None, query=None):
    return await reader(user, site_ids).parties.find({"company_id": user["company_id"], **(query or {})}, PROJECTION).to_list(None)


async def activity(user, site_ids=None, end=None):
    """party -> first / last entry date, last entry type and entry count (every source the party appears on, in scope)."""
    end = end or today_ist()

    async def one(coll, key, field, label):
        scope = {"company_id": user["company_id"], **salary_scope(user, requested_sites(site_ids))} if coll == "salary_slips" else scoped(user, site_ids)
        pipe = [{"$match": {**scope, key: {"$nin": [None, ""]}, field: {"$lte": end}, "is_deleted": {"$ne": True}}},
                {"$group": {"_id": f"${key}", "first": {"$min": f"${field}"}, "last": {"$max": f"${field}"}, "n": {"$sum": 1}}}]
        return label, await raw_db[coll].aggregate(pipe, maxTimeMS=30000).to_list(None)
    out = {}
    for label, groups in await asyncio.gather(*(one(*a) for a in ACTIVITY)):
        for g in groups:
            o = out.setdefault(g["_id"], {"first": g["first"], "last": g["last"], "last_kind": label, "count": 0})
            o["count"] += g["n"]
            o["first"] = min(o["first"], g["first"])
            if g["last"] > o["last"]:
                o["last"], o["last_kind"] = g["last"], label
    return out


def tax_ids(p):
    gstin, pan, ptype = (p.get("gstin") or "").strip().upper(), (p.get("pan") or "").strip().upper(), p.get("party_type") or ""
    needs_gst, needs_pan = ptype in TRADE or ptype not in NO_TAX_ID | {"lender"}, ptype not in NO_TAX_ID
    g = "valid" if GSTIN.match(gstin) else "invalid" if gstin else "missing" if needs_gst else "not needed"
    pn = "valid" if PAN.match(pan) else "invalid" if pan else "missing" if needs_pan else "not needed"
    match = "match" if g == "valid" and pn == "valid" and gstin[2:12] == pan else "mismatch" if g == "valid" and pn == "valid" else "—"
    return {"gstin": gstin, "gstin_status": g, "pan": pan, "pan_status": pn, "pan_match": match, "needs_gst": needs_gst, "needs_pan": needs_pan}


def human(t):
    return (t or "other").replace("_", " ").capitalize()


async def positions(user, end, site_ids):
    from liability_reports import FAMILY_LABELS, balance_report
    data = await balance_report(user, None, end, site_ids)
    return data, FAMILY_LABELS


async def credit_analysis(user, end=None, site_ids=None):
    """V43: per counterparty, what we owe them and what they owe us (money out with them) on the cutoff."""
    end = end or today_ist()
    (data, labels), act, parties = await asyncio.gather(positions(user, end, site_ids), activity(user, site_ids, end), parties_in_scope(user, site_ids))
    ptype = {p["id"]: p.get("party_type") for p in parties}
    s = data["sections"]
    rows, families = {}, defaultdict(lambda: {"count": 0, "amount": 0.0})
    for side, items in (("we owe", s.get("payables", [])), ("they owe us", s.get("receivables", []))):
        for r in items:
            if not r.get("amount"):
                continue
            key = r.get("party_id") or r.get("name") or r["family"]
            row = rows.setdefault(key, {"party": r.get("name") or "", "type": human(ptype.get(r.get("party_id"))) if r.get("party_id") else "Government / other",
                                        "we_owe": 0.0, "retention_held": 0.0, "tds_held": 0.0, "they_owe": 0.0, "advance": 0.0, "_pid": r.get("party_id")})
            row["we_owe" if side == "we owe" else "they_owe"] += r["amount"]
            row["retention_held"] += r["amount"] if r["family"] == "supplier_retention" else 0
            row["tds_held"] += r["amount"] if r["family"] == "supplier_withholding" else 0
            row["advance"] += r["amount"] if r["family"] in ("supplier_unapplied_advance", "staff_advance") else 0
            f = families[(side, labels.get(r["family"], r["family"]))]
            f["count"] += 1
            f["amount"] += r["amount"]
    out = []
    for row in rows.values():
        last = act.get(row.pop("_pid"), {}).get("last")
        idle = days(last, end) if last else None
        row.update({k: money(row[k]) for k in ("we_owe", "retention_held", "tds_held", "they_owe", "advance")}, net=money(row["they_owe"] - row["we_owe"]),
                   last_activity=last or "Never", idle_days=idle,
                   risk="high" if row["they_owe"] > 0 and (idle is None or idle > 90) else "watch" if row["they_owe"] > 0 else "no exposure")
        out.append(row)
    out.sort(key=lambda r: (-r["they_owe"], -r["we_owe"]))
    exposed = [r for r in out if r["they_owe"] > 0]
    summary = {"they_owe_amount": money(sum(r["they_owe"] for r in out)), "we_owe_amount": money(sum(r["we_owe"] for r in out)),
               "net_amount": money(sum(r["net"] for r in out)), "advance_amount": money(sum(r["advance"] for r in out)),
               "deferred_amount": data["sections"].get("summary", {}).get("verified_deferred_claims") or money(sum(d.get("amount") or 0 for d in s.get("deferred_claims", []))),
               "exposed_party_count": len(exposed), "high_risk_count": sum(r["risk"] == "high" for r in out),
               "largest_exposure": max((r["they_owe"] for r in out), default=0.0), "party_count": len(out), "missing_history_count": len(s.get("missing_history", []))}
    fam = [{"side": k[0], "family": k[1], "count": v["count"], "amount": money(v["amount"])} for k, v in sorted(families.items(), key=lambda x: -x[1]["amount"])]
    return report("Credit Analysis", None, end, summary, parties=out, families=fam, deferred_claims=s.get("deferred_claims", []),
                  missing_history=s.get("missing_history", []),
                  basis=("Gross positions on the date from each party's own source (same as Native Outstanding Positions): 'we owe' = payable now, "
                         "retention held, TDS held, salary / loan due; 'they owe us' = advances not yet adjusted, overpaid salary, prepaid "
                         "interest, govt recoverables, P2 receivable. No netting across parties or sites. Risk: high = money with a party that "
                         "has had no entry for 90+ days; watch = any money with them. Deferred retention claims are not receivables yet."))


async def new_parties(user, start=None, end=None, site_ids=None):
    """V44: parties added in the period, and whether they are in use yet."""
    end = end or today_ist()
    lo, hi = utc_window(start, end)
    added = await parties_in_scope(user, site_ids, {"created_at": {"$lt": hi, **({"$gte": lo} if lo else {})}})
    act = await activity(user, site_ids)
    ids = [p["id"] for p in added]
    scope = scoped(user, site_ids)
    bills, pays = await asyncio.gather(
        raw_db.bills.aggregate([{"$match": {**scope, "party_id": {"$in": ids}, **external_bill_query()}},
                                {"$group": {"_id": "$party_id", "v": {"$sum": {"$ifNull": ["$grand_total", "$total_amount"]}}}}]).to_list(None),
        raw_db.payments.aggregate(counted([{"$match": {**scope, "party_id": {"$in": ids}}}, {"$group": {"_id": "$party_id", "v": {"$sum": "$amount"}}}])).to_list(None))
    billed, paid = {g["_id"]: money(g["v"] or 0) for g in bills}, {g["_id"]: money(g["v"] or 0) for g in pays}
    rows = []
    for p in sorted(added, key=lambda p: p.get("created_at") or "", reverse=True):
        a, t = act.get(p["id"], {}), tax_ids(p)
        rows.append({"party": p.get("name") or "", "type": human(p.get("party_type")), "phone": p.get("phone") or "", "gstin": t["gstin"], "pan": t["pan"],
                     "added_on": ist(p.get("created_at")), "first_entry": a.get("first") or "", "entries": a.get("count", 0),
                     "billed": billed.get(p["id"], 0.0), "paid": paid.get(p["id"], 0.0), "use": "in use" if a else "no entry yet"})
    types = defaultdict(list)
    for r in rows:
        types[r["type"]].append(r)
    summary = {"new_count": len(rows), "in_use_count": sum(r["use"] == "in use" for r in rows), "unused_count": sum(r["use"] != "in use" for r in rows),
               "gstin_count": sum(bool(r["gstin"]) for r in rows), "pan_count": sum(bool(r["pan"]) for r in rows),
               "billed_amount": money(sum(r["billed"] for r in rows)), "paid_amount": money(sum(r["paid"] for r in rows))}
    by_type = [{"type": k, "count": len(g), "in_use": sum(r["use"] == "in use" for r in g), "billed": money(sum(r["billed"] for r in g)),
                "paid": money(sum(r["paid"] for r in g))} for k, g in sorted(types.items(), key=lambda x: -len(x[1]))]
    return report("New Parties", start, end, summary, parties=rows, by_type=by_type,
                  basis=("Parties added to the master in the period (IST date of creation). First entry / entries = their bills, payments, challans, "
                         "expenses, Roznamcha, advances and salary slips in your scope; billed = external bills (invoice value), paid = net payments, "
                         "all history."))


async def inactive_parties(user, end=None, site_ids=None):
    """V45: parties with no entry for more than 1800 days on the cutoff (or never used), with any money still open."""
    end = end or today_ist()
    cutoff = (date.fromisoformat(end) - timedelta(days=INACTIVE_DAYS)).isoformat()
    parties, act, (data, _) = await asyncio.gather(parties_in_scope(user, site_ids), activity(user, site_ids, end), positions(user, end, site_ids))
    owe, owed = defaultdict(float), defaultdict(float)
    for r in data["sections"].get("payables", []):
        owe[r.get("party_id")] += r.get("amount") or 0
    for r in data["sections"].get("receivables", []):
        owed[r.get("party_id")] += r.get("amount") or 0
    rows, active = [], 0
    for p in parties:
        a = act.get(p["id"])
        if a and a["last"] > cutoff:
            active += 1
            continue
        open_money = bool(money(owe[p["id"]]) or money(owed[p["id"]]))
        rows.append({"party": p.get("name") or "", "type": human(p.get("party_type")), "phone": p.get("phone") or "",
                     "last_activity": a["last"] if a else "Never", "idle_days": days(a["last"], end) if a else None, "last_kind": a["last_kind"] if a else "",
                     "entries": a["count"] if a else 0, "added_on": ist(p.get("created_at")), "we_owe": money(owe[p["id"]]), "they_owe": money(owed[p["id"]]),
                     "state": ("inactive · money open" if open_money else "inactive") if a else ("never used · money open" if open_money else "never used"),
                     "master": p.get("status") or "active"})
    rows.sort(key=lambda r: (-(r["idle_days"] if r["idle_days"] is not None else 10 ** 6), r["party"]))
    summary = {"party_count": len(parties), "active_count": active, "inactive_count": sum(r["last_activity"] != "Never" for r in rows),
               "never_used_count": sum(r["last_activity"] == "Never" for r in rows), "open_money_count": sum("money open" in r["state"] for r in rows),
               "we_owe_amount": money(sum(r["we_owe"] for r in rows)), "they_owe_amount": money(sum(r["they_owe"] for r in rows)), "threshold_days": INACTIVE_DAYS}
    return report("Inactive Parties", None, end, summary, parties=rows,
                  basis=(f"Inactive = no bill, payment, challan, expense, Roznamcha, advance or salary entry in the last {INACTIVE_DAYS} days "
                         f"(last entry on or before {cutoff}); never used = no entry at all. Money open = gross position on the date "
                         "(what we owe / what they owe us, as in Credit Analysis) — settle before closing the party."))


async def compliance_status(user, start=None, end=None, site_ids=None):
    """V47: GSTIN / PAN / contact / bank details per party, and GST charged by parties whose GSTIN is not valid."""
    end = end or today_ist()
    parties = await parties_in_scope(user, site_ids)
    gst = await raw_db.bills.aggregate([{"$match": {**scoped(user, site_ids), **external_bill_query(), "bill_date": {"$lte": end, **({"$gte": start} if start else {})}}},
                                        {"$group": {"_id": "$party_id", "gst": {"$sum": BILL_GST}, "n": {"$sum": 1}}}]).to_list(None)
    charged = {g["_id"]: (money(g["gst"]), g["n"]) for g in gst}
    rows = []
    for p in parties:
        t = tax_ids(p)
        g_amt = charged.get(p["id"], (0.0, 0))[0]
        trade = (p.get("party_type") or "") in TRADE
        issues = [x for x, bad in (("GSTIN " + t["gstin_status"], t["gstin_status"] in ("missing", "invalid")), ("PAN " + t["pan_status"], t["pan_status"] in ("missing", "invalid")),
                                   ("GSTIN–PAN mismatch", t["pan_match"] == "mismatch"), ("phone missing", not p.get("phone")),
                                   ("bank details missing", trade and not p.get("bank_account_no"))) if bad]
        risk = g_amt > 0 and t["gstin_status"] != "valid"
        rows.append({"party": p.get("name") or "", "type": human(p.get("party_type")), "gstin": t["gstin"] or "—", "gstin_status": t["gstin_status"],
                     "pan": t["pan"] or "—", "pan_status": t["pan_status"], "pan_match": t["pan_match"], "phone": p.get("phone") or "—",
                     "bank": "yes" if p.get("bank_account_no") else "—", "gst_charged": g_amt,
                     "issues": ("GST charged without a valid GSTIN; " if risk else "") + "; ".join(issues), "result": "gst risk" if risk else "attention" if issues else "ok"})
    rows.sort(key=lambda r: ({"gst risk": 0, "attention": 1, "ok": 2}[r["result"]], -r["gst_charged"], r["party"]))
    n = lambda f: sum(1 for r in rows if f(r))  # noqa: E731
    summary = {"party_count": len(rows), "ok_count": n(lambda r: r["result"] == "ok"), "attention_count": n(lambda r: r["result"] == "attention"),
               "gst_risk_count": n(lambda r: r["result"] == "gst risk"), "gst_at_risk_amount": money(sum(r["gst_charged"] for r in rows if r["result"] == "gst risk")),
               "gstin_missing_count": n(lambda r: r["gstin_status"] == "missing"), "gstin_invalid_count": n(lambda r: r["gstin_status"] == "invalid"),
               "pan_missing_count": n(lambda r: r["pan_status"] == "missing"), "pan_invalid_count": n(lambda r: r["pan_status"] == "invalid"),
               "mismatch_count": n(lambda r: r["pan_match"] == "mismatch")}
    return report("Party Compliance Status", start, end, summary, parties=rows,
                  basis=("GSTIN must look like 22AAAAA0000A1Z5 and PAN like AAAAA0000A (format check only — not verified with the GST portal). "
                         "PAN should equal characters 3–12 of the GSTIN. GSTIN is expected for suppliers and contractors, PAN also for lenders; "
                         "staff, government and bank parties need neither. GST charged = GST on this party's external bills in the period — "
                         "'gst risk' means input credit may be lost because the GSTIN is missing or wrong."))
