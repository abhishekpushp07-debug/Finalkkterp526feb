"""Owner 2026-12-16: a Wallet ledger line names to whom the cash went (or from whom it came), read only from what the line or its own
source already saved (the Cash Day Book's own lookups). Nothing is written; a line with no saved name shows its narration alone."""


async def with_payee(cid: str, entries: list) -> list:
    from cash_day_book import name_map
    pays = await name_map("payments", cid, [e.get("source_payment_id") for e in entries])
    pcs = await name_map("pc_entries", cid, [e.get("source_pc_id") for e in entries])
    deals = await name_map("p2_deals", cid, [e.get("p2_deal_id") for e in entries])
    kharch = await name_map("expenses", cid, [e.get("source_expense_id") for e in entries])   # Daily Kharch: its own paid to + remarks
    parties = await name_map("parties", cid, [e.get("party_id") or e.get("linked_party_id") for e in entries]
                             + [p.get("party_id") for p in pays.values()])
    for e in entries:
        party_id = e.get("party_id") or e.get("linked_party_id") or (pays.get(e.get("source_payment_id")) or {}).get("party_id")
        e["payee"] = ((pcs.get(e.get("source_pc_id")) or {}).get("officer_name") or (deals.get(e.get("p2_deal_id")) or {}).get("counterparty_name")
                      or (kharch.get(e.get("source_expense_id")) or {}).get("paid_to")
                      or e.get("paid_to_name") or e.get("counterparty_wallet_name") or (parties.get(party_id) or {}).get("name") or None)
        e["remarks"] = (kharch.get(e.get("source_expense_id")) or {}).get("remarks") or None
    return entries
