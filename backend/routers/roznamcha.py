"""
Roznamcha (Daily Cash Register) — The WALLET + TRANSFER + EXPENSE engine.

RULES:
- Wallets hold cash for Staff/Site/Office
- Transfers move cash between wallets (NOT expense)
- Only DEBIT entries marked as EXPENSE count as company cost
- Double-entry: every transfer creates matching CREDIT + DEBIT linked by transfer_id
"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime, timezone
from collections import defaultdict
import uuid

from deps import db, get_current_user, serialize_doc, get_next_number, create_audit_log
from wallet_sources import wallet_owner, get_wallet_source, balance_of, require_available, validate_cash, visible_wallet_query
from material_movements import valid_site
from ledger_periods import validate_period
from supplier_settlement import money
from transaction_queries import site_scope, assert_site_access
from wallet_ledger import read_wallet_ledger
from factory_cash import factory_wallet, can_see, unlinked_cash, link_existing
from wallet_spend_edit import WalletSpendEdit

router = APIRouter(prefix="/api/roznamcha", tags=["Roznamcha"])


# ═══════════════════════════════════════
# MODELS
# ═══════════════════════════════════════

class WalletCreate(BaseModel):
    wallet_type: str  # STAFF | SITE | OFFICE
    owner_id: str     # staff party_id, site_id, or "office"
    name: str
    opening_balance: float = Field(default=0, ge=0, allow_inf_nan=False)
    opening_date: Optional[str] = None


class TransferRequest(BaseModel):
    from_wallet_id: str
    to_wallet_id: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    entry_date: str
    narration: Optional[str] = None
    attachment: Optional[str] = None


class TransferEditRequest(TransferRequest):
    correction_reason: Optional[str] = Field(None, max_length=500)


class ExpenseDebitRequest(BaseModel):
    wallet_id: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    entry_date: str
    site_id: str  # expense MUST be allocated to a site
    paid_to_name: Optional[str] = None
    linked_party_id: Optional[str] = None
    linked_party_type: Optional[str] = None  # supplier/staff/labour/subcontractor/other
    category: Optional[str] = None  # legacy free category name
    # Owner rule 2026-11-22: "Kharch ka type" first — individual (any party, a real Payment) or a Kharch Category.
    spend_type: Optional[str] = None  # individual | category
    kharch_category_id: Optional[str] = None
    purpose: Optional[str] = None
    bill_ref: Optional[str] = None
    challan_ref: Optional[str] = None
    payment_mode: str = "cash"
    remarks: Optional[str] = None
    attachment: Optional[str] = None
    sc_deal_id: Optional[str] = None  # C5: money to a contractor may name his deal at this site (ledger only)
    payment_purpose: Optional[str] = None  # Phase 2.1: payment | advance | deposit, for money to a non-supplier party (payment_purpose.py)
    deposit_kind: Optional[str] = None


class AdjustmentRequest(BaseModel):
    wallet_id: str
    entry_type: str  # CREDIT or DEBIT
    amount: float = Field(gt=0, allow_inf_nan=False)
    entry_date: str
    reason: str


# ═══════════════════════════════════════
# WALLET CRUD
# ═══════════════════════════════════════

@router.post("/wallets")
async def create_wallet(req: WalletCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if req.wallet_type not in ("STAFF", "SITE", "OFFICE"):
        raise HTTPException(status_code=400, detail="wallet_type must be STAFF, SITE, or OFFICE")

    owner_name, owner_site = await wallet_owner(user, req.wallet_type, req.owner_id)
    validate_period(None, req.opening_date)
    if money(req.opening_balance) != req.opening_balance:
        raise HTTPException(400, "Opening cash must use at most two decimal places")

    wallet = {
        "id": str(uuid.uuid4()),
        "company_id": cid,
        "wallet_type": req.wallet_type,
        "owner_id": req.owner_id,
        "site_id": owner_site, "opening_date": req.opening_date or datetime.now(timezone.utc).date().isoformat(),
        "name": req.name or owner_name,
        "owner_name": owner_name,
        "currency": "INR",
        "opening_balance": req.opening_balance,
        "current_balance": req.opening_balance,
        "active": True,
        "created_by": user["id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    await db.roznamcha_wallets.insert_one(wallet)
    from wallet_access import is_boss
    if not is_boss(user):
        # the maker typed its opening cash, so they keep this one wallet (use + balance) until the owner changes it
        from deps import raw_db
        await raw_db.wallet_access.update_one({"company_id": cid, "user_id": user["id"]}, {
            "$addToSet": {"wallet_ids": wallet["id"], "balance_wallet_ids": wallet["id"]},
            "$set": {"id": f"{cid}:{user['id']}", "updated_at": wallet["created_at"]}}, upsert=True)
    await create_audit_log(cid, "roznamcha_wallet", wallet["id"], "create", user["id"], user["name"],
                           after_data={"name": wallet["name"], "type": req.wallet_type, "opening": req.opening_balance})
    return {"message": "Wallet created", "wallet": serialize_doc(wallet)}


@router.get("/wallets")
async def list_wallets(wallet_type: Optional[str] = None, active: Optional[bool] = True, include_inactive: bool = False,
                       user: dict = Depends(get_current_user)):
    q = await visible_wallet_query(user)
    if wallet_type:
        q["wallet_type"] = wallet_type
    if active is not None and not include_inactive:
        q["active"] = active
    wallets = await db.roznamcha_wallets.find(q, {"_id": 0}).sort("name", 1).to_list(500)
    from routers.wallet_alerts import decorate
    from wallet_access import shown, is_boss
    info = await decorate(user["company_id"], wallets)
    wallets = await shown(user, wallets)
    return {"wallets": wallets, **info, "low_count": sum(w["is_low"] for w in wallets), "can_manage_access": is_boss(user)}


@router.get("/wallets/{wallet_id}")
async def get_wallet(wallet_id: str, user: dict = Depends(get_current_user)):
    w = await get_wallet_source(user, wallet_id, active=False)
    from wallet_access import shown
    return {"wallet": (await shown(user, [w]))[0]}


@router.put("/wallets/{wallet_id}")
async def update_wallet(wallet_id: str, req: WalletCreate, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    w = await db.roznamcha_wallets.find_one({"id": wallet_id, "company_id": cid}, {"_id": 0})
    if not w:
        raise HTTPException(status_code=404, detail="Wallet not found")
    await get_wallet_source(user, wallet_id, active=False)
    if req.wallet_type != w["wallet_type"] or req.owner_id != w["owner_id"] or req.opening_balance != w["opening_balance"]:
        raise HTTPException(409, "Wallet ownership and opening cash are immutable; use an audited adjustment")
    await db.roznamcha_wallets.update_one({"id": wallet_id}, {"$set": {
        "name": req.name, "wallet_type": req.wallet_type, "owner_id": req.owner_id,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }})
    return {"message": "Wallet updated"}


@router.put("/wallets/{wallet_id}/toggle")
async def toggle_wallet(wallet_id: str, with_balance: bool = False, user: dict = Depends(get_current_user)):
    """Disable / enable a wallet. Owner / Super Admin may disable one that still holds cash (with_balance=true); everyone else only an empty one."""
    from wallet_access import is_boss
    cid = user["company_id"]
    w = await get_wallet_source(user, wallet_id, active=False)
    active, balance = w.get("active", True), await balance_of(w, cid)
    if active and w.get("is_factory_cash"):
        raise HTTPException(409, "Factory Cash Wallet cannot be disabled. Make another office wallet the Factory Cash Wallet first.")
    if balance != 0 and not is_boss(user):
        raise HTTPException(409, "Return or transfer the remaining cash before deactivating this wallet" if active
                            else "This wallet holds cash; only the Owner or Super Admin can enable it")
    if active and balance != 0 and not with_balance:
        raise HTTPException(409, f"This wallet holds ₹{balance:,.2f}. Return or transfer the remaining cash, or confirm to disable it with this balance (it will not count in total cash).")
    new_active = not active
    await db.roznamcha_wallets.update_one({"id": wallet_id, "company_id": cid}, {"$set": {"active": new_active, "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(cid, "roznamcha_wallet", wallet_id, "enable" if new_active else "disable", user["id"], user["name"],
                           before_data={"active": active}, after_data={"active": new_active, "name": w["name"], "balance_at_that_time": balance})
    return {"message": f"Wallet {'activated' if new_active else 'deactivated'}", "active": new_active}


@router.put("/wallets/{wallet_id}/factory-cash")
async def set_factory_cash(wallet_id: str, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if not user.get("is_admin"):
        raise HTTPException(403, "Only admin can choose the Factory Cash Wallet")
    w = await get_wallet_source(user, wallet_id)
    if w["wallet_type"] != "OFFICE":
        raise HTTPException(409, "Only an office cash wallet can be the Factory Cash Wallet")
    previous = await factory_wallet(cid)
    now = datetime.now(timezone.utc).isoformat()
    await db.roznamcha_wallets.update_many({"company_id": cid, "is_factory_cash": True, "id": {"$ne": wallet_id}},
                                           {"$set": {"is_factory_cash": False, "updated_at": now}})
    await db.roznamcha_wallets.update_one({"company_id": cid, "id": wallet_id}, {"$set": {"is_factory_cash": True, "updated_at": now}})
    await create_audit_log(cid, "roznamcha_wallet", wallet_id, "set_factory_cash", user["id"], user["name"],
                           before_data={"factory_wallet_id": (previous or {}).get("id")}, after_data={"factory_wallet_id": wallet_id})
    return {"message": f"{w['name']} now pays every cash payment"}


@router.get("/factory-cash")
async def factory_cash_status(user: dict = Depends(get_current_user)):
    w = await factory_wallet(user["company_id"])
    body = {"wallet": None, "balance": None, "unlinked": []}
    if w:
        body["wallet"] = {k: w.get(k) for k in ("id", "name", "active", "opening_date", "wallet_type")}
        from wallet_access import is_boss
        if is_boss(user) and can_see(user, w):
            body["balance"] = await balance_of(w, user["company_id"])
    if user.get("is_admin"):
        body["unlinked"] = [{k: v for k, v in r.items() if k != "doc"} for r in await unlinked_cash(user["company_id"])]
    return body


@router.post("/factory-cash/link-existing")
async def link_existing_cash(user: dict = Depends(get_current_user)):
    if not user.get("is_admin"):
        raise HTTPException(403, "Only admin can link earlier cash payments")
    if not await factory_wallet(user["company_id"]):
        raise HTTPException(409, "Set a Factory Cash Wallet in Wallet Setup before linking cash payments")
    linked = await link_existing(user)
    return {"message": f"{len(linked)} earlier cash entries linked", "linked": linked}


# ═══════════════════════════════════════
# HELPER: Recalculate wallet balance
# ═══════════════════════════════════════

async def _recalc_balance(wallet_id: str, company_id: str):
    """Recalculate wallet balance from opening + all entries."""
    w = await db.roznamcha_wallets.find_one({"id": wallet_id, "company_id": company_id}, {"_id": 0})
    if not w:
        return 0
    balance = await balance_of(w, company_id)
    await db.roznamcha_wallets.update_one({"id": wallet_id, "company_id": company_id}, {"$set": {"current_balance": balance}})
    return balance


# ═══════════════════════════════════════
# WALLET TRANSFER (Double-Entry)
# ═══════════════════════════════════════

@router.post("/transfer")
async def create_transfer(req: TransferRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    if req.from_wallet_id == req.to_wallet_id:
        raise HTTPException(status_code=400, detail="Cannot transfer to same wallet")

    src = await db.roznamcha_wallets.find_one({"id": req.from_wallet_id, "company_id": cid}, {"_id": 0})
    dst = await db.roznamcha_wallets.find_one({"id": req.to_wallet_id, "company_id": cid}, {"_id": 0})
    if not src:
        raise HTTPException(status_code=404, detail="Source wallet not found")
    if not dst:
        raise HTTPException(status_code=404, detail="Destination wallet not found")

    src = await get_wallet_source(user, req.from_wallet_id)
    dst = await get_wallet_source(user, req.to_wallet_id)
    from wallet_access import available_or_stop, balance_or_none
    await available_or_stop(user, src, req.amount, req.entry_date)
    validate_cash(req.amount, req.entry_date, dst)

    transfer_id = str(uuid.uuid4())
    entry_no = await get_next_number(cid, "roznamcha", "RZ")
    now = datetime.now(timezone.utc).isoformat()

    # Determine sub_type based on wallet types
    src_type = src["wallet_type"]
    dst_type = dst["wallet_type"]
    sub_type_map = {
        ("OFFICE", "STAFF"): "OFFICE_TO_STAFF",
        ("OFFICE", "SITE"): "OFFICE_TO_SITE",
        ("STAFF", "SITE"): "STAFF_TO_SITE",
        ("SITE", "STAFF"): "SITE_TO_STAFF",
        ("SITE", "SITE"): "SITE_TO_SITE",
        ("STAFF", "OFFICE"): "RETURN_TO_OFFICE",
        ("SITE", "OFFICE"): "RETURN_TO_OFFICE",
        ("STAFF", "STAFF"): "STAFF_TO_STAFF",
    }
    credit_sub = sub_type_map.get((src_type, dst_type), "WALLET_TRANSFER")

    # DEBIT from source
    debit_entry = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "entry_no": entry_no, "wallet_id": req.from_wallet_id,
        "wallet_name": src["name"], "wallet_type": src_type, "site_id": src.get("site_id"),
        "entry_type": "DEBIT", "sub_type": "WALLET_TRANSFER",
        "amount": req.amount, "entry_date": req.entry_date,
        "is_expense": False,  # transfers are NEVER expense
        "transfer_id": transfer_id,
        "counterparty_wallet_id": req.to_wallet_id,
        "counterparty_wallet_name": dst["name"],
        "narration": req.narration or f"Transfer to {dst['name']}",
        "attachment": req.attachment,
        "checked_status": "unchecked",
        "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now,
    }

    # CREDIT to destination
    credit_entry = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "entry_no": entry_no, "wallet_id": req.to_wallet_id,
        "wallet_name": dst["name"], "wallet_type": dst_type, "site_id": dst.get("site_id"),
        "entry_type": "CREDIT", "sub_type": credit_sub,
        "amount": req.amount, "entry_date": req.entry_date,
        "is_expense": False,
        "transfer_id": transfer_id,
        "counterparty_wallet_id": req.from_wallet_id,
        "counterparty_wallet_name": src["name"],
        "narration": req.narration or f"Received from {src['name']}",
        "attachment": req.attachment,
        "checked_status": "unchecked",
        "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now,
    }

    await db.roznamcha_entries.insert_one(debit_entry)
    await db.roznamcha_entries.insert_one(credit_entry)

    # Recalculate balances
    src_bal = await _recalc_balance(req.from_wallet_id, cid)
    dst_bal = await _recalc_balance(req.to_wallet_id, cid)

    await create_audit_log(cid, "roznamcha_transfer", transfer_id, "create", user["id"], user["name"],
                           after_data={"from": src["name"], "to": dst["name"], "amount": req.amount})

    return {
        "message": "Transfer successful",
        "transfer_id": transfer_id,
        "source_balance": await balance_or_none(user, src, src_bal),
        "destination_balance": await balance_or_none(user, dst, dst_bal),
    }


# ═══════════════════════════════════════
# EXPENSE DEBIT (Creates company expense)
# ═══════════════════════════════════════

@router.get("/transfer/{transfer_id}")
async def read_transfer(transfer_id: str, user: dict = Depends(get_current_user)):
    legs = await db.roznamcha_entries.find({"company_id": user["company_id"], "transfer_id": transfer_id, "source_module": None}, {"_id": 0}).to_list(3)
    debit = next((leg for leg in legs if leg["entry_type"] == "DEBIT"), None)
    credit = next((leg for leg in legs if leg["entry_type"] == "CREDIT"), None)
    if not debit or not credit:
        raise HTTPException(404, "Transfer not found")
    await get_wallet_source(user, debit["wallet_id"], active=False)
    note = debit.get("narration") or ""
    return {"transfer": {"transfer_id": transfer_id, "entry_no": debit.get("entry_no"), "from_wallet_id": debit["wallet_id"], "to_wallet_id": credit["wallet_id"],
            "amount": debit["amount"], "entry_date": debit["entry_date"], "narration": "" if note == f"Transfer to {credit['wallet_name']}" else note,
            "checked": "checked" in (debit.get("checked_status"), credit.get("checked_status")),
            "statuses": [debit.get("checked_status"), credit.get("checked_status")]}}


@router.put("/transfer/{transfer_id}")
async def edit_transfer(transfer_id: str, req: TransferEditRequest, user: dict = Depends(get_current_user)):
    from wallet_transfer_edit import edit_transfer as run
    return await run(transfer_id, req, user)


@router.post("/expense")
async def create_expense_debit(req: ExpenseDebitRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")

    wallet = await db.roznamcha_wallets.find_one({"id": req.wallet_id, "company_id": cid}, {"_id": 0})
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")

    wallet = await get_wallet_source(user, req.wallet_id)
    from daily_kharch import wallet_cash, kharch_category, require_remarks
    from wallet_access import balance_or_none
    site = await valid_site(user, req.site_id)
    site_name = site["name"]
    if req.payment_mode != "cash":
        raise HTTPException(409, "A cash wallet expense must use cash; bank expenses use their bank source")
    kharch_cat = None
    if req.spend_type == "individual":
        party = await db.parties.find_one({"id": req.linked_party_id, "company_id": cid}, {"_id": 0, "id": 1, "name": 1, "party_type": 1}) \
            if req.linked_party_id else None
        if not party:
            raise HTTPException(400, "Individual kharch me Parties master se party chuniye")
        req.linked_party_type, req.paid_to_name = party["party_type"], party["name"]
        if req.kharch_category_id:
            kharch_cat = await kharch_category(cid, req.kharch_category_id, "wallet", individual=True)
        req.category = kharch_cat["name"] if kharch_cat else "Individual"
    elif req.spend_type == "category":
        kharch_cat = await kharch_category(cid, req.kharch_category_id, "wallet")
        req.paid_to_name = " ".join((req.paid_to_name or "").split())
        if not req.paid_to_name:
            raise HTTPException(400, "Naam likhiye: kisko diya / kis cheez par kharch hua")
        require_remarks(req.remarks)
        req.category, req.linked_party_id, req.linked_party_type = kharch_cat["name"], None, None
    elif req.spend_type:
        raise HTTPException(400, "Kharch ka type individual ya category hona chahiye")
    elif not (req.paid_to_name or "").strip() or not (req.category or "").strip():
        raise HTTPException(400, "Paid to aur category zaroori hain")
    if req.linked_party_id and not await db.parties.find_one({"id": req.linked_party_id,
        "company_id": cid, "party_type": req.linked_party_type}, {"_id": 0, "id": 1}):
        raise HTTPException(400, "Expense party must match this company and party type")
    if req.linked_party_id:
        from kharcha_live import refuse_plain_lender_payment
        refuse_plain_lender_payment(req.linked_party_type)
    from payment_purpose import purpose_fields
    if not req.linked_party_id and req.payment_purpose not in (None, "payment"):
        raise HTTPException(400, "Advance / Jama sirf party ko diye paise par chunte hain")
    purpose = purpose_fields(req.linked_party_type, req.payment_purpose, req.deposit_kind) if req.linked_party_id else {}
    deal = {}
    if req.sc_deal_id:
        if not req.linked_party_id:
            raise HTTPException(400, "Deal sirf party ko diye paise par chunte hain")
        from sc_deal_ledger import pay_fields
        deal = await pay_fields(user, req.site_id, req.linked_party_id, req.sc_deal_id)
    await wallet_cash(user, wallet, req.amount, req.entry_date)

    entry_no = await get_next_number(cid, "roznamcha", "RZ")
    expense_id = str(uuid.uuid4())
    now = datetime.now(timezone.utc).isoformat()

    # 1. Create Roznamcha DEBIT entry (marked as expense)
    debit_entry = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "entry_no": entry_no, "wallet_id": req.wallet_id,
        "wallet_name": wallet["name"], "wallet_type": wallet["wallet_type"],
        "entry_type": "DEBIT", "sub_type": "EXPENSE",
        "amount": req.amount, "entry_date": req.entry_date,
        "is_expense": True,
        "expense_id": expense_id,
        "site_id": req.site_id, "site_name": site_name,
        "paid_to_name": req.paid_to_name,
        "linked_party_id": req.linked_party_id,
        "linked_party_type": req.linked_party_type,
        "category": req.category,
        "purpose": req.purpose,
        "payment_mode": req.payment_mode,
        "bill_ref": req.bill_ref,
        "challan_ref": req.challan_ref,
        "narration": req.remarks or f"Expense: {req.category} - {req.paid_to_name}",
        "attachment": req.attachment,
        **deal, **purpose,
        "checked_status": "unchecked",
        "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now,
    }
    await db.roznamcha_entries.insert_one(debit_entry)

    # 2. Create linked EXPENSE record (used by profit engine)
    expense_record = {
        "id": expense_id, "company_id": cid,
        "source": "roznamcha",
        "roznamcha_entry_id": debit_entry["id"],
        "wallet_id": req.wallet_id, "wallet_name": wallet["name"],
        "expense_date": req.entry_date,
        "site_id": req.site_id, "site_name": site_name,
        "amount": req.amount,
        "paid_to": req.paid_to_name,
        "party_id": req.linked_party_id,
        "party_type": req.linked_party_type or "other",
        "category": req.category,
        "purpose": req.purpose,
        "payment_mode": req.payment_mode,
        "bill_ref": req.bill_ref,
        "challan_ref": req.challan_ref,
        "remarks": req.remarks,
        "attachment": req.attachment,
        "spend_type": req.spend_type or ("individual" if req.linked_party_id else None),
        "kharch_category_id": kharch_cat["id"] if kharch_cat else None,
        **deal, **purpose,
        "checked_status": "unchecked",
        "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now,
    }
    await db.roznamcha_expenses.insert_one(expense_record)

    # 3. Recalculate wallet balance
    new_bal = await _recalc_balance(req.wallet_id, cid)

    await create_audit_log(cid, "roznamcha_expense", expense_id, "create", user["id"], user["name"],
                           after_data={"wallet": wallet["name"], "amount": req.amount, "category": req.category, "site": site_name})
    # 4. Money given to a party from a wallet is that party's real payment (ledger, Payments list, Checking).
    from wallet_payments import mirror_payment
    payment_id = await mirror_payment(cid, expense_record, debit_entry, actor=user)

    return {
        "message": "Payment ban gaya aur party ke ledger me jud gaya" if payment_id else "Expense recorded",
        "expense_id": expense_id,
        "payment_id": payment_id,
        "wallet_balance": await balance_or_none(user, wallet, new_bal),
    }


# ═══════════════════════════════════════
# ADJUSTMENT (Admin only)
# ═══════════════════════════════════════

@router.post("/adjustment")
async def create_adjustment(req: AdjustmentRequest, user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    if not user.get("is_admin"):
        raise HTTPException(status_code=403, detail="Only admin can create adjustments")
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    if req.entry_type not in ("CREDIT", "DEBIT"):
        raise HTTPException(status_code=400, detail="entry_type must be CREDIT or DEBIT")

    wallet = await db.roznamcha_wallets.find_one({"id": req.wallet_id, "company_id": cid}, {"_id": 0})
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    wallet = await get_wallet_source(user, req.wallet_id)
    validate_cash(req.amount, req.entry_date, wallet)
    if len(req.reason.strip()) < 3:
        raise HTTPException(400, "Adjustment needs an audit reason")
    if req.entry_type == "DEBIT":
        from wallet_access import available_or_stop
        await available_or_stop(user, wallet, req.amount, req.entry_date)

    entry_no = await get_next_number(cid, "roznamcha", "RZ")
    now = datetime.now(timezone.utc).isoformat()

    entry = {
        "id": str(uuid.uuid4()), "company_id": cid,
        "entry_no": entry_no, "wallet_id": req.wallet_id,
        "wallet_name": wallet["name"], "wallet_type": wallet["wallet_type"],
        "entry_type": req.entry_type, "sub_type": "ADJUSTMENT",
        "amount": req.amount, "entry_date": req.entry_date,
        "is_expense": False,
        "narration": f"Adjustment: {req.reason}",
        "checked_status": "unchecked",
        "created_by": user["id"], "created_by_name": user["name"],
        "created_at": now, "updated_at": now,
    }
    await db.roznamcha_entries.insert_one(entry)
    new_bal = await _recalc_balance(req.wallet_id, cid)
    await create_audit_log(cid, "roznamcha_adjustment", entry["id"], "create", user["id"], user["name"], after_data=serialize_doc(entry))
    from wallet_access import balance_or_none
    return {"message": "Adjustment recorded", "entry_id": entry["id"], "wallet_balance": await balance_or_none(user, wallet, new_bal)}


# ═══════════════════════════════════════
# LEDGER (Entries for a wallet)
# ═══════════════════════════════════════

@router.get("/ledger/{wallet_id}")
async def get_ledger(wallet_id: str, date_from: Optional[str] = None, date_to: Optional[str] = None,
                     page: int = Query(1, ge=1, le=200), limit: int = Query(100, ge=1, le=200), user: dict = Depends(get_current_user)):
    return await read_wallet_ledger(user, wallet_id, date_from, date_to, page, limit)


# ═══════════════════════════════════════
# EXPENSE LIST (for review/checking)
# ═══════════════════════════════════════

@router.get("/expenses")
async def list_expenses(
    site_id: Optional[str] = None,
    wallet_id: Optional[str] = None,
    category: Optional[str] = None,
    checked_status: Optional[str] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    page: int = Query(1, ge=1, le=200), limit: int = Query(50, ge=1, le=200),
    user: dict = Depends(get_current_user)
):
    validate_period(date_from, date_to)
    q = {"company_id": user["company_id"], **site_scope(user, site_id)}
    if wallet_id:
        q["wallet_id"] = wallet_id
    if category:
        q["category"] = category
    if checked_status and checked_status != "all":
        q["checked_status"] = checked_status
    if date_from:
        q["expense_date"] = {"$gte": date_from}
    if date_to:
        q.setdefault("expense_date", {})["$lte"] = date_to

    total = await db.roznamcha_expenses.count_documents(q)
    expenses = await db.roznamcha_expenses.find(q, {"_id": 0}).sort("expense_date", -1).skip((page - 1) * limit).limit(limit).to_list(limit)

    return {"expenses": expenses, "total": total, "page": page, "pages": (total + limit - 1) // limit}


@router.post("/expenses/{expense_id}/check")
async def check_expense(expense_id: str, status: str = "checked", user: dict = Depends(get_current_user)):
    cid = user["company_id"]
    entry = await db.roznamcha_expenses.find_one({"id": expense_id, "company_id": cid}, {"_id": 0})
    if not entry:
        raise HTTPException(404, "Expense not found")
    assert_site_access(user, entry["site_id"])
    if status not in ("checked", "rejected"):
        raise HTTPException(status_code=400, detail="Status must be 'checked' or 'rejected'")
    from maker_checker import assert_not_maker
    assert_not_maker(user, entry)
    import second_opinion
    stamp_now = datetime.now(timezone.utc).isoformat()
    fields, outcome = second_opinion.decide(entry, status, user, None, stamp_now)
    from wallet_spend_rejects import before_check, after_check
    await before_check(user, entry, status, outcome)
    r = await db.roznamcha_expenses.update_one({"id": expense_id, "company_id": cid, **second_opinion.unchanged(entry)}, {"$set": fields})
    if r.matched_count == 0:
        raise HTTPException(status_code=409, detail=second_opinion.RACE)
    # Also update the linked roznamcha entry
    await db.roznamcha_entries.update_one(
        {"expense_id": expense_id, "company_id": cid},
        {"$set": {"checked_status": outcome}}
    )
    from wallet_payments import sync_check
    await sync_check(cid, wallet_expense=entry, fields=fields)
    await after_check(user, entry, outcome)
    if r.matched_count == 0:
        raise HTTPException(status_code=404, detail="Expense not found")
    await create_audit_log(cid, "roznamcha_expense", expense_id, status, user["id"], user["name"],
                           before_data={"checked_status": entry.get("checked_status")}, after_data={"checked_status": outcome})
    return {"message": "Reject 2nd Opinion me gaya. Doosra checker faisla karega." if outcome == "flagged" else f"Expense {outcome}",
            "checked_status": outcome}


# ═══════════════════════════════════════
# EXPENSE CATEGORIES (for dropdown)
# ═══════════════════════════════════════

@router.get("/kharch-categories")
async def wallet_kharch_categories(user: dict = Depends(get_current_user)):
    """Kharch Category master entries ticked 'Wallet Spend me dikhe' (Diesel, Food, Mess, Petty, Site, Other + owner's own)."""
    from daily_kharch import list_categories, can_add_category
    return {"categories": await list_categories(user["company_id"], "wallet"), "can_add_category": can_add_category(user)}


class WalletSpendReverse(BaseModel):
    date: str
    reason: str = Field(min_length=3, max_length=500)


@router.put("/expenses/{expense_id}")
async def edit_wallet_spend(expense_id: str, req: WalletSpendEdit, user: dict = Depends(get_current_user)):
    from wallet_spend_edit import edit_wallet_spend as run
    return await run(expense_id, req, user)


@router.post("/expenses/{expense_id}/reverse")
async def reverse_wallet_spend(expense_id: str, req: WalletSpendReverse, user: dict = Depends(get_current_user)):
    """Galti = Reverse + nayi entry. Only the owner or an Edit right; every reverse stays in history."""
    from daily_kharch import can
    from source_corrections import SourceCorrection
    from wallet_expense_reversals import reverse_cash_expense
    if not can(user, "finance.roznamcha.edit"):
        raise HTTPException(403, "Reverse sirf owner ya Edit haq wale kar sakte hain")
    source = await db.roznamcha_expenses.find_one({"id": expense_id, "company_id": user["company_id"]}, {"_id": 0})
    if not source:
        raise HTTPException(404, "Wallet kharch nahi mila")
    assert_site_access(user, source.get("site_id"))
    return await reverse_cash_expense(source, SourceCorrection(action="reverse_expense", date=req.date, reason=req.reason), user)


@router.get("/wallet-links")
async def wallet_link_reports(user: dict = Depends(get_current_user)):
    """Owner's report: old wallet spends to a party that were joined to that party's ledger (after a backup)."""
    from wallet_payments import latest_reports
    if not (user.get("is_owner") or user.get("is_admin") or user.get("is_super_admin")):
        return {"reports": []}
    return {"reports": await latest_reports(user["company_id"])}


@router.get("/expense-categories")
async def get_expense_categories(user: dict = Depends(get_current_user)):
    return {
        "categories": [
            "Supplier Payment", "Labour Payment", "Staff Payment", "Transport",
            "Food", "Fuel", "Tools", "Daily Expense", "Repair",
            "Rent", "Equipment Hire", "Vehicle Hire", "Insurance",
            "Govt Fee", "Miscellaneous", "Other"
        ]
    }
