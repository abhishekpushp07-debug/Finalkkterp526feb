"""Exact source authorization shared by record history and source-effects views."""
from fastapi import HTTPException
from deps import db
from .salary_scope import assert_salary_record

SOURCES = {
    "bills": "finance.bill", "payments": "finance.payment", "expenses": "finance.expense",
    "govt_receipts": "finance.receipt", "challans": "operations.challan", "loans_v2": "finance.loan",
    "staff_advances": "finance.advance", "salary_slips": "finance.salary", "salary_staff": "finance.salary",
    "stock_transactions": "operations.inventory", "site_transfers_v2": "operations.site_transfer",
    "fd_master": "finance.fd_bg", "bg_master": "finance.fd_bg", "p2_deals": "finance.p2",
    "roznamcha_expenses": "finance.roznamcha", "other_income": "operations.other_income",
    "other_expenses": "operations.other_expenses", "projects": "masters.project", "sites": "masters.site",
    "parties": "masters.party", "items": "masters.item", "units": "masters.unit", "vehicles": "masters.vehicle",
    "equipment": "masters.equipment", "bank_accounts": "masters.bank", "designations": "masters.designation",
    "item_categories": "masters.item_category", "expense_categories": "masters.expense_category",
    "labour_categories": "masters.labour_category", "hsn_codes": "masters.hsn_code", "bg_purposes": "masters.bg_purpose", "site_works": "masters.site_work", "subcontracts": "operations.labour_register",
    "item_unit_mappings": "masters.item_unit_mapping", "item_supplier_mappings": "masters.item_supplier_mapping",
}


def can_view(user, resource):
    return bool(user.get("is_super_admin") or user.get("is_owner") or f"{resource}.view" in user.get("permission_keys", []))


async def authorized_record(user, module, record_id, allow_deleted=False):
    resource = SOURCES.get(module)
    if not resource:
        raise HTTPException(400, "Record history source is not registered")
    if not can_view(user, resource):
        raise HTTPException(403, "Source view permission required")
    row = await db[module].find_one({"company_id": user["company_id"], "id": record_id}, {"_id": 0})
    deleted = False
    if not row and allow_deleted:
        event = await db.audit_logs.find_one({"company_id": user["company_id"], "audit_version": 2,
            "module_name": module, "record_id": record_id, "action": {"$in": ["delete", "deleted"]}}, {"_id": 0, "old_values": 1})
        row = (event or {}).get("old_values")
        deleted = bool(row)
    if not row:
        raise HTTPException(404, "Source record not found")
    allowed = user.get("assigned_site_ids") if not (user.get("is_owner") or user.get("is_admin")) else None
    if module in {"salary_slips", "salary_staff"}:
        assert_salary_record(user, row, "site_costs" if module == "salary_slips" else "site_allocations")
    elif allowed and not resource.startswith("masters."):
        source_site = row.get("office_site_id") if module == "p2_deals" else row.get("site_id")
        sites = {source_site} if module != "site_transfers_v2" else {row.get("source_site_id"), row.get("destination_site_id")}
        if module == "site_transfers_v2":
            sites = sites.intersection(allowed)
            if not sites:
                raise HTTPException(403, "Transfer is outside assigned sites")
        if None in sites or not sites.issubset(allowed):
            raise HTTPException(403, "Source record is outside assigned sites")
    elif allowed and module == "sites" and record_id not in allowed:
        raise HTTPException(403, "Site is outside assigned sites")
    elif allowed and module == "equipment" and row.get("current_site_id") not in allowed:
        raise HTTPException(403, "Equipment is outside assigned sites")
    elif allowed and module == "site_works" and row.get("site_id") not in allowed:
        raise HTTPException(403, "Site work is outside assigned sites")
    if module == "payments" and row.get("source_salary_slip_id"):
        salary = await db.salary_slips.find_one({"company_id": user["company_id"], "id": row["source_salary_slip_id"]}, {"_id": 0})
        if not salary:
            raise HTTPException(409, "Linked payroll source is unavailable")
        assert_salary_record(user, salary)
    return row, resource, deleted