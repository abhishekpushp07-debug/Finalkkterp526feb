"""Batch10 registers: bills, challans, GRNs and payments, each over ONE scoped, dated, complete source population.

Every register/analysis view (Q22–Q26, F02, F03, I15, V42, L03, L04, L09, O49, O59, D01, D02, D04) reads these rows,
so the same scope and period always give the same totals. Money is rounded to paise once, at the end."""
from collections import defaultdict
from datetime import date

from fastapi import HTTPException

from bill_settlement_core import positions
from challan_numbers import refs_of, joined
from financial_report_common import complete, scoped, report
from supplier_report_sources import period_bounds
from supplier_settlement import external_bill_query, money
from rejected_rule import counting, counts

PAY_BASIS = ("Every payment document in your site scope and period. A cancelled payment stays as its own row and its reversal is a separate "
             "minus row, so totals are net money paid; refunds are minus rows too. Payment counts exclude reversal/refund rows. "
             "Cash vs bank follows the payment's own mode.")
BILL_BASIS = ("External bills at invoice face value (taxable value − discount + charges + GST). Paid / outstanding = amounts allocated to each "
              "bill by payments dated on/before the period end; TDS and held retention are shown separately. Internal site-transfer and "
              "cancelled bills are excluded.")
CHALLAN_BASIS = ("Supplier challans at face value; internal site-to-site transfer challans are excluded. Billed = bills dated on/before the "
                 "period end that convert this challan (part invoices add up); remaining = value still to be invoiced.")
GRN_BASIS = "Dated supplier stock receipts (challan GRN, direct GRN, bill receipt) from the stock ledger at carrying value; internal transfers excluded (same rows as N06/N07)."
INTERNAL_CHALLAN = {"document_type": {"$ne": "site_to_site"}, "party_type": {"$ne": "internal"}, "transfer_id": {"$in": [None, ""]}, "status": {"$ne": "cancelled"}}
TRANSFER_CHALLAN = {"$or": [{"document_type": "site_to_site"}, {"party_type": "internal"}, {"transfer_id": {"$nin": [None, ""]}}]}
TRANSFER_BILL = {"$or": [{"bill_type": "site_transfer_bill"}, {"document_type": "site_to_site"}]}


def ids(value):
    if not value:
        return []
    return [v.strip() for v in (value.split(",") if isinstance(value, str) else value) if v and v.strip()]


def span(start, end):
    end, _ = period_bounds(start, end)
    return end, {"$lte": end, **({"$gte": start} if start else {})}


def total(rows, key="amount"):
    return money(sum(r[key] or 0 for r in rows))


def face(doc):
    return money(doc.get("grand_total") if doc.get("grand_total") is not None else doc.get("total_amount"))


async def lookup(user, collection, keys):
    keys = [k for k in set(keys) if k]
    return {d["id"]: d for d in await complete(collection, {"company_id": user["company_id"], "id": {"$in": keys}})} if keys else {}


def bank_label(bank):
    if not bank:
        return "Unknown bank account"
    return f"{bank.get('bank_name') or bank.get('name') or 'Bank'} - {str(bank.get('account_no') or '')[-4:]}".rstrip(" -")


def checked_query(checked):
    if not checked or checked.lower() == "all":
        return {}
    value = checked.lower()
    return {"checked_status": "checked"} if value == "checked" else {"checked_status": {"$ne": "checked"}} if value == "unchecked" else {"checked_status": value}


def entry_kind(p):
    if "reversal" in (p.get("source_module") or "") or p.get("reverses_payment_id") or p.get("reversal_of"):
        return "reversal"
    return "refund" if (p.get("amount") or 0) < 0 else "payment"


def public(rows):
    return [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]


def grouped(rows, key, name_key=None, amount="amount", extra=None):
    groups = defaultdict(list)
    for r in rows:
        groups[r.get(key)].append(r)
    out = [{key: k, **({name_key: g[0].get(name_key)} if name_key else {}), "count": len(g), **(extra(g) if extra else {}), amount: total(g, amount)}
           for k, g in groups.items()]
    return sorted(out, key=lambda r: (-r[amount], str(r.get(name_key) or r[key])))


def monthly(rows, amount="amount"):
    groups = defaultdict(list)
    for r in rows:
        groups[(r["date"] or "")[:7]].append(r)
    return [{"month": m, "count": len(g), amount: total(g, amount)} for m, g in sorted(groups.items())]


# ── Payments ────────────────────────────────────────────────────────────────
async def payment_rows(user, start=None, end=None, site_ids=None, *, party_ids=None, party_types=None, payment_types=None,
                       bank_ids=None, modes=None, checked=None):
    end, dates = span(start, end)
    q = {**scoped(user, site_ids), "payment_date": dates, **checked_query(checked)}
    for field, values in (("party_id", party_ids), ("party_type", party_types), ("payment_type", payment_types), ("bank_account_id", bank_ids)):
        if ids(values):
            q[field] = {"$in": ids(values)}
    wanted = {"cash" if m.lower() == "cash" else "bank" for m in ids(modes)}
    if len(wanted) == 1:
        q["is_cash"] = True if "cash" in wanted else {"$ne": True}
    docs = await complete("payments", q if (checked or "").lower() == "rejected" else counting(q))   # Rejected only when asked for
    parties = await lookup(user, "parties", [d.get("party_id") for d in docs])
    sites = await lookup(user, "sites", [d.get("site_id") for d in docs])
    banks = await lookup(user, "bank_accounts", [d.get("bank_account_id") for d in docs])
    link_id = lambda d: d.get("reverses_payment_id") or d.get("reversal_of") or d.get("source_payment_id") or d.get("reversal_id")  # noqa: E731
    linked = await lookup(user, "payments", [link_id(d) for d in docs])
    # Loan reversals point at the loan repayment; its cash mirror in payments carries source_loan_payment_id.
    missing = [link_id(d) for d in docs if link_id(d) and link_id(d) not in linked]
    if missing:
        for m in await complete("payments", {"company_id": user["company_id"], "source_loan_payment_id": {"$in": missing}, "event_type": {"$ne": "payment_reversal"}}):
            linked[m["source_loan_payment_id"]] = m
    reversed_by = {linked[link_id(d)]["id"]: d for d in docs if entry_kind(d) == "reversal" and link_id(d) in linked}
    rows = []
    for p in sorted(docs, key=lambda d: (d.get("payment_date") or "", d.get("created_at") or "", d["id"])):
        cash, kind = bool(p.get("is_cash")), entry_kind(p)
        other = linked.get(link_id(p)) or reversed_by.get(p["id"], {})
        allocated = money(sum(a.get("amount") or 0 for a in p.get("allocations") or [])) if kind == "payment" else 0.0
        link = (f"Reverses {other.get('payment_no')}" if kind == "reversal" else f"Refund of {other.get('payment_no')}" if kind == "refund"
                else f"Cancelled by {other.get('payment_no')}" if p.get("status") == "reversed" or p["id"] in reversed_by else "") if other.get("payment_no") else ""
        rows.append({"source_type": "payment", "source_id": p["id"], "payment_no": p.get("payment_no"), "date": p.get("payment_date"),
            "site_id": p.get("site_id"), "site": sites.get(p.get("site_id"), {}).get("name") or "Unassigned",
            "party_id": p.get("party_id"), "party": parties.get(p.get("party_id"), {}).get("name") or "Unknown party",
            "party_type": p.get("party_type") or "other", "payment_type": p.get("payment_type") or "other",
            "mode": "cash" if cash else "bank", "bank_account_id": None if cash else p.get("bank_account_id"),
            "bank_account": "Cash" if cash else bank_label(banks.get(p.get("bank_account_id"))),
            "entry": kind, "cancelled": p.get("status") == "reversed" or p["id"] in reversed_by, "reversal_link": link,
            "against": ", ".join(a.get("bill_no") or "Opening dues" for a in p.get("allocations") or []) if kind == "payment" else "",
            "allocated_amount": allocated, "advance_amount": money((p.get("amount") or 0) - allocated) if kind == "payment" else 0.0,
            "amount": money(p.get("amount")), "checked_status": p.get("checked_status") or "unchecked",
            "reference_no": p.get("reference_no") or "", "remarks": p.get("remarks") or "",
            # A reversal/refund row opens the payment it cancels.
            **({"original_source_type": "payment", "original_source_id": other["id"]} if kind != "payment" and other.get("id") else {})})
    return end, rows


def payment_totals(rows):
    pays = [r for r in rows if r["entry"] == "payment"]
    kind = lambda k: [r for r in rows if r["entry"] == k]  # noqa: E731
    unchecked = [r for r in rows if r["checked_status"] != "checked"]
    return {"payment_count": len(pays), "gross_paid_amount": total(pays), "reversal_count": len(kind("reversal")), "reversed_amount": total(kind("reversal")),
        "refund_count": len(kind("refund")), "refund_amount": total(kind("refund")), "net_paid_amount": total(rows),
        "cash_amount": total([r for r in rows if r["mode"] == "cash"]), "bank_amount": total([r for r in rows if r["mode"] == "bank"]),
        "allocated_amount": total(pays, "allocated_amount"), "advance_amount": total(pays, "advance_amount"),
        "checked_count": len(rows) - len(unchecked), "unchecked_count": len(unchecked), "unchecked_amount": total(unchecked),
        "average_payment_amount": money(total(pays) / len(pays)) if pays else 0.0,
        "largest_payment_amount": max((r["amount"] for r in pays), default=0.0)}


def pay_split(group):
    pays = [r for r in group if r["entry"] == "payment"]
    return {"payment_count": len(pays), "paid_amount": total(pays), "reversed_amount": total([r for r in group if r["entry"] != "payment"])}


def payment_sections(rows):
    return {"by_mode": grouped(rows, "mode", extra=pay_split), "by_bank_account": grouped(rows, "bank_account", extra=pay_split),
        "by_party_type": grouped(rows, "party_type", extra=pay_split), "by_payment_type": grouped(rows, "payment_type", extra=pay_split),
        "by_party": grouped(rows, "party_id", "party", extra=pay_split), "by_site": grouped(rows, "site_id", "site", extra=pay_split),
        "monthly_trend": monthly(rows), "payments": list(reversed(rows))}


async def payment_report(name, user, start, end, site_ids, lead=None, **filters):
    end, rows = await payment_rows(user, start, end, site_ids, **filters)
    sections = payment_sections(rows)
    if lead:
        sections = {lead: sections.pop(lead), **sections}
    # The party statement reuses the register's explicit site filter.
    return {**report(name, start, end, payment_totals(rows), basis=PAY_BASIS, **sections), "scope": {"site_ids": ids(site_ids)}}


async def recent_payments(user, site_ids=None, party_types=None, limit=50):
    end, rows = await payment_rows(user, None, None, site_ids, party_types=party_types)
    shown = list(reversed(rows))[:max(1, min(limit, 500))]
    return report("Recent Payments", shown[-1]["date"] if shown else None, end, {**payment_totals(shown), "shown_count": len(shown), "available_count": len(rows)},
                  basis=f"Latest {len(shown)} of {len(rows)} payment documents in your site scope (newest first). " + PAY_BASIS, payments=shown)


# ── Bills ───────────────────────────────────────────────────────────────────
def payment_status(row):
    return "paid" if row["outstanding_amount"] <= 0 else "partial" if row["paid_amount"] > 0 else "unpaid"


async def bill_rows(user, start=None, end=None, site_ids=None, *, party_ids=None, bill_types=None, party_types=None, checked=None, internal=False):
    end, dates = span(start, end)
    q = {**scoped(user, site_ids), "bill_date": dates, **checked_query(checked),
         **(TRANSFER_BILL if internal else external_bill_query(with_rejected=(checked or "").lower() == "rejected"))}   # Rejected only when asked for
    for field, values in (("party_id", party_ids), ("bill_type", bill_types), ("party_type", party_types)):
        if ids(values):
            q[field] = {"$in": ids(values)}
    docs = await complete("bills", q)
    parties = await lookup(user, "parties", [d.get("party_id") for d in docs])
    sites = await lookup(user, "sites", [d.get("site_id") for d in docs])
    challans = await lookup(user, "challans", [d.get("source_challan_id") for d in docs])
    settled = {} if internal else await positions(user["company_id"], docs, end)
    rows = []
    for b in sorted(docs, key=lambda d: (d.get("bill_date") or "", d.get("created_at") or "", d["id"])):
        pos = settled.get(b["id"], {})
        numbers = joined(refs_of(b, challans.get(b.get("source_challan_id"))))
        row = {"source_type": "bill", "source_id": b["id"], "bill_no": b.get("bill_no"), "date": b.get("bill_date"), "due_date": b.get("due_date"),
            "bill_type": b.get("bill_type") or "other", "site_id": b.get("site_id"), "site": sites.get(b.get("site_id"), {}).get("name") or "Unassigned",
            "party_id": b.get("party_id"), "party": parties.get(b.get("party_id"), {}).get("name") or "Unknown party",
            "party_type": b.get("party_type") or "other", "company_challan_no": numbers["company_challan_nos"],
            "challan_no": numbers["system_challan_nos"], "vehicle_no": numbers["vehicle_nos"],
            "taxable_amount": money(b.get("subtotal") if b.get("subtotal") is not None else b.get("total_amount")),
            "discount_amount": money(b.get("discount_amount")),
            "tax_amount": money(b.get("tax_amount") if b.get("tax_amount") is not None else b.get("gst_amount")),
            "charges_amount": money((b.get("transport_charge") or 0) + (b.get("labour_charge") or 0) + (b.get("other_charge") or 0)),
            "amount": face(b), "withholding_amount": money(b.get("withholding_amount")), "retention_amount": money(b.get("retention_amount")),
            "paid_amount": pos.get("allocated_amount", 0.0), "outstanding_amount": pos.get("outstanding_amount", 0.0),
            "retention_held_amount": pos.get("retention_held", 0.0), "payable_now_amount": pos.get("payable_now", 0.0),
            "source_challan_id": b.get("source_challan_id"), "checked_status": b.get("checked_status") or "unchecked",
            "lines": len(b.get("line_items") or []), "remarks": b.get("remarks") or ""}
        row["payment_status"] = "internal" if internal else payment_status(row)
        rows.append(row)
    return end, rows


def bill_split(group):
    return {"paid_amount": total(group, "paid_amount"), "outstanding_amount": total(group, "outstanding_amount")}


def bill_summary(rows, internal=()):
    unchecked = [r for r in rows if r["checked_status"] != "checked"]
    status = lambda s: sum(r["payment_status"] == s for r in rows)  # noqa: E731
    return {"bill_count": len(rows), "invoice_amount": total(rows), "taxable_amount": total(rows, "taxable_amount"), "tax_amount": total(rows, "tax_amount"),
        "discount_amount": total(rows, "discount_amount"), "charges_amount": total(rows, "charges_amount"),
        "paid_amount": total(rows, "paid_amount"), "outstanding_amount": total(rows, "outstanding_amount"),
        "payable_now_amount": total(rows, "payable_now_amount"), "retention_held_amount": total(rows, "retention_held_amount"),
        "withholding_amount": total(rows, "withholding_amount"), "paid_count": status("paid"), "partial_count": status("partial"),
        "unpaid_count": status("unpaid"), "average_bill_amount": money(total(rows) / len(rows)) if rows else 0.0,
        "checked_count": len(rows) - len(unchecked), "unchecked_count": len(unchecked), "unchecked_amount": total(unchecked),
        "challan_bill_count": sum(bool(r["source_challan_id"]) for r in rows),
        "internal_transfer_bill_count": len(internal), "internal_transfer_amount": total(internal)}


def bill_sections(rows):
    return {"by_type": grouped(rows, "bill_type", extra=bill_split), "by_party": grouped(rows, "party_id", "party", extra=bill_split),
        "by_site": grouped(rows, "site_id", "site", extra=bill_split), "by_payment_status": grouped(rows, "payment_status"),
        "monthly_trend": monthly(rows), "top_bills": sorted(rows, key=lambda r: -r["amount"])[:10], "bills": list(reversed(rows))}


async def bills_analysis(user, start, end, site_ids, name="Bills Analysis", party_types=None):
    end, rows = await bill_rows(user, start, end, site_ids, party_types=party_types)
    _, internal = await bill_rows(user, start, end, site_ids, internal=True)
    return report(name, start, end, bill_summary(rows, internal), basis=BILL_BASIS, **bill_sections(rows))


# ── Challans ────────────────────────────────────────────────────────────────
def billing_state(challan, bills):
    lines, used, legacy = challan.get("line_items") or [], [0.0] * len(challan.get("line_items") or []), False
    for b in bills:
        refs = b.get("source_challan_lines")
        legacy = legacy or not refs
        for ref in refs or []:
            if 0 <= ref.get("line_index", -1) < len(used):
                used[ref["line_index"]] += ref.get("quantity") or 0
    full = legacy or bool(lines) and all(round((line.get("quantity") or 0) - used[i], 4) <= 0 for i, line in enumerate(lines))
    return "billed" if bills and full else "part_billed" if bills else "unbilled"


async def challan_rows(user, start=None, end=None, site_ids=None, *, party_ids=None, checked=None):
    end, dates = span(start, end)
    q = {**scoped(user, site_ids), "challan_date": dates, **INTERNAL_CHALLAN, **checked_query(checked)}
    if ids(party_ids):
        q["party_id"] = {"$in": ids(party_ids)}
    docs = await complete("challans", q if (checked or "").lower() == "rejected" else counting(q))   # Rejected only when asked for
    found = await complete("bills", {"company_id": user["company_id"], "source_challan_id": {"$in": [d["id"] for d in docs]}, "bill_date": {"$lte": end},
                                     "status": {"$ne": "cancelled"}})
    bills = [b for b in found if counts(b)]
    held = {b["source_challan_id"] for b in found if not counts(b)}   # its rejected bill is corrected, not a new bill made
    billed = defaultdict(list)
    for b in sorted(bills, key=lambda b: (b.get("bill_date") or "", b.get("created_at") or "")):
        billed[b["source_challan_id"]].append(b)
    parties = await lookup(user, "parties", [d.get("party_id") for d in docs])
    sites = await lookup(user, "sites", [d.get("site_id") for d in docs])
    rows = []
    for c in sorted(docs, key=lambda d: (d.get("challan_date") or "", d.get("created_at") or "", d["id"])):
        mine, amount = billed.get(c["id"], []), face(c)
        state, billed_amount = billing_state(c, mine), money(sum(face(b) for b in mine))
        rows.append({"source_type": "challan", "source_id": c["id"], "company_challan_no": c.get("company_challan_no") or "",
            "challan_no": c.get("challan_no"), "vehicle_no": c.get("vehicle_no") or "", "date": c.get("challan_date"),
            "site_id": c.get("site_id"), "site": sites.get(c.get("site_id"), {}).get("name") or "Unassigned",
            "party_id": c.get("party_id"), "party": parties.get(c.get("party_id"), {}).get("name") or "Unknown party",
            "amount": amount, "billing": state, "bill_count": len(mine), "bill_nos": ", ".join(b.get("bill_no") or "" for b in mine),
            "last_bill_date": mine[-1].get("bill_date") if mine else None, "billed_amount": billed_amount,
            "remaining_amount": 0.0 if state == "billed" else money(amount - billed_amount),
            "age_days": None if state == "billed" or not c.get("challan_date") else (date.fromisoformat(end) - date.fromisoformat(c["challan_date"])).days,
            "status": c.get("status") or "", "checked_status": c.get("checked_status") or "unchecked", "lines": len(c.get("line_items") or []),
            "remarks": c.get("remarks") or "", "_held": c["id"] in held, "_lines": c.get("line_items") or [], "_bill_lines": [li for b in mine for li in b.get("line_items") or []]})
    return end, rows


def challan_summary(rows):
    unchecked = [r for r in rows if r["checked_status"] != "checked"]
    state = lambda s: [r for r in rows if r["billing"] == s]  # noqa: E731
    return {"challan_count": len(rows), "challan_amount": total(rows), "billed_count": len(state("billed")), "part_billed_count": len(state("part_billed")),
        "unbilled_count": len(state("unbilled")), "billed_amount": total(rows, "billed_amount"), "remaining_amount": total(rows, "remaining_amount"),
        "checked_count": len(rows) - len(unchecked), "unchecked_count": len(unchecked)}


async def challan_register(user, start, end, site_ids, name="Challan Register", party_ids=None):
    end, rows = await challan_rows(user, start, end, site_ids, party_ids=party_ids)
    split = lambda g: {"billed_amount": total(g, "billed_amount"), "remaining_amount": total(g, "remaining_amount")}  # noqa: E731
    return report(name, start, end, challan_summary(rows), basis=CHALLAN_BASIS,
        by_billing=grouped(rows, "billing", extra=split), by_party=grouped(rows, "party_id", "party", extra=split),
        by_site=grouped(rows, "site_id", "site", extra=split), monthly_trend=monthly(rows), challans=public(list(reversed(rows))))


def line_key(line):
    return (line.get("item_id") or (line.get("item_name") or "").strip().casefold(), line.get("unit"))


def quantity_gaps(challan_lines, bill_lines):
    sums = defaultdict(lambda: [0.0, 0.0, None])
    for slot, lines in ((0, challan_lines), (1, bill_lines)):
        for line in lines:
            entry = sums[line_key(line)]
            entry[slot] += line.get("quantity") or 0
            entry[2] = entry[2] or line.get("item_name")
    return [f"{name}: challan {round(cq, 4):g} {unit or ''}, billed {round(bq, 4):g} {unit or ''}".replace("  ", " ")
            for (_, unit), (cq, bq, name) in sums.items() if round(bq - cq, 4)]


async def mismatch_report(user, start, end, site_ids):
    end, rows = await challan_rows(user, start, end, site_ids)
    pairs, mismatches, matched = [r for r in rows if r["billing"] == "billed"], [], []
    for r in pairs:
        gaps, diff = quantity_gaps(r["_lines"], r["_bill_lines"]), money(r["billed_amount"] - r["amount"])
        row = {**public([r])[0], "difference_amount": diff, "quantity_note": "; ".join(gaps)}
        if diff or gaps:
            row["reason"] = "; ".join(filter(None, [diff and f"Bill {'above' if diff > 0 else 'below'} challan by ₹{abs(diff):,.2f}",
                                                    gaps and f"{len(gaps)} item quantit{'y' if len(gaps) == 1 else 'ies'} differ"]))
            mismatches.append(row)
        else:
            matched.append(row)
    part = [r for r in rows if r["billing"] == "part_billed"]
    unbilled = [r for r in rows if r["billing"] == "unbilled"]
    summary = {"billed_pair_count": len(pairs), "matched_pair_count": len(matched), "mismatch_count": len(mismatches),
        "gross_difference_amount": money(sum(abs(m["difference_amount"]) for m in mismatches)), "net_difference_amount": money(sum(m["difference_amount"] for m in mismatches)),
        "part_billed_count": len(part), "part_billed_remaining_amount": total(part, "remaining_amount"),
        "unbilled_count": len(unbilled), "unbilled_amount": total(unbilled, "remaining_amount"),
        "to_bill_amount": total(part + unbilled, "remaining_amount")}
    return report("Challan-Bill Mismatch", start, end, summary,
        basis="Each fully billed challan is compared with the bills that converted it (value and item quantities). Part-billed and unbilled "
              "challans are listed with the value still to be invoiced and their age. Bills without a source challan are not mismatches. " + CHALLAN_BASIS,
        mismatches=sorted(mismatches, key=lambda m: -abs(m["difference_amount"])), part_billed=public(sorted(part, key=lambda r: -(r["age_days"] or 0))),
        unbilled=public(sorted(unbilled, key=lambda r: -(r["age_days"] or 0))), matched=list(reversed(matched)))


# ── GRN ─────────────────────────────────────────────────────────────────────
async def grn_register(user, start, end, site_id):
    from inventory_report_views import purchase_rows
    from material_report_sources import material_sources
    from stock_reports import query
    filters = query(site_id, start, span(start, end)[0])
    source = await material_sources(user, filters)
    lines = await purchase_rows(user, source, filters)
    docs = defaultdict(list)
    for r in lines:
        docs[r["source_id"]].append(r)
    kinds = {"grn_receive": "Challan / direct GRN", "bill_receive": "Bill receipt"}
    rows = [{"source_type": g[0]["source_type"], "source_id": sid, "txn_no": g[0].get("txn_no"), "company_challan_no": g[0].get("company_challan_no") or "",
             "vehicle_no": g[0].get("vehicle_no") or "", "date": g[0]["date"], "kind": kinds.get(g[0]["txn_type"], g[0]["txn_type"]),
             "site_id": g[0]["site_id"], "site": g[0]["site"], "party_id": g[0]["party_id"], "supplier": g[0]["party"], "lines": len(g),
             "items": ", ".join(sorted({x["item"] for x in g})), "value": money(sum(x["value"] or 0 for x in g)),
             "original_source_id": g[0].get("source_challan_id") or g[0].get("source_bill_id"),
             "original_source_type": "challan" if g[0].get("source_challan_id") else "bill" if g[0].get("source_bill_id") else None}
            for sid, g in sorted(docs.items(), key=lambda kv: (kv[1][0]["date"], kv[0]))]
    summary = {"grn_count": len(rows), "receipt_value": total(rows, "value"), "receipt_line_count": len(lines),
        "supplier_count": len({r["party_id"] for r in rows}), "site_count": len({r["site_id"] for r in rows})}
    return report("GRN Register", start, source["end"], summary, basis=GRN_BASIS,
        by_supplier=grouped(rows, "party_id", "supplier", "value"), by_site=grouped(rows, "site_id", "site", "value"),
        monthly_trend=monthly(rows, "value"), register=list(reversed(rows)), receipt_lines=lines)


# ── L03/L04/L09 original register screens and D01/D02/D04 detailed views ────
async def legacy_register(kind, user, start, end, site_id=None, party_type=None):
    """Same populations and totals as the analysis reports; flat keys kept for older API clients."""
    if kind == "bills":
        payload = await bills_analysis(user, start, end, site_id, "Bill Register", party_types=party_type)
        key, amount = "bills", payload["sections"]["summary"]["invoice_amount"]
    elif kind == "payments":
        payload = await payment_report("Payment Register", user, start, end, site_id, party_types=party_type)
        key, amount = "payments", payload["sections"]["summary"]["net_paid_amount"]
    else:
        payload = await challan_register(user, start, end, site_id)
        key, amount = "challans", payload["sections"]["summary"]["challan_amount"]
    rows = payload["sections"][key]
    payload.update({"data": rows, key: rows, "total": amount, "total_amount": amount, "count": len(rows)})
    if kind == "payments":
        payload.update(cash_total=payload["sections"]["summary"]["cash_amount"], bank_total=payload["sections"]["summary"]["bank_amount"])
    return payload


def matches(row, keyword, amount_min, amount_max, fields):
    if amount_min is not None and row["amount"] < amount_min or amount_max is not None and row["amount"] > amount_max:
        return False
    return not keyword or any(keyword.casefold() in str(row.get(f) or "").casefold() for f in fields)


async def transfer_challans(user, start, end, site_ids, party_ids=None, checked=None):
    end, dates = span(start, end)
    q = {**scoped(user, site_ids), "challan_date": dates, **TRANSFER_CHALLAN, **checked_query(checked),
         **({"party_id": {"$in": ids(party_ids)}} if ids(party_ids) else {})}
    return [{"source_type": "challan", "source_id": c["id"], "company_challan_no": c.get("company_challan_no") or "", "challan_no": c.get("challan_no"),
             "vehicle_no": c.get("vehicle_no") or "", "date": c.get("challan_date"), "site_id": c.get("site_id"),
             "amount": face(c), "billing": "internal_transfer", "status": c.get("status") or "", "checked_status": c.get("checked_status") or "unchecked",
             "party": "Internal transfer", "remarks": c.get("remarks") or ""} for c in await complete("challans", q)]


async def detailed_register(kind, user, start, end, sites, page=1, limit=25, *, keyword=None, amount_min=None, amount_max=None,
                            challan_status=None, bill_types=None, **filters):
    """D01/D02/D04: every module document as a card; totals = the register (internal transfer documents listed, never totalled)."""
    if page < 1 or not 1 <= limit <= 200:
        raise HTTPException(400, "Page must be positive; limit must be between1 and200")
    internal = []
    if kind == "bills":
        wanted = ids(bill_types)
        external = [t for t in wanted if t != "site_transfer_bill"]
        rows = [] if wanted and not external else (await bill_rows(user, start, end, sites, bill_types=external or None, **filters))[1]
        if not wanted or "site_transfer_bill" in wanted:
            internal = (await bill_rows(user, start, end, sites, internal=True, **filters))[1]
        fields, summary = ("bill_no", "party", "remarks", "challan_no", "company_challan_no", "vehicle_no"), None
    elif kind == "payments":
        rows = (await payment_rows(user, start, end, sites, **filters))[1]
        fields = ("payment_no", "party", "remarks", "reference_no", "against")
    else:
        rows = (await challan_rows(user, start, end, sites, **filters))[1]
        internal = await transfer_challans(user, start, end, sites, filters.get("party_ids"), filters.get("checked"))
        fields = ("challan_no", "company_challan_no", "vehicle_no", "party", "remarks", "bill_nos")
    wanted_status = set(ids(challan_status))
    keep = lambda r: matches(r, keyword, amount_min, amount_max, fields) and (not wanted_status or r.get("status") in wanted_status)  # noqa: E731
    rows, internal = [r for r in rows if keep(r)], [r for r in internal if keep(r)]
    if kind == "bills":
        summary = bill_summary(rows, internal)
        amount = summary["invoice_amount"]
    elif kind == "payments":
        summary = {**payment_totals(rows), "by_bank": grouped(rows, "bank_account_id", "bank_account", extra=pay_split)}
        amount = summary["net_paid_amount"]
    else:
        summary = {**challan_summary(rows), "internal_transfer_challan_count": len(internal), "internal_transfer_amount": total(internal)}
        amount = summary["challan_amount"]
    totalled = {id(r) for r in rows}
    every = sorted(rows + internal, key=lambda r: (r["date"] or "", r["source_id"]), reverse=True)
    shown = every[(page - 1) * limit:page * limit]
    docs = await lookup(user, kind, [r["source_id"] for r in shown])
    names = await lookup(user, "sites", [r.get("site_id") for r in shown])
    parties = await lookup(user, "parties", [docs[r["source_id"]].get("party_id") for r in shown])
    banks = await lookup(user, "bank_accounts", [docs[r["source_id"]].get("bank_account_id") for r in shown])
    cards = []
    for r in shown:
        doc = docs[r["source_id"]]
        party, bank = parties.get(doc.get("party_id"), {}), banks.get(doc.get("bank_account_id"))
        extra = {k: v for k, v in r.items() if k in ("entry", "cancelled", "reversal_link", "original_source_type", "original_source_id", "against", "billing", "bill_nos", "billed_amount", "remaining_amount",
                                                     "paid_amount", "outstanding_amount", "payment_status", "challan_no", "company_challan_no", "vehicle_no", "mode")}
        cards.append({**doc, "site_name": names.get(doc.get("site_id"), {}).get("name") or "—", "party_name": party.get("name") or r.get("party"),
            "party_type_display": (party.get("party_type") or "").replace("_", " ").title(), "bank_display": bank_label(bank) if bank else None,
            "bill_type_display": (doc.get("bill_type") or "").replace("_", " ").title() if kind == "bills" else None,
            "register_amount": r["amount"], "in_register_total": id(r) in totalled, **extra})
    return {"cards": cards, "total": len(every), "page": page, "pages": max(1, (len(every) + limit - 1) // limit),
            "summary": {**summary, "count": len(every), "total_amount": amount}}
