"""Owner 2026-12-16: a Wallet ledger line names to whom the cash went (or from whom it came) and carries the person's own remarks of its source
(Daily Kharch, PC, payment, P2 cash receipt, cash loan drawdown), read only from what the line or its source already saved (the Cash Day Book's own lookups). Nothing is written."""


async def with_payee(cid: str, entries: list) -> list:
    from cash_day_book import name_map
    pays, pcs, deals, kharch, got, lent = [await name_map(c, cid, [e.get(k) for e in entries]) for c, k in (
        ("payments", "source_payment_id"), ("pc_entries", "source_pc_id"), ("p2_deals", "p2_deal_id"), ("expenses", "source_expense_id"),
        ("p2_receipts", "source_receipt_id"), ("loan_disbursements_v2", "source_loan_disbursement_id"))]   # R-BUG-544: P2 cash receipt, cash loan drawdown
    parties = await name_map("parties", cid, [e.get("party_id") or e.get("linked_party_id") for e in entries]
                             + [p.get("party_id") for p in pays.values()])
    for e in entries:
        pay, pc, spent = pays.get(e.get("source_payment_id")) or {}, pcs.get(e.get("source_pc_id")) or {}, kharch.get(e.get("source_expense_id")) or {}
        party_id = e.get("party_id") or e.get("linked_party_id") or pay.get("party_id")
        e["payee"] = (pc.get("officer_name") or (deals.get(e.get("p2_deal_id")) or {}).get("counterparty_name") or spent.get("paid_to")
                      or e.get("paid_to_name") or e.get("counterparty_wallet_name") or (parties.get(party_id) or {}).get("name") or None)
        cash_in = got.get(e.get("source_receipt_id")) or lent.get(e.get("source_loan_disbursement_id")) or {}
        e["remarks"] = spent.get("remarks") or pc.get("remarks") or pay.get("remarks") or cash_in.get("remarks") or None   # the person's own words, not the made-up line
    return entries
