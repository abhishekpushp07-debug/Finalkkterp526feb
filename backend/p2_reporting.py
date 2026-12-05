"""P2 source read model: origin cohorts, dated positions and actual collections."""
from datetime import datetime, timezone
from fastapi import HTTPException
from deps import db
from ledger_periods import validate_period
from supplier_settlement import money
from transaction_queries import site_scope
from rejected_rule import counting, counts

MAX_ROWS = 10000


async def complete(collection, query):
    rows = await db[collection].find(query, {"_id": 0}).limit(MAX_ROWS + 1).to_list(MAX_ROWS + 1)
    if len(rows) > MAX_ROWS:
        raise HTTPException(409, "P2 report exceeds 10000 complete source rows; narrow the party/date filters")
    return rows


def period(start=None, end=None):
    end = end or datetime.now(timezone.utc).date().isoformat()
    validate_period(start, end)
    return start, end


def inside(when, start, end):
    return bool(when and (not start or when >= start) and when <= end)


def scoped_deals(user):
    query = {"company_id": user["company_id"]}
    scope = site_scope(user).get("site_id")
    if scope:
        query["$expr"] = {"$in": [{"$ifNull": ["$office_site_id", "$site_id"]}, scope["$in"]]}
    return query


async def sources(user, party_ids=None, end=None):
    query = scoped_deals(user)
    if party_ids:
        query["counterparty_party_id"] = {"$in": party_ids}
    if end:
        query["deal_date"] = {"$lte": end}
    deals = await complete("p2_deals", query)
    ids = [row["id"] for row in deals]
    child = {"company_id": user["company_id"], "p2_deal_id": {"$in": ids}}
    # a final Rejected collection / commission posting counts nowhere; a Rejected deal stays (its collections are money received)
    receipts = await complete("p2_receipts", counting({**child, **({"receipt_date": {"$lte": end}} if end else {})})) if ids else []
    expenses = await complete("p2_expenses", counting(child)) if ids else []
    by_deal = {row["id"]: {**row, "_receipts": [], "_expenses": []} for row in deals}
    for row in receipts:
        by_deal[row["p2_deal_id"]]["_receipts"].append(row)
    for row in expenses:
        by_deal[row["p2_deal_id"]]["_expenses"].append(row)
    return list(by_deal.values()), receipts


def cancellation_date(deal):
    return deal.get("cancellation_date") or next((r.get("expense_date") for r in deal["_expenses"]
        if r.get("source") == "p2_cancellation" and r.get("reversal_of") and counts(r)), None)


def position(deal, cutoff, *, before=False):
    eligible = lambda day: bool(day and (day < cutoff if before else day <= cutoff))
    if not eligible(deal.get("deal_date")):
        return {"entitlement": 0, "received": 0, "pending": 0, "excess": 0, "status": "NOT_ORIGINATED"}
    if not counts(deal):   # a final Rejected deal: no entitlement; money already received stays (excess)
        received = money(sum(r.get("amount_received", 0) for r in deal["_receipts"] if counts(r) and eligible(r.get("receipt_date"))))
        return {"entitlement": 0, "received": received, "pending": 0, "excess": max(0, received), "status": "REJECTED"}
    cancel = cancellation_date(deal)
    unknown = deal.get("status") == "CANCELLED" and not cancel
    cancelled = cancel and eligible(cancel)
    net = 0 if cancelled else money(deal.get("net_receivable_amount", 0))
    received = money(sum(r.get("amount_received", 0) for r in deal["_receipts"] if counts(r) and eligible(r.get("receipt_date"))))
    signed = money(net - received)
    return {"entitlement": None if unknown else net, "received": received,
        "pending": None if unknown else max(0, signed), "excess": None if unknown else max(0, -signed),
        "status": "UNRESOLVED" if unknown else "CANCELLED" if cancelled else "CLOSED" if signed <= 0 else "OPEN"}


def deal_row(deal, end):
    pos = position(deal, end)
    # Commission cost through the cutoff: dated Office postings incl. cancellation contras (legacy: declared amount).
    live = counts(deal)
    posted = [r for r in deal["_expenses"] if counts(r)]
    commission = 0 if not live else money(sum(r.get("amount", 0) for r in posted if inside(r.get("expense_date"), None, end))) if posted else money(deal.get("commission_amount", 0))
    return {"id": deal["id"], "deal_no": deal.get("deal_no", ""), "deal_date": deal.get("deal_date", ""),
        "party": deal.get("counterparty_name", ""), "bill_amount": money(deal.get("bill_amount", 0)) if live else 0,
        "commission": commission, "net_receivable": pos["entitlement"],
        "received": pos["received"], "pending": pos["pending"], "excess_collection": pos["excess"],
        "status": pos["status"], "evidence_status": "Supporting evidence pending"}


async def commission_postings(user, start=None, end=None, site_ids=None):
    """Dated Office commission postings (incl. cancellation contras) visible to the user; optional Office-site filter."""
    start, end = period(start, end)
    deals, _ = await sources(user, None, end)
    if site_ids:
        deals = [d for d in deals if (d.get("office_site_id") or d.get("site_id")) in site_ids]
    return commission_rows(deals, start, end)


def commission_rows(deals, start, end):
    rows = []
    for deal in deals:
        if not counts(deal):   # a Rejected deal's commission counts nowhere
            continue
        entries = [r for r in deal["_expenses"] if counts(r)]
        if not entries:
            entries = [{"id": deal["id"], "expense_date": deal.get("deal_date"),
                "amount": deal.get("commission_amount", 0), "_fallback": True}]
        for entry in entries:
            if not inside(entry.get("expense_date"), start, end):
                continue
            rows.append({"id": entry["id"], "deal_id": deal["id"], "date": entry["expense_date"], "deal_ref": deal.get("deal_no", ""),
                "party": deal.get("counterparty_name", ""), "commission_amount": money(entry.get("amount", 0)),
                "site_id": entry.get("site_id") or deal.get("office_site_id"),
                "basis": "Unlinked legacy declaration — unresolved" if entry.get("_fallback") else "Dated commission posting",
                "event": "Cancellation contra" if entry.get("reversal_of") else "Commission", "cash_effect": 0,
                "checked_status": deal.get("checked_status") or "unchecked"})   # commission is checked with its deal, never apart
    return sorted(rows, key=lambda r: (r["date"], r["id"]))


async def receipt_rows(user, deals, receipts, start, end):
    mapping = {d["id"]: d for d in deals}
    bank_ids = list({r.get("bank_account_id") for r in receipts if r.get("bank_account_id")})
    banks = await complete("bank_accounts", {"company_id": user["company_id"], "id": {"$in": bank_ids}}) if bank_ids else []
    bank_map = {b["id"]: b for b in banks}
    rows = []
    for receipt in receipts:
        if not inside(receipt.get("receipt_date"), start, end):
            continue
        deal = mapping[receipt["p2_deal_id"]]
        bank = bank_map.get(receipt.get("bank_account_id"), {})
        is_cash = receipt.get("mode") == "cash"
        name = receipt.get("receiving_account_name") or (receipt.get("cash_custody_name") if is_cash else bank.get("bank_name") or bank.get("name"))
        last4 = receipt.get("receiving_account_last4") or str(bank.get("account_number") or bank.get("account_no") or "")[-4:]
        rows.append({"id": receipt["id"], "date": receipt.get("receipt_date"), "receipt_no": receipt.get("receipt_no", ""),
            "_deal_id": deal["id"],
            "party": deal.get("counterparty_name", ""), "deal_ref": deal.get("deal_no", ""),
            "amount": money(receipt.get("amount_received", 0)), "mode": receipt.get("mode", ""),
            "bank": "—" if is_cash else (name or "Account unresolved"),
            "cash_custody": (name or "Historical custody unresolved") if is_cash else "—",
            "account_last4": "" if is_cash else last4, "reference_no": receipt.get("reference_no") or "",
            "custody_status": "recorded" if name else "unresolved"})
    return sorted(rows, key=lambda r: (r["date"], r["id"]), reverse=True)


def statement_events(deals):
    events = []
    for deal in deals:
        common = {"party": deal.get("counterparty_name", ""), "deal_ref": deal.get("deal_no", ""), "_deal_id": deal["id"]}
        live = counts(deal)   # a Rejected deal: no entitlement (its collections stay)
        if live:
            events.append({**common, "id": deal["id"], "date": deal["deal_date"], "order": 0, "event": "Net entitlement",
                "ref": deal.get("deal_no", ""), "net_receivable": money(deal.get("net_receivable_amount", 0)), "receipt": 0,
                "created_at": deal.get("created_at", "")})
        when = cancellation_date(deal) if live else None
        if when:
            cancelled_at = next((row.get("created_at", "") for row in deal["_expenses"] if row.get("reversal_of")), "")
            events.append({**common, "id": f"{deal['id']}:cancel", "date": when, "order": 2,
                "event": "Uncollected entitlement cancelled", "ref": deal.get("deal_no", ""),
                "net_receivable": -money(deal.get("net_receivable_amount", 0)), "receipt": 0, "created_at": cancelled_at})
        for receipt in (r for r in deal["_receipts"] if counts(r)):
            events.append({**common, "id": receipt["id"], "date": receipt["receipt_date"], "order": 1,
                "event": "Collection cancelled" if receipt.get("reverses_receipt_id") else "Actual collection", "ref": receipt.get("receipt_no", ""), "net_receivable": 0,
                "receipt": money(receipt.get("amount_received", 0)), "mode": receipt.get("mode", ""),
                "created_at": receipt.get("created_at", "")})
    return sorted(events, key=lambda row: (row["date"], row["created_at"], row["order"], row["id"]))