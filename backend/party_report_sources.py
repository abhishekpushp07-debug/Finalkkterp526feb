"""A party may have several native relationships; keep their ledgers independent."""
from fastapi import HTTPException
from financial_report_common import reader, complete, scoped, period_bounds, inside, report
from supplier_ledger_report import supplier_ledger_report
from staff_financials import staff_party_ledger
from loan_reports import loan_report
from p2_reporting import sources as p2_sources, statement_events, position as p2_position
from supplier_settlement import money
from deps import get_payable_party_types


async def party_source_report(user, party_id, start=None, end=None, site_ids=None):
    end, previous = period_bounds(start, end)
    party = await reader(user, site_ids).parties.find_one({"company_id": user["company_id"], "id": party_id}, {"_id": 0})
    if not party:
        raise HTTPException(404, "Party not found in scope")
    scope = scoped(user, site_ids)
    fields, count = {}, 0
    bills = await reader(user, site_ids).bills.find_one({"company_id": user["company_id"], "party_id": party_id}, {"_id": 0, "id": 1})
    if bills or party.get("party_type") in await get_payable_party_types(user["company_id"]):
        payload = await supplier_ledger_report(user, start, end, site_ids, [party_id], [party["party_type"]])
        fields.update(invoice_ledger_summary=payload["sections"]["summary"], invoice_ledger=payload["sections"]["transactions"])
        count += 1
    if party.get("party_type") == "staff":
        payload = await staff_party_ledger(user, party, start, end, limit=10000)
        fields.update(staff_ledger_summary=payload["summary"], staff_ledger=payload["entries"])
        count += 1
    loans = await complete("loans_v2", {**scope, "lender_party_id": party_id, "start_date": {"$lte": end}})
    if loans:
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
        basis="Each native relationship is independent; invoice settlement, staff combined position, loan principal/interest and P2 net entitlement are not interchangeable.", **fields)