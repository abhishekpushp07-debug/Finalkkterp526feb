"""Explicit non-cash opening source DTOs. No invented invoice/payroll document."""
from deps import db
from financial_report_common import complete, scoped
from rejected_rule import counting

SUPPLIER_KINDS = ("supplier_retention", "supplier_tax")


def supplier_document(entry):
    amount = entry["amount"]
    withheld = amount if entry["kind"] == "supplier_tax" else 0
    return {"id": entry["id"], "company_id": entry["company_id"], "site_id": entry["site_id"],
        "party_id": entry["entity_id"], "party_type": entry.get("party_type", "supplier"),
        "bill_no": entry["reference"], "bill_date": entry["effective_date"], "bill_type": "opening_position",
        "grand_total": amount, "total_amount": amount, "retention_amount": amount - withheld,
        "withholding_amount": withheld, "party_liability_amount": amount - withheld, "initial_payable_amount": 0,
        "settlement_contract_version": 2, "checked_status": entry["checked_status"],
        "source_opening_balance_id": entry["id"], "source_type": "opening", "line_items": [], "status": "active"}


def salary_document(entry):
    return {"id": entry["id"], "company_id": entry["company_id"], "staff_id": entry["entity_id"],
        "site_id": entry["site_id"],
        "staff_party_id": entry.get("staff_party_id"),
        "staff_name": entry["entity_name"], "salary_date": entry["effective_date"], "month": entry["effective_date"][:7],
        "net_salary": entry["amount"], "salary_entitlement": entry["amount"], "salary_cost": 0,
        "paid_amount": 0, "balance": entry["amount"], "financial_contract_version": 2,
        "is_locked": True, "source_opening_balance_id": entry["id"], "checked_status": entry["checked_status"],
        "site_costs": [{"site_id": entry["site_id"], "site_name": entry.get("site_name", ""), "allocation_pct": 100, "cost": 0}]}


async def opening_by_id(cid, source_id, kinds):
    return await db.opening_balances.find_one(counting({"company_id": cid, "id": source_id,
        "kind": {"$in": list(kinds)}, "status": "posted"}), {"_id": 0})


async def supplier_openings(user, site_ids=None, as_of=None, party_ids=None, source_ids=None):
    query = {**scoped(user, site_ids), "kind": {"$in": list(SUPPLIER_KINDS)}, "status": "posted"}
    if as_of:
        query["effective_date"] = {"$lte": as_of}
    if party_ids:
        query["entity_id"] = {"$in": party_ids}
    if source_ids:
        query["id"] = {"$in": source_ids}
    return [supplier_document(e) for e in await complete("opening_balances", counting(query))]


async def salary_openings(user, site_ids=None, as_of=None):
    query = {**scoped(user, site_ids), "kind": "salary_arrears", "status": "posted"}
    if as_of:
        query["effective_date"] = {"$lte": as_of}
    return [salary_document(e) for e in await complete("opening_balances", counting(query))]