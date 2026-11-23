"""Q12: a multi-party register built from each party's own /ledgers statement (no second formula)."""
import asyncio
from fastapi import HTTPException
from financial_report_common import report
from supplier_settlement import money
from deps import db

MAX_PARTIES = 200


async def party_transactions_report(user, date_from=None, date_to=None, site_ids=None, party_ids=None, party_types=None):
    from routers.transactions import get_party_ledger
    query = {"company_id": user["company_id"]}
    if party_ids:
        query["id"] = {"$in": party_ids}
    if party_types:
        query["party_type"] = {"$in": party_types}
    parties = await db.parties.find(query, {"_id": 0, "id": 1, "name": 1, "party_type": 1}).sort("name", 1).to_list(MAX_PARTIES + 1)
    if len(parties) > MAX_PARTIES:
        raise HTTPException(400, f"Select a party type or up to {MAX_PARTIES} parties for one register")
    totals, rows, transactions = {"opening_balance": 0, "total_debit": 0, "total_credit": 0, "closing_balance": 0}, [], []
    gate = asyncio.Semaphore(6)

    async def own_ledger(party):
        async with gate:
            return await get_party_ledger(party["id"], date_from, date_to, site_ids or None, False, user, 1, 10000)
    # Same ledgers, same order; six are read side by side instead of one after another.
    ledgers = await asyncio.gather(*(own_ledger(party) for party in parties))
    for party, ledger in zip(parties, ledgers):
        if not ledger.get("entries_complete", True):
            raise HTTPException(409, f"{party['name']} has more than 10000 rows in this period; narrow the dates")
        summary, entries = ledger["summary"], ledger["entries"]
        if not entries and not summary["opening_balance"] and not summary["closing_balance"]:
            continue
        kind = party.get("party_type") or ""
        for key in totals:
            totals[key] = money(totals[key] + summary[key])
        rows.append({"label": f"{party['name']} · {kind.replace('_', ' ')}", "party_id": party["id"], "party": party["name"], "party_type": kind,
            "opening_balance": summary["opening_balance"], "total_debit": summary["total_debit"], "total_credit": summary["total_credit"],
            "closing_balance": summary["closing_balance"], "transaction_count": len(entries)})
        for order, entry in enumerate(entries):
            transactions.append({"label": f"{party['name']} · {entry.get('description') or entry['type']}", "date": entry["date"],
                "party_id": party["id"], "party": party["name"], "party_type": kind, "site_name": entry.get("site_name") or "Unassigned",
                "type": entry["type"], "ref_no": entry.get("ref_no", ""), "debit": entry["debit"], "credit": entry["credit"],
                "party_balance": entry["balance"], "source_type": entry.get("entity_type"), "source_id": entry.get("entity_id"),
                "row_id": entry.get("row_id"), "_order": (entry["date"], party["name"], order)})
    transactions.sort(key=lambda r: r.pop("_order"))
    return report("Party Transactions", date_from, date_to or "Latest recorded", {**totals, "party_count": len(rows), "transaction_count": len(transactions)},
        basis="Each row is the party's own ledger row (same as Ledgers screen). Positive balance = company owes the party; negative = party owes the company. Openings carry their own dates.",
        parties=rows, transactions=transactions)
