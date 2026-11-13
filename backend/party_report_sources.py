"""A party may have several native relationships; keep their ledgers independent."""
from fastapi import HTTPException
from financial_report_common import reader, complete, scoped, period_bounds, inside, report
from supplier_ledger_report import supplier_ledger_report
from staff_financials import staff_party_ledger
from loan_reports import loan_report
from p2_reporting import sources as p2_sources, statement_events, position as p2_position
from supplier_settlement import money
from deps import db, get_payable_party_types


def statement(entries):
    return [{"label": " · ".join(filter(None, [e.get("ref_no"), e.get("description") or e["type"]])), **e,
        "source_type": e.get("entity_type"), "source_id": e.get("entity_id")} for e in entries]


async def party_source_report(user, party_id, start=None, end=None, site_ids=None):
    end, previous = period_bounds(start, end)
    scope = scoped(user, site_ids)
    restricted = user.get("assigned_site_ids") and not (user.get("is_owner") or user.get("is_admin"))
    # Restricted users only see parties referenced in their sites; others get the party's (possibly zero) site statement.
    source = reader(user, site_ids) if restricted else db
    party = await source.parties.find_one({"company_id": user["company_id"], "id": party_id}, {"_id": 0})
    if not party:
        raise HTTPException(404, "Party not found in scope")
    fields, count = {}, 0
    bills = await reader(user, site_ids).bills.find_one({"company_id": user["company_id"], "party_id": party_id}, {"_id": 0, "id": 1})
    if party.get("party_type") in ("supplier", "labour", "labour_contractor", "subcontractor"):
        from trade_ledger import trade_ledger
        payload = await trade_ledger(user, party, start, end, site_ids, limit=10000)
        fields.update(ledger_summary=payload["summary"], ledger=statement(payload["entries"]))
        count += 1
    elif bills or party.get("party_type") in await get_payable_party_types(user["company_id"]):
        payload = await supplier_ledger_report(user, start, end, site_ids, [party_id], [party["party_type"]])
        fields.update(invoice_ledger_summary=payload["sections"]["summary"], invoice_ledger=payload["sections"]["transactions"])
        count += 1
    if party.get("party_type") == "staff":
        payload = await staff_party_ledger(user, party, start, end, site_ids, limit=10000)
        fields.update(staff_ledger_summary=payload["summary"], staff_ledger=statement(payload["entries"]))
        count += 1
    loans = await complete("loans_v2", {**scope, "lender_party_id": party_id, "start_date": {"$lte": end}})
    if party.get("party_type") == "lender":
        # Same statement as the Ledgers screen: accrual rows, loan cash and other lender payments.
        from lender_ledger import lender_ledger
        payload = await lender_ledger(user, party, start, end, site_ids, limit=10000)
        summary = {k: v for k, v in payload["summary"].items() if k != "loan_positions"}
        fields.update(lender_ledger_summary=summary, loans=payload["summary"]["loan_positions"], lender_ledger=statement(payload["entries"]))
        count += 1
    elif loans:
        payload = await loan_report(user, start, end, site_ids, [l["id"] for l in loans])
        fields.update(loan_summary=payload["sections"]["summary"], loans=payload["sections"]["positions"], loan_cash=payload["sections"]["period_payments"])
        count += 1
    deals, _ = await p2_sources(user, [party_id], end)
    selected = scope.get("site_id", {}).get("$in", [])
    deals = [d for d in deals if not selected or (d.get("office_site_id") or d.get("site_id")) in selected]
    if deals:
        events = statement_events(deals)
        def net_at(day):
            positions = [p2_position(d, day) for d in deals]
            return money(sum((p["pending"] or 0) - (p["excess"] or 0) for p in positions))
        fields["p2_summary"] = {"verified_opening_net_receivable": net_at(previous or "0001-01-01"),
            "verified_closing_net_receivable": net_at(end), "missing_history_count": sum(p2_position(d, end)["status"] == "UNRESOLVED" for d in deals)}
        fields["p2_events"] = [{**{k: v for k, v in e.items() if not k.startswith("_")}, "source_type": "p2_deal", "source_id": e["_deal_id"]}
            for e in events if inside(e["date"], start, end)]
        count += 1
    return report("Party Source Ledgers", start, end, {"party": party["name"], "relationship_count": count},
        basis="Same statements as the Ledgers screen for each native relationship; trade invoice settlement, staff combined position, lender principal/interest and P2 net entitlement are not interchangeable. Positive balance = company owes the party.", **fields)