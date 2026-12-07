"""Owner guideline 2026-11-26 (Pocket 0): what every card tab WOULD show under the final rule. Read-only; the live card
still uses compute_partb_site_table. Supplier kharcha = challan first, then bill (only the difference on the bill date);
supplier advance = paid beyond bill + unbilled challan (information only since 2026-12-07); every other individual = payment; site transfer =
per-site-pair net (more received = kharcha, more sent = income), company effect 0."""
import asyncio
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo

from deps import db, get_payable_party_types
from opening_contracts import opening_signed
from profit_rules import COST_MIRROR_MODULES, WALLET_SPEND
from status_transfers import transfer_components
from supplier_settlement import money, external_bill_query
from rejected_rule import counting

SUPPLIER = "supplier"
BILL_TYPE_KIND = {"supplier": SUPPLIER, "supplier_bill": SUPPLIER}
CHALLAN_FIELDS = {"_id": 0, "id": 1, "site_id": 1, "challan_date": 1, "grand_total": 1, "total_amount": 1, "status": 1,
                  "checked_status": 1, "document_type": 1, "party_id": 1, "party_type": 1, "is_deleted": 1,
                  "line_items.quantity": 1, "line_items.amount": 1, "line_items.rate": 1}
BILL_FIELDS = {"_id": 0, "id": 1, "site_id": 1, "bill_date": 1, "grand_total": 1, "total_amount": 1, "party_id": 1,
               "party_type": 1, "bill_type": 1, "source_challan_id": 1, "source_challan_lines": 1, "created_at": 1}


def kind_of(doc, party_types):
    return party_types.get(doc.get("party_id")) or doc.get("party_type") or BILL_TYPE_KIND.get(doc.get("bill_type"), "")


def challan_counts(c):
    """A supplier challan counts the moment it is saved; a cancelled / rejected one or an internal transfer never."""
    return (c.get("status") != "cancelled" and c.get("checked_status") != "rejected"
            and c.get("document_type") != "site_to_site" and not c.get("is_deleted"))


def amount(doc):
    return money(doc.get("grand_total", doc.get("total_amount")) or 0)


def bill_shares(challan, bills):
    """Challan value each bill took over, with the same arithmetic as receipt_invoicing (cumulative fraction)."""
    value, lines = amount(challan), challan.get("line_items") or []
    base = sum(float(l.get("amount", (l.get("quantity") or 0) * (l.get("rate") or 0))) for l in lines)
    weights = [float(l.get("amount", 0)) / l["quantity"] if l.get("quantity") else 0.0 for l in lines]
    if not base:
        base = sum(l.get("quantity") or 0 for l in lines)
        weights = [1 if l.get("quantity") else 0 for l in lines]
    used, taken, out = [0.0] * len(lines), 0.0, {}
    for b in sorted(bills, key=lambda b: (b.get("created_at") or "", b["id"])):
        refs = b.get("source_challan_lines")
        if refs and lines and base:
            for r in refs:
                if 0 <= r.get("line_index", -1) < len(used):
                    used[r["line_index"]] += r.get("quantity") or 0
            done = all(round((l.get("quantity") or 0) - used[i], 4) <= 0 for i, l in enumerate(lines))
            fraction = 1.0 if done else min(sum(used[i] * weights[i] for i in range(len(lines))) / base, 1.0)
        else:
            fraction = 1.0
        share = money(max(money(value * fraction) - taken, 0))
        out[b["id"]], taken = share, money(taken + share)
    return out


async def supplier_events(cid, party_types):
    """Every supplier kharcha movement: (site_id, date, amount, party_id). Challan on its date; bill on its date
    minus the challan part it took over (that part was already counted on the challan date)."""
    challans, bills = await asyncio.gather(
        db.challans.find({"company_id": cid}, CHALLAN_FIELDS).to_list(None),
        db.bills.find({"company_id": cid, **external_bill_query()}, BILL_FIELDS).to_list(None))
    challans = [c for c in challans if kind_of(c, party_types) == SUPPLIER]
    bills = [b for b in bills if kind_of(b, party_types) == SUPPLIER]
    counted = {c["id"]: c for c in challans if challan_counts(c)}
    linked = defaultdict(list)
    for b in bills:
        if b.get("source_challan_id") in counted:
            linked[b["source_challan_id"]].append(b)
    shares = {}
    for challan_id, group in linked.items():
        shares.update(bill_shares(counted[challan_id], group))
    events = [(c.get("site_id"), c.get("challan_date") or "", amount(c), c.get("party_id")) for c in counted.values()]
    for b in bills:
        events.append((b.get("site_id"), b.get("bill_date") or "", amount(b), b.get("party_id")))
        if b["id"] in shares:
            source = counted[b["source_challan_id"]]
            events.append((source.get("site_id"), b.get("bill_date") or "", -shares[b["id"]], b.get("party_id")))
    return events


async def supplier_advance_rows(cid, events, df, dt, site_ids):
    """Paid to a supplier beyond bill + unbilled challan (as of today); the latest payments of the period carry it."""
    bounds = {"$gte": df, "$lte": dt}
    in_period = await db.payments.find(counting({"company_id": cid, "party_type": SUPPLIER, "amount": {"$gt": 0}, "payment_date": bounds,
                                        "site_id": {"$in": site_ids}}), {"_id": 0, "id": 1, "party_id": 1}).to_list(None)
    visible = {p["id"] for p in in_period}
    opening = await db.parties.find({"company_id": cid, "party_type": SUPPLIER, "opening_balance_date": bounds},
                                    {"_id": 0, "id": 1}).to_list(None)
    ids = list({p["party_id"] for p in in_period if p.get("party_id")} | {p["id"] for p in opening})
    if not ids:
        return []
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()
    incurred = defaultdict(float)
    for _, when, value, pid in events:
        if pid in ids and when <= today:
            incurred[pid] += value
    pays, parties = await asyncio.gather(
        db.payments.find(counting({"company_id": cid, "party_id": {"$in": ids}}), {"_id": 0, "id": 1, "party_id": 1, "amount": 1,
                         "payment_date": 1, "created_at": 1, "site_id": 1, "source_payment_id": 1}).to_list(None),
        db.parties.find({"company_id": cid, "id": {"$in": ids}}, {"_id": 0}).to_list(None))
    parties = {p["id"]: p for p in parties}
    paid, net = defaultdict(float), defaultdict(float)
    for p in pays:
        paid[p["party_id"]] += p.get("amount") or 0
        net[p.get("source_payment_id") if (p.get("amount") or 0) < 0 and p.get("source_payment_id") else p["id"]] += p.get("amount") or 0
    rows = []
    for pid in ids:
        party = parties.get(pid) or {}
        signed = opening_signed(party, today)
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
                rows.append({"site_id": p.get("site_id"), "amount": take})
        when = str(party.get("opening_balance_date") or "")[:10]
        if left > 0 and when and df <= when <= dt and party.get("assigned_site_id") in site_ids:
            rows.append({"site_id": party.get("assigned_site_id"), "amount": left})
    return rows


async def payment_buckets(cid, df, dt, site_ids, old_payable):
    """Non-supplier payments under the new rule, split by why they are new: same | ex_bill_type | wallet_staff."""
    q = {"company_id": cid, "payment_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": site_ids},
         "party_type": {"$ne": SUPPLIER}, "source_module": {"$nin": COST_MIRROR_MODULES + [WALLET_SPEND]},
         "cost_basis": {"$ne": "liability_settlement"}, "source_expense_id": {"$in": [None, ""]}}
    mirror = {**q, "source_module": WALLET_SPEND, "party_type": {"$nin": [SUPPLIER, "lender"]}}
    rows = await db.payments.find(counting({"$or": [q, mirror]}), {"_id": 0, "site_id": 1, "amount": 1, "party_type": 1,
                                                         "source_module": 1}).to_list(None)
    out = defaultdict(lambda: {"same": 0.0, "ex_bill_type": 0.0, "wallet_staff": 0.0})
    for p in rows:
        kind, module = p.get("party_type"), p.get("source_module")
        if module == WALLET_SPEND and kind == "staff":
            bucket = "wallet_staff"
        elif kind in old_payable:
            bucket = "ex_bill_type"
        else:
            bucket = "same"
        out[p.get("site_id")][bucket] += p.get("amount") or 0
    return out


def transfer_pairs(moves, site_names):
    """Per site: one line per other site — received, sent, net; more received = kharcha, more sent = income."""
    pairs = defaultdict(lambda: defaultdict(lambda: {"received": 0.0, "sent": 0.0}))
    for m in moves:
        other = m["to_site_id"] if m["side"] == "sent" else m["from_site_id"]
        pairs[m["site_id"]][other][m["side"]] += abs(m["amount"])
    out = {}
    for sid, others in pairs.items():
        lines = []
        for other, v in others.items():
            received, sent = money(v["received"]), money(v["sent"])
            net = money(received - sent)
            lines.append({"site_id": other, "site": site_names.get(other, "—"), "received": received, "sent": sent,
                          "net": abs(net), "counted_as": "kharcha" if net > 0 else "income" if net < 0 else "—"})
        out[sid] = sorted(lines, key=lambda r: r["site"])
    return out


async def compute(user, df, dt):
    """Old card (live) next to the new rule, per site and for the company, with the reason of every difference."""
    from routers.dashboard_widgets import compute_partb_site_table
    cid = user["company_id"]
    sites, _, _ = await compute_partb_site_table(company_id=cid, from_date=df, to_date=dt, user=user, rule="v25")
    site_ids = [s["site_id"] for s in sites]
    if not site_ids:
        return {"sites": [], "company": None}
    party_types = {p["id"]: p.get("party_type") for p in await db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "party_type": 1}).to_list(None)}
    old_payable = await get_payable_party_types(cid)
    old_bills_q = {"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, "bill_date": {"$gte": df, "$lte": dt}, "site_id": {"$in": site_ids}}
    events, old_bills, pay, (_, moves), names = await asyncio.gather(
        supplier_events(cid, party_types),
        db.bills.find(counting(old_bills_q), {"_id": 0, "site_id": 1, "grand_total": 1, "total_amount": 1, "party_id": 1, "party_type": 1, "bill_type": 1}).to_list(None),
        payment_buckets(cid, df, dt, site_ids, old_payable),
        transfer_components(cid, df, dt, site_ids),
        db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(None))
    advances = await supplier_advance_rows(cid, events, df, dt, site_ids)
    site_names = {s["id"]: s["name"] for s in names}
    bill_value, other_bills, sup_adv = defaultdict(float), defaultdict(float), defaultdict(float)
    for sid, when, value, _ in events:
        if df <= when <= dt:
            bill_value[sid] += value
    for b in old_bills:
        if kind_of(b, party_types) != SUPPLIER:
            other_bills[b.get("site_id")] += b.get("grand_total", b.get("total_amount")) or 0
    for r in advances:
        sup_adv[r["site_id"]] += r["amount"]
    pairs = transfer_pairs(moves, site_names)
    blocks = [site_block(s, bill_value, other_bills, sup_adv, pay, pairs.get(s["site_id"], [])) for s in sites]
    return {"sites": blocks, "company": company_block(blocks)}


NEW_KEYS = ("bill_value", "advance_to_supplier", "non_supplier_cost", "other_cost", "pc_cost", "total_cost",
            "transfer_kharcha", "total_expense", "transfer_income", "transfer_net", "status_value")


def site_block(s, bill_value, other_bills, sup_adv, pay, pairs):
    sid = s["site_id"]
    buckets = pay.get(sid) or {"same": 0.0, "ex_bill_type": 0.0, "wallet_staff": 0.0}
    t_kharcha = money(sum(p["net"] for p in pairs if p["counted_as"] == "kharcha"))
    t_income = money(sum(p["net"] for p in pairs if p["counted_as"] == "income"))
    new = {"bill_value": money(bill_value.get(sid, 0)), "advance_to_supplier": money(sup_adv.get(sid, 0)),
           "non_supplier_cost": money(sum(buckets.values()) + (s.get("advance_not_adjusted") or 0)),
           "other_cost": money(s["other_cost"]), "pc_cost": money(s.get("pc_cost") or 0)}
    new["total_cost"] = money(new["non_supplier_cost"] + new["other_cost"] + new["pc_cost"])
    new["transfer_kharcha"], new["transfer_income"], new["transfer_net"] = t_kharcha, t_income, 0.0
    from kharcha_live import advance_in_total   # lazy: kharcha_live imports this module
    adv = new["advance_to_supplier"] if advance_in_total() else 0.0
    new["total_expense"] = money(new["bill_value"] + adv + new["total_cost"] + t_kharcha)
    new["status_value"] = money(s["effective_revenue"] + s["income_from_source"] + t_income - new["total_expense"])
    old = {"bill_value": money(s["total_bill_value"]), "advance_to_supplier": money(s.get("advance_to_supplier") or 0),
           "non_supplier_cost": money(s["non_supplier_cost"]), "other_cost": money(s["other_cost"]), "pc_cost": money(s.get("pc_cost") or 0),
           "total_cost": money(s["total_cost"]), "transfer_kharcha": 0.0, "total_expense": money(s["total_expense"]),
           "transfer_income": 0.0, "transfer_net": money(s["transfer_net_effect"]), "status_value": money(s["status_value"])}
    other = money(other_bills.get(sid, 0))
    reasons = {"other_bills_removed": -other,
               "supplier_challan_timing": money(new["bill_value"] - (old["bill_value"] - other)),
               "supplier_advance": adv,
               "ex_bill_type_payments": money(buckets["ex_bill_type"]),
               "wallet_to_staff": money(buckets["wallet_staff"]),
               "transfer_kharcha": t_kharcha}
    check = money(new["non_supplier_cost"] - old["non_supplier_cost"] - buckets["ex_bill_type"] - buckets["wallet_staff"])
    return {"site_id": sid, "site": s["site_name"], "old": old, "new": new, "reasons": reasons, "pairs": pairs,
            "unexplained_payments": check, "revenue": money(s["effective_revenue"] + s["income_from_source"])}


def company_block(blocks):
    """Company = sum of sites, except that a transfer between two counted sites cancels out (effect 0)."""
    old = {k: money(sum(b["old"][k] for b in blocks)) for k in NEW_KEYS}
    new = {k: money(sum(b["new"][k] for b in blocks)) for k in NEW_KEYS}
    reasons = {k: money(sum(b["reasons"][k] for b in blocks)) for k in blocks[0]["reasons"]}
    outside = money(new["transfer_kharcha"] - new["transfer_income"])
    new["total_expense"] = money(new["total_expense"] - new["transfer_kharcha"] + max(outside, 0))
    new["transfer_kharcha"], new["transfer_income"] = max(outside, 0.0), abs(min(outside, 0.0))
    reasons["transfer_kharcha"] = new["transfer_kharcha"]
    return {"site_id": None, "site": "All Sites · Company", "old": old, "new": new, "reasons": reasons, "pairs": [],
            "unexplained_payments": money(sum(b["unexplained_payments"] for b in blocks)),
            "revenue": money(sum(b["revenue"] for b in blocks))}
