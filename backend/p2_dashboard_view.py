"""Operational P2 summaries retain a declared origin cohort and closing cutoff."""
from p2_reporting import sources, period, inside, deal_row
from supplier_settlement import money


async def dashboard_view(user, date_from=None, date_to=None, party_id=None):
    start, end = period(date_from, date_to)
    sources_, _ = await sources(user, [party_id] if party_id else None, end)
    deals, parties, unresolved = [], {}, 0
    for source in sources_:
        if not inside(source.get("deal_date"), start, end):
            continue
        # Same position as P01: cancelled deals stay listed with their reversed commission and zero entitlement.
        closing = deal_row(source, end)
        unresolved += closing["pending"] is None
        row = {"id": source["id"], "deal_no": source.get("deal_no"), "deal_date": source["deal_date"],
            "party": source.get("counterparty_name", ""), "party_id": source.get("counterparty_party_id"),
            "bill_amount": closing["bill_amount"], "commission": closing["commission"],
            "net_receivable": closing["net_receivable"], "received": closing["received"],
            "pending": closing["pending"], "status": closing["status"]}
        deals.append(row)
        party = parties.setdefault(row["party_id"], {"party_id": row["party_id"], "party": row["party"],
            "deals": 0, "bill_amount": 0, "commission": 0, "received": 0, "pending": 0,
            "net_receivable": 0, "open_deals": 0, "closed_deals": 0, "cancelled_deals": 0, "last_deal_date": ""})
        party["deals"] += 1
        party["open_deals"] += closing["status"] == "OPEN"
        party["closed_deals"] += closing["status"] == "CLOSED"
        party["cancelled_deals"] += closing["status"] == "CANCELLED"
        party["last_deal_date"] = max(party["last_deal_date"], row["deal_date"])
        for key in ("bill_amount", "commission", "received", "pending", "net_receivable"):
            party[key] = money(party[key] + (row[key] or 0))
    return {"tiles": {"total_deals": len(deals), **{key: money(sum(row[field] or 0 for row in deals))
        for key, field in [("total_bill_amount", "bill_amount"), ("total_commission", "commission"),
            ("net_receivable", "net_receivable"), ("received", "received"), ("pending", "pending")]}},
        "by_party": sorted(parties.values(), key=lambda row: (-row["pending"], row["party_id"] or "")),
        "deals": sorted(deals, key=lambda row: (row["deal_date"], row["id"]), reverse=True),
        "basis": "Origin cohort; financial position at closing cutoff. Cancelled deals stay listed with reversed commission and zero entitlement; party IDs, not names, define groups.",
        "period": {"from": start, "to": end}, "incomplete_position_count": unresolved}


async def supplier_view(user, date_from=None, date_to=None):
    data = await dashboard_view(user, date_from, date_to)
    rows = [{"supplier_id": row["party_id"], "supplier_name": row["party"],
        "total_bill_amount": row["bill_amount"], "total_commission": row["commission"],
        "total_net_receivable": row["net_receivable"], "total_received": row["received"],
        "total_pending": row["pending"], "open_deal_count": row["open_deals"],
        "closed_deal_count": row["closed_deals"], "cancelled_deals": row["cancelled_deals"], "total_deals": row["deals"], "last_deal_date": row["last_deal_date"]}
        for row in data["by_party"]]
    for row in rows:
        row["open_deals"] = row["open_deal_count"]
        row["closed_deals"] = row["closed_deal_count"]
    return {"summary": {"total_bill": data["tiles"]["total_bill_amount"], "total_commission": data["tiles"]["total_commission"],
        "total_received": data["tiles"]["received"], "total_pending": data["tiles"]["pending"], "suppliers": len(rows)},
        "suppliers": rows, "basis": data["basis"], "period": data["period"], "incomplete_position_count": data["incomplete_position_count"]}