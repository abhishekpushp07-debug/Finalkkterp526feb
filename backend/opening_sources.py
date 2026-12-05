"""Opening source resolution: own tenant, original site, and source permission."""
from fastapi import HTTPException
from deps import db
from transaction_queries import site_scope, assert_site_access
from material_movements import valid_site, validate_stages
from opening_contracts import KINDS
from rejected_rule import counting_for


def allowed(user, kind, action="view"):
    if kind == "wallet":   # a wallet's opening cash is its balance: owner / Super Admin only (Wallet Access rule)
        return bool(user.get("is_super_admin") or user.get("is_owner"))
    return bool(user.get("is_super_admin") or user.get("is_owner") or
        KINDS[kind]["permission"] + "." + action in user.get("permission_keys", []))


async def resolve(user, entry, writing=False):
    config = KINDS[entry["kind"]]
    action = "create" if entry["kind"] in ("stock", "staff_advance", "government") else "edit"
    if not allowed(user, entry["kind"], action if writing else "view"):
        raise HTTPException(403, "Opening and original source permissions are both required")
    source = await db[config["collection"]].find_one({"company_id": user["company_id"], "id": entry["entity_id"]}, {"_id": 0})
    if not source:
        raise HTTPException(404, "Opening source not found")
    if writing and entry["kind"] == "wallet":
        from wallet_sources import assert_enabled
        assert_enabled(source)
    if config["scope"] == "company":
        if site_scope(user).get("site_id"):
            raise HTTPException(403, "Company-wide bank opening requires company-wide access")
        sid = None
    elif entry["kind"] == "government":
        sid = source["id"]
    elif config["scope"] == "source":
        sid = source.get("site_id")
        if not sid and site_scope(user).get("site_id"):
            raise HTTPException(403, "Company source opening is outside assigned sites")
    else:
        sid = entry.get("site_id") or source.get("assigned_site_id")
        if not sid:
            raise HTTPException(400, "Select the original site for this opening")
        if entry["kind"] in ("party", "supplier_retention", "supplier_tax") and source.get("assigned_site_id") not in (None, "", sid):
            raise HTTPException(400, "Party opening must use its assigned site")
    if sid:
        assert_site_access(user, sid)
        if writing:
            await valid_site(user, sid)
    if entry.get("site_id") and sid != entry["site_id"]:
        raise HTTPException(400, "Opening site must match its original source")
    if writing and source.get("status", "active").lower() in ("inactive", "closed"):
        raise HTTPException(409, "Inactive/closed source cannot receive a new opening")
    if writing and source.get("active") is False:
        raise HTTPException(409, "Inactive source cannot receive a new opening")
    if entry["kind"] == "staff_advance" and source.get("party_type") != "staff":
        raise HTTPException(400, "Select a staff party")
    if entry["kind"] == "stock" and entry.get("wp_stage_id"):
        await validate_stages(user, sid, [{"wp_stage_id": entry["wp_stage_id"]}])
    return source, sid


def visible_query(user):
    permitted = [kind for kind in KINDS if allowed(user, kind)]
    return {"company_id": user["company_id"], "kind": {"$in": permitted}, **site_scope(user)}


async def first_activity(cid, kind, source_id, site_id=None, stage_id=None):
    specs = {
        "bank": [("payments", "bank_account_id", "payment_date"), ("govt_receipts", "bank_account_id", "receipt_date"),
            ("fd_master", "bank_account_id", "start_date"), ("loan_disbursements_v2", "bank_account_id", "date"),
            ("fd_cash_movements", "bank_account_id", "movement_date"), ("bill_withholding_remittances", "bank_account_id", "remittance_date"),
            ("salary_tds_deposits", "bank_account_id", "deposit_date"),
            ("bg_charges", "bank_account_id", "charge_date"), ("p2_receipts", "bank_account_id", "receipt_date"),
            ("other_income", "bank_account_id", "income_date"), ("expenses", "bank_account_id", "expense_date"),
            ("salary_payments", "bank_account_id", "payment_date"), ("loan_payments_v2", "bank_account_id", "date")],
        "wallet": [("roznamcha_entries", "wallet_id", "entry_date")],
        "party": [("bills", "party_id", "bill_date"), ("payments", "party_id", "payment_date")],
        "loan": [("loan_disbursements_v2", "loan_id", "date"), ("loan_payments_v2", "loan_id", "date")],
        "fd": [("fd_cash_movements", "fd_id", "movement_date")],
        "stock": [("stock_transactions", "items.item_id", "txn_date")],
    }
    dates = []
    for collection, field, when in specs.get(kind, []):
        query = {"company_id": cid, field: source_id}
        if collection == "fd_master":
            query["funding_basis"] = {"$nin": ["record_only", "opening_balance"]}
        if collection == "roznamcha_entries":
            query["source_rejected"] = {"$ne": True}   # a Rejected wallet line is no activity
        if kind in ("party", "stock") and site_id:
            query["site_id"] = site_id
        if kind == "stock":
            query["items.wp_stage_id"] = stage_id
        row = await db[collection].find_one(counting_for(collection, query), {"_id": 0, when: 1}, sort=[(when, 1)])
        if row and row.get(when):
            dates.append(row[when])
    return min(dates) if dates else None