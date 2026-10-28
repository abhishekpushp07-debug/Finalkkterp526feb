"""Supplier relationship balances, without treating allocations as another cash payment."""
from collections import defaultdict

from supplier_settlement import money
from opening_contracts import opening_signed


POSITION_KEYS = ("invoice_amount", "withholding_amount", "retention_amount", "allocated_amount",
                 "payable_now", "retention_held", "outstanding_amount", "retention_released",
                 "withholding_remitted", "withholding_due")


def snapshot(sources, positions, cutoff):
    """Cutoff may precede an existing invoice/payment. Opening is not a period invoice."""
    buckets = defaultdict(lambda: {**dict.fromkeys(POSITION_KEYS, 0), "cash_paid": 0,
        "unclassified_cash": 0, "opening_balance": 0, "unchecked": 0, "invoice_count": 0})
    parties = {p["id"]: p for p in sources["parties"]}
    for bill in sources["bills"]:
        if cutoff and bill["bill_date"] <= cutoff:
            row = buckets[(bill["party_id"], bill.get("site_id"))]
            for key in POSITION_KEYS:
                row[key] += positions[bill["id"]][key]
            row["invoice_count"] += 1
            if bill.get("checked_status") != "checked":
                row["unchecked"] += positions[bill["id"]]["invoice_amount"]
    if not sources["invoice_filtered"]:
        payments_by_id = {p["id"]: p for p in sources["payments"]}
        for p in sources["payments"]:
            if not cutoff or p["payment_date"] > cutoff:
                continue
            row = buckets[(p["party_id"], p.get("site_id"))]
            original = payments_by_id.get(p.get("source_payment_id"), p)
            # Legacy cash-only contractor work is not automatically an advance asset.
            classified = (original.get("cost_basis") == "liability_settlement"
                or original.get("allocations") or parties[p["party_id"]].get("party_type") == "supplier")
            row["cash_paid" if classified else "unclassified_cash"] += money(p.get("amount"))
        for party in parties.values():
            if sources.get("scope_ids") and party.get("assigned_site_id") not in sources["scope_ids"]:
                continue
            value = opening_signed(party, cutoff) if cutoff or not (party.get("opening_events") or party.get("opening_balance_date")) else 0
            if value:
                row = buckets[(party["id"], party.get("assigned_site_id"))]
                row["opening_balance"] = value
    for row in buckets.values():
        row.update({key: money(value) for key, value in row.items()})
        # Keep both sides gross. An opening credit is an unallocated liability,
        # NOT permission to auto-apply subsequent cash to a particular old bill.
        row["unapplied_advance"] = money(row["cash_paid"] - row["allocated_amount"] + max(-row["opening_balance"], 0))
        row["supplier_liability"] = money(row["outstanding_amount"] + max(row["opening_balance"], 0))
        row["payable_now"] = money(row["payable_now"] + max(row["opening_balance"], 0))
        row["net_position"] = money(row["supplier_liability"] - row["unapplied_advance"])
    return buckets


def sum_rows(rows, key):
    values = [r[key] for r in rows]
    return None if any(v is None for v in values) else money(sum(values))