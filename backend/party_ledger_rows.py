"""Dated, signed party-ledger effects; no financial source writes."""
from supplier_settlement import money
from datetime import datetime, timezone
from reconciliation_proof import balance_proof


def effect(source_id, source_type, kind, when, reference, site_id, signed, description, **extra):
    amount = money(signed)
    if isinstance(extra.get("recorded_at"), datetime):
        extra["recorded_at"] = extra["recorded_at"].isoformat()
    return {"row_id": f"{source_type}:{source_id}:{kind}", "entity_id": source_id,
            "entity_type": source_type, "type": kind, "date": when, "ref_no": reference or source_id,
            "site_id": site_id, "description": description, "debit": max(0, amount),
            "credit": max(0, -amount), **extra}


def record_order(row):
    value = row.get("recorded_at")
    try:
        parsed = value if isinstance(value, datetime) else datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        stamp = parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)
        recorded = stamp.isoformat()
    except (TypeError, ValueError):
        recorded = ""
    return row["date"], 0 if row["type"].startswith("opening") else 1, recorded, 1 if row["type"] in ("payment_reversal", "payment_tds_reversal", "salary_tds_reversal") else 0, row["row_id"]


def master_opening_rows(party, scope_ids):
    sid = party.get("assigned_site_id")
    if scope_ids and sid not in scope_ids:
        return [], 0, []
    events = party.get("opening_events") or []
    amount = money(party.get("opening_balance", 0)) * (-1 if party.get("opening_balance_type") == "dr" else 1)
    if not events and amount and party.get("opening_balance_date"):
        events = [{"effective_date": party["opening_balance_date"], "amount": amount,
                   "source_id": party.get("source_opening_balance_id")}]
    rows, warnings = [], []
    for index, event in enumerate(events):
        source_id = event.get("source_id")
        rows.append(effect(source_id or party["id"], "opening" if source_id else "party",
                           f"opening_{index}", event["effective_date"], "Opening balance", sid,
                           event["amount"], "Dated opening position; not a new invoice or cash movement"))
    if not events and amount:
        warnings.append({"source_id": party["id"], "reason": "Legacy opening has no effective date; historical attribution is unverified"})
    return rows, amount if not events else 0, warnings


def statement(party, rows, sites, date_from, date_to, scope_ids, *, carry=0, warnings=None, limit=500, page=1, extra=None, newest=False):
    rows = [row for row in rows if not date_to or row["date"] <= date_to]
    rows.sort(key=record_order)
    prior = [row for row in rows if date_from and row["date"] < date_from]
    opening = money(carry + sum(row["debit"] - row["credit"] for row in prior))
    period = [row for row in rows if not date_from or row["date"] >= date_from]
    debit, credit = money(sum(row["debit"] for row in period)), money(sum(row["credit"] for row in period))
    running = opening
    for row in period:
        running = money(running + row["debit"] - row["credit"])
        row.update(balance=running, site_name=sites.get(row.get("site_id"), "Unassigned"))
    start = (page - 1) * limit
    selected = (period[::-1] if newest else period)[start:start + limit]  # newest: display order only, balances as computed
    closing = money(opening + debit - credit)
    summary = {"opening_balance": opening, "total_debit": debit, "total_credit": credit,
               "closing_balance": closing, "due_amount": max(0, closing), "advance_amount": max(0, -closing),
               "settlement_status": "DUE" if closing > 0 else "ADVANCE" if closing < 0 else "SETTLED",
               **(extra or {})}
    proof = balance_proof(party["id"], party["name"], opening=opening, increases=debit,
                          decreases=credit, closing=closing, missing=[w["reason"] for w in warnings or []],
                          source_ids=[row["entity_id"] for row in period])
    return {"party": {**{key: party.get(key) for key in ("id", "name", "party_type")},
                       "opening_balance": abs(opening), "opening_balance_type": "dr" if opening < 0 else "cr"},
            "entries": selected, "summary": summary, "reconciliation": proof, "missing_history": warnings or [],
            "total_entries": len(period), "entries_complete": len(selected) == len(period),
            "page": page, "page_size": limit, "has_more": start + limit < len(period), "newest_first": newest,
            "filters_applied": {"from_date": date_from, "to_date": date_to, "site_ids": scope_ids},
            "basis": "Positive balance is payable; negative is an advance. Debits/credits include noncash positions and dated contras, not only bills/cash."}