"""Read-only, complete-set supplier sources. No report-specific financial postings."""
import asyncio
from datetime import datetime, timezone, date, timedelta
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from deps import db, get_payable_party_types
from access_control.report_reader import report_reader, report_context
from ledger_periods import validate_period
from supplier_settlement import external_bill_query
from rejected_rule import counting


def period_bounds(date_from=None, date_to=None):
    end = date_to or datetime.now(ZoneInfo("Asia/Kolkata")).date().isoformat()   # "today" is the India date (owner's business day)
    validate_period(date_from, end)
    previous = (date.fromisoformat(date_from) - timedelta(days=1)).isoformat() if date_from and date_from != "0001-01-01" else None
    return end, previous


async def supplier_sources(user, date_from=None, date_to=None, site_ids=None,
                           party_ids=None, party_types=None, checked=None, item_ids=None, with_challans=False):
    end, previous = period_bounds(date_from, date_to)
    context = report_context.get() or {}
    requested = site_ids or context.get("requested")
    reader = report_reader(db, user, requested)
    if isinstance(party_types, str):
        party_types = [p.strip() for p in party_types.split(",") if p.strip()]
    if isinstance(party_ids, str):
        party_ids = [p.strip() for p in party_ids.split(",") if p.strip()]
    if isinstance(item_ids, str):
        item_ids = [p.strip() for p in item_ids.split(",") if p.strip()]
    types = party_types if party_types is not None else await get_payable_party_types(user["company_id"])
    pq = {"company_id": user["company_id"], "party_type": {"$in": types}}
    if party_ids:
        pq["id"] = {"$in": party_ids}
    # Inactive parties can still owe / be owed money. Never filter them out.
    parties = await reader.parties.find(pq, {"_id": 0, "id": 1, "name": 1, "party_type": 1,
        "assigned_site_id": 1, "opening_balance": 1, "opening_balance_type": 1,
        "opening_balance_date": 1, "opening_events": 1, "source_opening_balance_id": 1}).to_list(None)
    base = {"company_id": user["company_id"], "party_id": {"$in": [p["id"] for p in parties]}}
    bq = {**base, **external_bill_query(), "bill_date": {"$lte": end}}
    invoice_filtered = bool(item_ids or (checked and checked.lower() not in ("all", "")))
    if item_ids:
        bq["line_items.item_id"] = {"$in": item_ids}
    if checked and checked.lower() not in ("all", ""):
        if checked.lower() not in ("checked", "unchecked"):
            raise HTTPException(400, "Invalid checked filter")
        bq["checked_status"] = checked.lower()
    bills, payments, sites = await asyncio.gather(
        reader.bills.find(bq, {"_id": 0, "id": 1, "party_id": 1, "site_id": 1,
            "bill_no": 1, "bill_date": 1, "due_date": 1, "grand_total": 1, "total_amount": 1,
            "retention_amount": 1, "withholding_amount": 1, "settlement_contract_version": 1,
            "checked_status": 1, "remarks": 1, "created_at": 1}).to_list(None),
        reader.payments.find(counting({**base, "payment_date": {"$lte": end}}), {"_id": 0, "id": 1,
            "party_id": 1, "site_id": 1, "payment_no": 1, "payment_date": 1, "amount": 1,
            "allocations": 1, "reversal_id": 1, "reversal_of": 1, "source_payment_id": 1,
            "source_module": 1, "cost_basis": 1, "checked_status": 1, "remarks": 1, "created_at": 1,
            "payment_kind": 1, "tds_amount": 1, "tds_challan_no": 1, "is_cash": 1, "bank_account_id": 1,
            "payment_purpose": 1, "deposit_kind": 1}).to_list(None),
        reader.sites.find({"company_id": user["company_id"]}, {"_id": 0, "id": 1, "name": 1}).to_list(None),
    )
    if not item_ids and parties:
        from opening_adapters import supplier_openings
        carried = await supplier_openings(user, site_ids, end, [p["id"] for p in parties])
        bills.extend(b for b in carried if not checked or checked == "all" or b["checked_status"] == checked)
    parent_query = {"company_id": user["company_id"], "bill_id": {"$in": [b["id"] for b in bills]}}
    releases, remittances = await asyncio.gather(
        reader.bill_retention_events.find({**parent_query, "effective_date": {"$lte": end}},
            {"_id": 0, "id": 1, "bill_id": 1, "bill_no": 1, "effective_date": 1, "event_type": 1, "amount": 1, "created_at": 1}).to_list(None),
        reader.bill_withholding_remittances.find(counting({**parent_query, "remittance_date": {"$lte": end}}),
            {"_id": 0, "id": 1, "bill_id": 1, "bill_no": 1, "remittance_date": 1, "reference": 1, "amount": 1, "created_at": 1}).to_list(None),
    )
    challans = {}
    if with_challans and not invoice_filtered:      # Kharcha Pocket 2: a Supplier's un-billed challan is part of his baaki (ledger engines only)
        from supplier_unbilled import unbilled_challans
        challans = await unbilled_challans(user["company_id"], reader, parties, end)
    return {"parties": parties, "bills": bills, "payments": payments, "releases": releases, "remittances": remittances, "challans_by_party": challans,
            "sites": {s["id"]: s["name"] for s in sites}, "end": end, "previous": previous,
            "start": date_from, "invoice_filtered": invoice_filtered, "scope_ids": reader.ids}