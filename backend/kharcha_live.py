"""Live kharcha rule (owner approved 2026-11-26 after the Pehle / Baad sheet; guideline Pocket 1).
Supplier: challan = kharcha on its date; its bill adds only the difference on the bill date. Supplier advance = paid
beyond bill + un-billed challan: only shown, never kharcha (owner 2026-12-07; the old switch removed 2026-12-20). Every other individual: the payment is the kharcha (their
challan / bill / register entry is a dues record). Site transfer: per counterpart site, received vs sent; the net is
kharcha (received more) or Site transfer income (sent more) — separate from Income from Source; company effect 0.
All reads are bounded by period, sites or parties (no whole-company scans)."""
import asyncio
from collections import defaultdict
from contextvars import ContextVar
from datetime import date, datetime
from zoneinfo import ZoneInfo

from access_control.report_reader import report_context, scope_ids
from deps import db
from opening_contracts import opening_signed
from profit_rules import COST_MIRROR_MODULES, WALLET_SPEND
from rule_v26 import amount, bill_shares, challan_counts
from status_transfers import transfer_components
from supplier_settlement import money, external_bill_query
from rejected_rule import counting

SUPPLIER, IST, RULE = "supplier", ZoneInfo("Asia/Kolkata"), "kharcha_rule_v26"
VIEWER = ContextVar("kharcha_viewer", default=None)   # the person of a read outside /api/reports (expense reports): R-BUG-652
CHALLAN_FIELDS = {"_id": 0, "id": 1, "challan_no": 1, "site_id": 1, "challan_date": 1, "grand_total": 1, "total_amount": 1, "status": 1,
                  "checked_status": 1, "document_type": 1, "party_id": 1, "party_type": 1, "is_deleted": 1,
                  "line_items.quantity": 1, "line_items.amount": 1, "line_items.rate": 1}
BILL_FIELDS = {"_id": 0, "id": 1, "bill_no": 1, "site_id": 1, "bill_date": 1, "grand_total": 1, "total_amount": 1, "party_id": 1,
               "party_type": 1, "bill_type": 1, "source_challan_id": 1, "source_challan_lines": 1, "created_at": 1, "checked_status": 1}


def settled_payments_count():
    """Owner 2026-12-07 (Pocket 3): a payment to a labour contractor / subcontractor / bank / govt / new type is kharcha although it
    settles their bill (cost_basis liability_settlement). The flag OFF brings back the 26 Nov exclusion."""
    from feature_flags import flag_enabled
    return flag_enabled("KHARCHA_ALL_INDIVIDUAL_PAYMENTS_V27")


def info_payment_types(payable):
    """'Supplier payment (sirf jaankari)': only the Supplier type once every other individual's payment is kharcha."""
    return [SUPPLIER] if settled_payments_count() else payable


def _kind(doc, kinds):
    return kinds.get(doc.get("party_id")) or doc.get("party_type") or (SUPPLIER if doc.get("bill_type") == "supplier_bill" else "")


async def _kinds(cid, docs):
    ids = list({d.get("party_id") for d in docs if d.get("party_id")})
    if not ids:
        return {}
    return {p["id"]: p.get("party_type") for p in await db.parties.find({"company_id": cid, "id": {"$in": ids}},
                                                                       {"_id": 0, "id": 1, "party_type": 1}).to_list(None)}


def _event(doc, site_id, when, value, source_type, ref, label):
    return {"site_id": site_id, "date": when or "", "amount": money(value), "party_id": doc.get("party_id"), "source_type": source_type,
            "source_id": doc["id"], "ref": ref or "", "label": label, "checked_status": doc.get("checked_status", "unchecked")}


async def supplier_events(cid, challan_q, bill_q):
    """Supplier kharcha movements for the given challan / bill filters (both already bounded)."""
    challans, bills = await asyncio.gather(db.challans.find({"company_id": cid, **challan_q}, CHALLAN_FIELDS).to_list(None),
                                           db.bills.find({"company_id": cid, **external_bill_query(), **bill_q}, BILL_FIELDS).to_list(None))
    kinds = await _kinds(cid, challans + bills)
    challans = [c for c in challans if _kind(c, kinds) == SUPPLIER and challan_counts(c)]
    bills = [b for b in bills if _kind(b, kinds) == SUPPLIER]
    linked = {b["source_challan_id"] for b in bills if b.get("source_challan_id")}
    sources = {c["id"]: c for c in challans if c["id"] in linked}
    if linked:
        missing = list(linked - sources.keys())
        extra, siblings = await asyncio.gather(
            db.challans.find({"company_id": cid, "id": {"$in": missing}}, CHALLAN_FIELDS).to_list(None) if missing else asyncio.sleep(0, []),
            db.bills.find({"company_id": cid, **external_bill_query(), "source_challan_id": {"$in": list(linked)}}, BILL_FIELDS).to_list(None))
        sources.update({c["id"]: c for c in extra if challan_counts(c)})
    else:
        siblings = []
    group = defaultdict(list)
    for b in siblings:
        group[b["source_challan_id"]].append(b)
    shares = {}
    for challan_id, rows in group.items():
        if challan_id in sources:
            shares.update(bill_shares(sources[challan_id], rows))
    events = [_event(c, c.get("site_id"), c.get("challan_date"), amount(c), "challan", c.get("challan_no"), "Supplier challan") for c in challans]
    for b in bills:
        events.append(_event(b, b.get("site_id"), b.get("bill_date"), amount(b), "bill", b.get("bill_no"), "Supplier bill"))
        if b["id"] in shares and shares[b["id"]]:
            source = sources[b["source_challan_id"]]
            events.append(_event(b, source.get("site_id"), b.get("bill_date"), -shares[b["id"]], "bill", b.get("bill_no"),
                                 f"Bill ne challan {source.get('challan_no') or ''} ki jagah li (pehle gina hua hissa minus)".replace("  ", " ")))
    return events


def period_events(cid, df, dt, site_ids):
    return supplier_events(cid, {"challan_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": site_ids}},
                           {"bill_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": site_ids}})


async def supplier_advances(cid, df, dt, site_ids):
    """Paid to a supplier beyond bill + un-billed challan (as of today); the latest payments of the period carry it."""
    bounds = {"$gte": df, "$lte": dt}
    in_period, opening = await asyncio.gather(
        db.payments.find(counting({"company_id": cid, "party_type": SUPPLIER, "amount": {"$gt": 0}, "payment_date": bounds, "site_id": {"$in": site_ids}}),
                         {"_id": 0, "id": 1, "party_id": 1}).to_list(None),
        db.parties.find({"company_id": cid, "party_type": SUPPLIER, "opening_balance_date": bounds}, {"_id": 0, "id": 1}).to_list(None))
    visible = {p["id"] for p in in_period}
    ids = list({p["party_id"] for p in in_period if p.get("party_id")} | {p["id"] for p in opening})
    if not ids:
        return []
    today, limited = datetime.now(IST).date().isoformat(), bool((who := VIEWER.get() or (report_context.get() or {}).get("user")) and scope_ids(who))
    mine = {"party_id": {"$in": ids}, **({"site_id": {"$in": site_ids}} if limited else {})}   # R-BUG-652: no other site's bills or payments
    events, pays, parties = await asyncio.gather(supplier_events(cid, mine, mine),
        db.payments.find(counting({"company_id": cid, **mine}), {"_id": 0, "id": 1, "party_id": 1, "amount": 1, "payment_no": 1,
                         "payment_date": 1, "created_at": 1, "site_id": 1, "source_payment_id": 1, "checked_status": 1}).to_list(None),
        db.parties.find({"company_id": cid, "id": {"$in": ids}}, {"_id": 0}).to_list(None))
    incurred = defaultdict(float)
    for e in (e for e in events if e["date"] <= today):
        incurred[e["party_id"]] += e["amount"]
    parties = {p["id"]: p for p in parties}
    paid, net = defaultdict(float), defaultdict(float)
    for p in pays:
        paid[p["party_id"]] += p.get("amount") or 0
        net[p.get("source_payment_id") if (p.get("amount") or 0) < 0 and p.get("source_payment_id") else p["id"]] += p.get("amount") or 0
    rows = []
    for pid in ids:
        party = parties.get(pid) or {}
        signed = opening_signed(party, today) if not limited or party.get("assigned_site_id") in site_ids else 0
        left = money(paid[pid] + max(-signed, 0) - incurred[pid] - max(signed, 0))
        for p in sorted((p for p in pays if p["party_id"] == pid and (p.get("amount") or 0) > 0),
                        key=lambda p: (p["payment_date"], p.get("created_at") or ""), reverse=True):
            if left <= 0:
                break
            take = money(min(left, money(net[p["id"]])))
            if take <= 0:
                continue
            left = money(left - take)
            if p["id"] in visible:
                rows.append({"site_id": p.get("site_id"), "amount": take, "date": p["payment_date"], "party_id": pid, "source_type": "payment",
                             "source_id": p["id"], "ref": p.get("payment_no") or "", "checked_status": p.get("checked_status", "unchecked")})
        when = str(party.get("opening_balance_date") or "")[:10]
        if left > 0 and when and df <= when <= dt and party.get("assigned_site_id") in site_ids:
            rows.append({"site_id": party.get("assigned_site_id"), "amount": left, "date": when, "party_id": pid, "source_type": "party",
                         "source_id": pid, "ref": "Opening advance", "checked_status": "checked"})
    return rows


def lender_interest_only():
    from expense_interest_rows import interest_paid_rule
    return interest_paid_rule()


LENDER_NEEDS_LOAN = ("Lender ko payment sirf Loans se hoti hai: loan chuniye aur mool / byaaj alag likhiye. "
                     "Bina loan chune lender ko saadi payment nahi banti.")


def refuse_plain_lender_payment(party_type):
    """Pocket 5 (owner 2026-12-07): a lender is paid only against a loan (principal / interest split)."""
    if party_type == "lender" and lender_interest_only():
        from fastapi import HTTPException
        raise HTTPException(409, LENDER_NEEDS_LOAN)


def is_kharcha_payment(p):
    """Python twin of payment_query (for rows already read)."""
    kind, module = p.get("party_type"), p.get("source_module")
    if kind == SUPPLIER or p.get("source_expense_id") or (p.get("cost_basis") == "liability_settlement" and not settled_payments_count()):
        return False
    if kind == "lender" and lender_interest_only():   # Pocket 5: a lender's kharcha is only the interest paid (loan engine)
        return False
    return kind != "lender" if module == WALLET_SPEND else module not in COST_MIRROR_MODULES


def payment_query(cid, df, dt, site_ids):
    """Payments that are kharcha: to any individual except a supplier (bank, cash, wallet; Payment + TDS in full); no salary / loan /
    advance mirrors."""
    q = {"company_id": cid, "payment_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": site_ids},
         "party_type": {"$nin": [SUPPLIER, "lender"]} if lender_interest_only() else {"$ne": SUPPLIER},
         "source_module": {"$nin": COST_MIRROR_MODULES + [WALLET_SPEND]}, "source_expense_id": {"$in": [None, ""]}}
    if not settled_payments_count():
        q["cost_basis"] = {"$ne": "liability_settlement"}
    return counting({"$or": [q, {**q, "source_module": WALLET_SPEND, "party_type": {"$nin": [SUPPLIER, "lender"]}}]})


async def payments_by_site(cid, df, dt, site_ids):
    rows = await db.payments.aggregate([{"$match": payment_query(cid, df, dt, site_ids)},
                                        {"$group": {"_id": "$site_id", "total": {"$sum": "$amount"}, "count": {"$sum": 1}}}]).to_list(None)
    return {r["_id"]: {"total": money(r["total"]), "count": r["count"]} for r in rows}


def transfer_pairs(moves, names):
    """Per site, one line per counterpart site: received, sent (both shown), net counted as kharcha or income."""
    pairs = defaultdict(lambda: defaultdict(lambda: {"received": 0.0, "sent": 0.0, "count": 0, "last": ""}))
    for m in moves:
        other = m["to_site_id"] if m["side"] == "sent" else m["from_site_id"]
        cell = pairs[m["site_id"]][other]
        cell[m["side"]] += abs(m["amount"])
        cell["count"] += 1
        cell["last"] = max(cell["last"], m.get("date") or "")
    out = {}
    for sid, others in pairs.items():
        lines = []
        for other, v in others.items():
            received, sent = money(v["received"]), money(v["sent"])
            net = money(received - sent)
            lines.append({"site_id": other, "site": names.get(other, "—"), "received": received, "sent": sent, "net": abs(net),
                          "counted_as": "kharcha" if net > 0 else "income" if net < 0 else "barabar", "transfers": v["count"],
                          "last_date": v["last"]})
        out[sid] = sorted(lines, key=lambda r: r["site"])
    return out


async def site_names(cid, moves, known):
    ids = {m.get("from_site_id") for m in moves} | {m.get("to_site_id") for m in moves}
    missing = [i for i in ids - set(known) if i]
    names = dict(known)
    if missing:
        names.update({s["id"]: s["name"] for s in await db.sites.find({"company_id": cid, "id": {"$in": missing}}, {"_id": 0, "id": 1, "name": 1}).to_list(None)})
    return names


def live_parts(cid, df, dt, site_ids):
    """The new-rule reads; run them together with the card's other reads."""
    return asyncio.gather(period_events(cid, df, dt, site_ids), supplier_advances(cid, df, dt, site_ids), payments_by_site(cid, df, dt, site_ids))


async def assemble(cid, parts, site_ids, moves, known_names):
    """Everything the new rule changes, per site: bill value, supplier advance, payments, transfer pairs."""
    events, advances, pays = parts
    names = await site_names(cid, moves, known_names)
    per = defaultdict(lambda: {"bill_value": 0.0, "bill_count": 0, "advance": 0.0, "advance_count": 0})
    for e in events:
        per[e["site_id"]]["bill_value"] += e["amount"]
        per[e["site_id"]]["bill_count"] += 1
    for a in advances:
        per[a["site_id"]]["advance"] += a["amount"]
        per[a["site_id"]]["advance_count"] += 1
    pairs = transfer_pairs(moves, names)
    out = {}
    for sid in site_ids:
        lines = pairs.get(sid, [])
        out[sid] = {"bill_value": money(per[sid]["bill_value"]), "bill_count": per[sid]["bill_count"], "advance": money(per[sid]["advance"]),
                    "advance_count": per[sid]["advance_count"], "payments": (pays.get(sid) or {}).get("total", 0.0),
                    "payment_count": (pays.get(sid) or {}).get("count", 0), "pairs": lines,
                    "transfer_kharcha": money(sum(p["net"] for p in lines if p["counted_as"] == "kharcha")),
                    "transfer_income": money(sum(p["net"] for p in lines if p["counted_as"] == "income"))}
    return out


def boundary_pairs(sites, selected_ids):
    """Counterpart lines whose other site is outside the chosen sites (a line between two chosen sites cancels)."""
    chosen = set(selected_ids)
    return [{**p, "for_site": s.get("site_name") or "", "for_site_id": s["site_id"]} for s in sites for p in s.get("transfer_pairs") or []
            if p["site_id"] not in chosen]


def company_transfer(sites, selected_ids):
    """Company card: kharcha / income only from lines that cross the chosen sites; each line keeps its own side."""
    lines = boundary_pairs(sites, selected_ids)
    return (money(sum(p["net"] for p in lines if p["counted_as"] == "kharcha")),
            money(sum(p["net"] for p in lines if p["counted_as"] == "income")))


async def expense_rows(cid, start, end, scope, site_ids, names):
    """E01 population under the rule: supplier challan / bill movements, supplier advances, and site-transfer lines that
    cross the chosen sites (cost = kharcha lines; income lines returned apart, never as a minus cost)."""
    df, rest = start or "0001-01-01", {k: v for k, v in scope.items() if k != "company_id"}
    events, advances, (_, moves) = await asyncio.gather(
        supplier_events(cid, {**rest, "challan_date": {"$gte": df, "$lte": end}}, {**rest, "bill_date": {"$gte": df, "$lte": end}}),
        supplier_advances(cid, df, end, site_ids), transfer_components(cid, df, end, site_ids))

    def line(e, family, category):
        return {"source_id": e["source_id"], "source_type": e["source_type"], "date": e["date"], "site_id": e.get("site_id"),
                "party_id": e.get("party_id"), "ref": e.get("ref") or "", "amount": money(e["amount"]), "family": family,
                "category": category, "checked_status": e.get("checked_status", "unchecked")}
    cost = [line(e, "supplier_bills", e["label"]) for e in events]
    info = [{**line(a, "supplier_advance", "Advance to supplier"), "basis": "Supplier ko bill + challan se zyada diya (aaj tak); total me nahi, bill aane par bill ginega",
             "age_days": (datetime.now(IST).date() - date.fromisoformat(a["date"][:10])).days} for a in advances]   # own tab, never in the total; days pending
    pairs = transfer_pairs(moves, await site_names(cid, moves, names))
    income = []
    for p in boundary_pairs([{"site_id": sid, "site_name": names.get(sid, ""), "transfer_pairs": pairs.get(sid, [])} for sid in site_ids], site_ids):
        if p["counted_as"] not in ("kharcha", "income"):
            continue
        r = {"source_id": f"transfer:{p['for_site_id']}:{p['site_id']}", "source_type": "site_transfer", "date": p["last_date"] or end,
             "site_id": p["for_site_id"], "party_id": None, "ref": f"{p['site']}: aaya {p['received']:,.2f} · bheja {p['sent']:,.2f}",
             "amount": p["net"], "checked_status": "checked", "counterpart": p["site"], "received": p["received"], "sent": p["sent"]}
        if p["counted_as"] == "kharcha":
            cost.append({**r, "family": "site_transfer", "category": "Site transfer kharcha"})
        else:
            income.append({**r, "family": "site_transfer_income", "category": "Site transfer income"})
    return cost, income, info
