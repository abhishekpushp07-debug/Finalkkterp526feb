"""Kharch Category master (one list for Wallet Spend and Daily Kharch) and Daily Kharch paid only from a wallet.

Owner rules: Daily Kharch comes only from a person's / site's wallet (never bank, never the Factory Cash Wallet);
remarks are compulsory for party-less kharch; a correction is Reverse + a new entry, never an amount edit."""
import re
from datetime import datetime, timezone
from uuid import uuid5, NAMESPACE_URL

from fastapi import HTTPException

from deps import db, get_next_number, create_audit_log
from supplier_settlement import money
from rejected_rule import counting

DEFAULTS = ("Payment", "Diesel", "Food", "Mess", "Petty", "Site", "Other")
PAYMENT = "Payment"  # owner rule: only for Individual wallet spends (money given to a party); first and pre-selected there
SCOPES = {"wallet": "show_in_wallet", "daily_kharch": "show_in_daily_kharch"}


def stamp():
    return datetime.now(timezone.utc).isoformat()


def name_key(name):
    return " ".join((name or "").split()).lower()


def can(user, key):
    return bool(user.get("is_owner") or user.get("is_super_admin") or key in (user.get("permission_keys") or []))


def can_add_category(user):
    """Same right as POST /api/masters/expense-categories (route key, or the old master_item right for legacy users)."""
    return can(user, "masters.expense_category.create") or bool(
        user.get("legacy_access") and (user.get("is_admin") or "master_item" in (user.get("permissions") or [])))


async def ensure_defaults(cid):
    """Owner choice: every company starts with these seven in the Kharch master; more can be added, none is ever deleted."""
    if await db.expense_categories.count_documents({"company_id": cid, "kharch_default": True}, limit=len(DEFAULTS)) >= len(DEFAULTS):
        return
    from kharch_defaults import unmade_defaults
    adopt, make = await unmade_defaults(cid)
    for found in adopt:   # an owner-made head with the same name becomes the default; its own settings stay as he made them (R-BUG-477/518)
        await db.expense_categories.update_one({"company_id": cid, "id": found["id"]}, {"$set": {"kharch_default": True}})
    for doc in make:
        await db.expense_categories.update_one({"company_id": cid, "id": doc["id"]}, {"$setOnInsert": doc}, upsert=True)


def shaped(c):
    return {**c, "show_in_wallet": c.get("show_in_wallet", True), "show_in_daily_kharch": c.get("show_in_daily_kharch", True),
            "individual_only": bool(c.get("individual_only"))}


async def list_categories(cid, scope=None, include_inactive=False):
    query = {"company_id": cid, **({} if include_inactive else {"status": "active"})}
    rows = [shaped(c) for c in await db.expense_categories.find(query, {"_id": 0}).sort("name", 1).to_list(500)]
    if await db.expense_categories.count_documents({"company_id": cid, "kharch_default": True}, limit=len(DEFAULTS)) < len(DEFAULTS):   # R-BUG-491: shown, not saved
        from kharch_defaults import unmade_defaults
        rows = sorted(rows + [shaped(c) for c in (await unmade_defaults(cid))[1]], key=lambda c: c["name"])
    return [c for c in rows if not scope or c[SCOPES[scope]]]


async def assert_unique(cid, name, exclude_id=None):
    key = name_key(name)
    if not key:
        raise HTTPException(400, "Category ka naam likhiye")
    query = {"company_id": cid, "$or": [{"name_key": key}, {"name": {"$regex": f"^\\s*{re.escape(key)}\\s*$", "$options": "i"}}]}
    if exclude_id:
        query["id"] = {"$ne": exclude_id}
    if await db.expense_categories.find_one(query, {"_id": 0, "id": 1}):
        raise HTTPException(409, f"'{name.strip()}' naam ki category pehle se hai")
    return key


async def kharch_category(cid, category_id, scope, individual=False):
    if not category_id:
        raise HTTPException(400, "Kharch category chuniye")
    cat = await db.expense_categories.find_one({"company_id": cid, "id": category_id}, {"_id": 0})
    if not cat or cat.get("status", "active") != "active":
        raise HTTPException(400, "Kharch category nahi mili ya band hai")
    if not shaped(cat)[SCOPES[scope]]:
        raise HTTPException(409, f"'{cat['name']}' {'Wallet Spend' if scope == 'wallet' else 'Daily Kharch'} me chuni nahi ja sakti")
    if cat.get("individual_only") and not individual:
        raise HTTPException(409, f"'{cat['name']}' sirf Individual (party ko diya) wallet kharch me chunti hai")
    return cat


def require_remarks(remarks):
    if not (remarks or "").strip():
        raise HTTPException(400, "Remarks zaroori hain: bina party wale kharch me likhiye kya aur kyun")


async def wallet_cash(user, wallet, amount, when, exclude_id=None):
    """The wallet must hold this much cash on that date (and stay solvent for later entries), else the entry stops."""
    from wallet_sources import require_available
    if not wallet.get("active", True):
        raise HTTPException(409, f"{wallet['name']} band hai; pehle wallet chalu kariye")
    if when < (wallet.get("opening_date") or ""):
        raise HTTPException(409, f"{wallet['name']} {wallet['opening_date']} se shuru hota hai; usse pehle ki tareekh nahi chalegi")
    try:
        await require_available(user, wallet, money(amount), when, exclude_id)
    except HTTPException as exc:
        from wallet_access import sees_balance, SHORT
        if not await sees_balance(user, wallet):
            raise HTTPException(exc.status_code, SHORT) from None
        found = re.search(r"Available: (-?[\d.]+)", str(exc.detail))
        left = f" Us tareekh par wallet me bacha: ₹{float(found.group(1)):,.2f}." if found else ""
        raise HTTPException(exc.status_code, f"{wallet['name']} me itna paisa nahi hai.{left} Pehle wallet me paisa daaliye.") from None


async def spend_wallet(user, wallet_id, amount, when):
    """A person's / site's wallet that can pay this Daily Kharch on this date (never the Factory Cash Wallet)."""
    from wallet_sources import get_wallet_source
    if not wallet_id:
        raise HTTPException(400, "Daily Kharch sirf wallet se hota hai: kiske wallet se diya, chuniye")
    wallet = await get_wallet_source(user, wallet_id)
    if wallet.get("is_factory_cash"):
        raise HTTPException(409, "Factory Cash Wallet se Daily Kharch nahi hota; staff ya site ka wallet chuniye")
    await wallet_cash(user, wallet, amount, when)
    return wallet


async def wallet_kharch_fields(user, request):
    """Validated fields of a new Daily Kharch; the wallet leg is posted by factory_cash.prepare_cash."""
    if request.bank_account_id or request.is_cash is False:
        raise HTTPException(409, "Daily Kharch bank se nahi hota; wallet se kharch likhiye")
    paid_to = " ".join((request.paid_to or "").split())
    if not paid_to:
        raise HTTPException(400, "Naam likhiye: kisko diya / kis cheez par kharch hua")
    require_remarks(request.remarks)
    cat = await kharch_category(user["company_id"], request.kharch_category_id, "daily_kharch")
    wallet = await spend_wallet(user, request.wallet_id, money(request.amount), request.expense_date)
    return {"wallet_kharch": True, "wallet_id": wallet["id"], "wallet_name": wallet["name"], "kharch_category_id": cat["id"],
            "category": cat["name"], "paid_to": paid_to, "description": (request.description or "").strip() or paid_to,
            "party_id": None, "bank_account_id": None, "is_cash": True, "remarks": request.remarks.strip()}


async def kharch_edit(user, before, request):
    """Naam, site, category and remarks can be corrected (history keeps both); money, date and wallet only by Reverse.
    A Rejected Daily Kharch is fixed in full (owner 2026-12-05): its cash is already back in the wallet, so the wallet must hold the new rakam."""
    from rejected_rule import counts
    if before.get("reversal_id") or before.get("reverses_expense_id"):
        raise HTTPException(409, "Reverse hui Daily Kharch badli nahi jaati")
    fixing = not counts(before)
    if not fixing and (money(request.amount) != money(before["amount"]) or request.expense_date != before["expense_date"] or
                       (request.wallet_id and request.wallet_id != before.get("wallet_id"))):
        raise HTTPException(409, "Rakam, tareekh ya wallet badalna ho to yeh Daily Kharch Reverse karke nayi entry banaiye")
    paid_to = " ".join((request.paid_to or "").split())
    if not paid_to:
        raise HTTPException(400, "Naam likhiye: kisko diya / kis cheez par kharch hua")
    require_remarks(request.remarks)
    cat = await kharch_category(user["company_id"], request.kharch_category_id, "daily_kharch")
    fields = {"paid_to": paid_to, "description": (request.description or "").strip() or paid_to, "kharch_category_id": cat["id"],
              "category": cat["name"], "remarks": request.remarks.strip()}
    if fixing:
        if not await db.roznamcha_entries.find_one({"company_id": user["company_id"], "source_expense_id": before["id"], "sub_type": "CASH_PAYMENT"},
                                                   {"_id": 1}):
            raise HTTPException(409, "Is Daily Kharch ki wallet entry nahi mili; isse theek nahi kar sakte. Nayi entry banaiye.")
        wallet = await spend_wallet(user, request.wallet_id or before.get("wallet_id"), money(request.amount), request.expense_date)
        fields.update({"amount": money(request.amount), "expense_date": request.expense_date, "wallet_id": wallet["id"],
                       "wallet_name": wallet["name"], "cash_wallet_id": wallet["id"]})
    return fields


def wallet_kharch_options(source):
    return bool(source.get("wallet_kharch") and source.get("amount", 0) > 0 and not source.get("reverses_expense_id") and not source.get("reversal_id"))


async def reverse_daily_kharch(source, req, user):
    """Full reversal: a minus Daily Kharch + the same cash back into the same wallet; the original stays."""
    from source_corrections import dated
    from factory_cash import refresh_balance
    from kharch_rejects import guard_reverse
    cid = user["company_id"]
    guard_reverse(source, await db.expenses.find_one({"company_id": cid, "reverses_expense_id": source["id"]}, {"_id": 0, "checked_status": 1}))
    if not wallet_kharch_options(source):
        raise HTTPException(409, "Sirf wallet se bana, chalu Daily Kharch reverse hota hai")
    leg = await db.roznamcha_entries.find_one({"company_id": cid, "source_expense_id": source["id"], "sub_type": "CASH_PAYMENT"}, {"_id": 0})
    wallet = await db.roznamcha_wallets.find_one({"company_id": cid, "id": (leg or {}).get("wallet_id")}, {"_id": 0})
    amount = money(source["amount"])
    if not leg or money(leg["amount"]) != amount or not wallet:
        raise HTTPException(409, "Wallet ki entry aur Daily Kharch milte nahi; reverse nahi ho sakta")
    if not wallet.get("active", True):
        raise HTTPException(409, "Pehle wallet chalu kariye, phir reverse kariye")
    if req.amount is not None and money(req.amount) != amount:
        raise HTTPException(409, "Poora Daily Kharch reverse hota hai, aadha nahi")
    when = dated(req, max(source["expense_date"], leg["entry_date"]))
    now = stamp()
    rid = str(uuid5(NAMESPACE_URL, f"sitepe:{cid}:daily-kharch-reversal:{source['id']}"))
    eid = str(uuid5(NAMESPACE_URL, f"sitepe:{cid}:daily-kharch-credit:{source['id']}"))
    number = await get_next_number(cid, "expense", "REV")
    reversal = {**source, "id": rid, "expense_no": number, "expense_date": when, "amount": -amount, "reverses_expense_id": source["id"],
                "remarks": req.reason, "checked_status": "unchecked", "cash_wallet_id": wallet["id"], "cash_wallet_entry_id": eid,
                "attachments": [], "created_by": user["id"], "created_by_name": user.get("name", ""), "created_at": now, "updated_at": now}
    credit = {"id": eid, "company_id": cid, "entry_no": await get_next_number(cid, "roznamcha", "RZ"), "wallet_id": wallet["id"],
              "wallet_name": wallet["name"], "wallet_type": wallet["wallet_type"], "site_id": wallet.get("site_id"), "entry_type": "CREDIT",
              "sub_type": "CASH_PAYMENT_REVERSAL", "amount": amount, "entry_date": when, "is_expense": False, "source_module": "expenses",
              "source_expense_id": rid, "source_no": number, "source_site_id": source.get("site_id"), "reverses_entry_id": leg["id"],
              "narration": f"Daily Kharch {source.get('expense_no')} reversed: {req.reason}", "checked_status": "unchecked",
              "created_by": user["id"], "created_by_name": user.get("name", ""), "created_at": now, "updated_at": now}
    for field in ("_id", "checked_at", "checked_by", "opened_by", "first_opened_at", "reversal_id", "reversal_date", "page_session_id",
                  "checker_comment", "updated_by", "flagged_by", "flagged_at", "flag_reason", "open_count"):
        reversal.pop(field, None)
    await db.roznamcha_entries.insert_one(dict(credit))
    await db.expenses.insert_one(dict(reversal))
    await db.expenses.update_one({"company_id": cid, "id": source["id"]}, {"$set": {"reversal_id": rid, "reversal_date": when, "updated_at": now}})
    await refresh_balance(cid, wallet["id"])
    from materialization import rebuild_day
    await rebuild_day(cid, when)
    await create_audit_log(cid, "expense", source["id"], "reverse", user["id"], user.get("name", ""), before_data=source,
                           after_data={"reversal_id": rid, "entry_id": eid, "amount": amount, "date": when, "reason": req.reason})
    reversal.pop("_id", None)
    return {"message": "Daily Kharch reverse ho gaya; paisa wallet me wapas, purani entry jyon-ki-tyon", "reversal": reversal, "cash_entry_id": eid}


async def form_options(user):
    """What the Daily Kharch form offers: spendable wallets (not Factory Cash) and Daily Kharch categories."""
    from wallet_sources import visible_wallet_query, balance_of
    from wallet_access import sees_balance
    cid = user["company_id"]
    query = {**await visible_wallet_query(user), "active": True, "is_factory_cash": {"$ne": True}}
    show_cash = can(user, "finance.roznamcha.view")
    wallets = []
    for w in await db.roznamcha_wallets.find(query, {"_id": 0}).sort("name", 1).to_list(500):
        row = {k: w.get(k) for k in ("id", "name", "wallet_type", "site_id", "owner_name", "opening_date")}
        row["balance"] = await balance_of(w, cid) if show_cash and await sees_balance(user, w) else None
        wallets.append(row)
    return {"wallets": wallets, "categories": await list_categories(cid, "daily_kharch"),
            "can_add_category": can_add_category(user)}


async def kharch_report(user, date_from, date_to, site_ids, wallet_ids=None, category_ids=None):
    """Category Kharch Report: Daily Kharch (expenses) + Wallet Spend (roznamcha_expenses) under one Kharch Category list.

    Owner rule 2026-11-23: money given to a party from a wallet is a payment (card: payment tabs), so it is shown in its own
    block at the bottom and never inside the Kharch total."""
    from transaction_queries import site_scope
    from ledger_periods import validate_period
    from wallet_sources import visible_wallet_query
    from wallet_access import report_scope
    validate_period(date_from, date_to)
    cid = user["company_id"]
    scope = site_scope(user, ",".join(site_ids) if site_ids else None)
    when, by_wallet = {**({"$gte": date_from} if date_from else {}), **({"$lte": date_to} if date_to else {})}, {"wallet_id": {"$in": wallet_ids}} if wallet_ids else {}
    limit = await report_scope(user)   # R-BUG-614: Wallet Spend only from the person's ticked wallets (never Factory Cash), like Roznamcha Reports
    mine = None if limit is None else [w["id"] async for w in db.roznamcha_wallets.find({"company_id": cid, "id": {"$in": sorted(limit["use"])}, "is_factory_cash": {"$ne": True}}, {"_id": 0, "id": 1})]
    shown = [w for w in (wallet_ids or mine or []) if mine is None or w in mine]   # R-BUG-628: a wallet given for use only (no balance) = own spends, like its ledger
    spend_wallets = by_wallet if mine is None else {"$or": [{"wallet_id": {"$in": [w for w in shown if w in limit["balance"]]}}, {"wallet_id": {"$in": [w for w in shown if w not in limit["balance"]]}, "created_by": user["id"]}]}
    cats = {c["id"]: c for c in await list_categories(cid, include_inactive=True)}
    by_name = {name_key(c["name"]): c for c in cats.values()}
    rows = []
    if can(user, "finance.expense.view"):
        q = {"company_id": cid, "expense_type": {"$ne": "salary"}, "salary_payment_id": {"$exists": False}, "is_deleted": {"$ne": True},
             **scope, **by_wallet, **({"expense_date": when} if when else {})}
        for e in await db.expenses.find(counting(q), {"_id": 0, "id": 1, "expense_no": 1, "expense_date": 1, "category": 1, "kharch_category_id": 1,
                                            "amount": 1, "site_id": 1, "paid_to": 1, "description": 1, "wallet_name": 1, "remarks": 1,
                                            "checked_status": 1, "reverses_expense_id": 1}).to_list(None):
            rows.append({"source": "Daily Kharch", "source_id": e["id"], "ref": e.get("expense_no"), "date": e["expense_date"],
                         "category_id": e.get("kharch_category_id"), "category": e.get("category") or "Other", "amount": money(e.get("amount") or 0),
                         "site_id": e.get("site_id"), "paid_to": e.get("paid_to") or e.get("description") or "", "wallet": e.get("wallet_name") or "",
                         "remarks": e.get("remarks") or "", "checked_status": e.get("checked_status") or "unchecked",
                         "reversal": bool(e.get("reverses_expense_id")), "individual": False,
                         "link": f"/expenses/{e['id']}"})   # 5.6: a reversal opens itself; its page links the original
    if can(user, "finance.roznamcha.view"):
        q = {"company_id": cid, **scope, **spend_wallets, **({"expense_date": when} if when else {})}
        for e in await db.roznamcha_expenses.find(counting(q), {"_id": 0, "id": 1, "expense_date": 1, "category": 1, "kharch_category_id": 1,
                                                      "amount": 1, "site_id": 1, "paid_to": 1, "wallet_name": 1, "wallet_id": 1, "remarks": 1,
                                                      "checked_status": 1, "reverses_expense_id": 1, "spend_type": 1, "party_id": 1,
                                                      "roznamcha_entry_id": 1, "wallet_payment_id": 1}).to_list(None):
            rows.append({"source": "Wallet Spend", "source_id": e["id"], "ref": e.get("entry_no"), "date": e["expense_date"],
                         "category_id": e.get("kharch_category_id"), "category": e.get("category") or "Other", "amount": money(e.get("amount") or 0),
                         "site_id": e.get("site_id"), "paid_to": e.get("paid_to") or "", "wallet": e.get("wallet_name") or "",
                         "remarks": e.get("remarks") or "", "checked_status": e.get("checked_status") or "unchecked",
                         "reversal": bool(e.get("reverses_expense_id")), "individual": bool(e.get("party_id")),
                         "link": f"/roznamcha/ledger/{e.get('wallet_id')}?entry={e['id']}&date={e['expense_date']}"})
    entry_ids = [r["source_id"] for r in rows if r["source"] == "Wallet Spend"]
    if entry_ids:
        numbers = {x["expense_id"]: x.get("entry_no") async for x in db.roznamcha_entries.find(
            {"company_id": cid, "expense_id": {"$in": entry_ids}}, {"_id": 0, "expense_id": 1, "entry_no": 1})}
        for r in rows:
            if r["source"] == "Wallet Spend":
                r["ref"] = numbers.get(r["source_id"]) or r["ref"]
    sites = {s["id"]: s["name"] for s in await db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(None)}
    groups, payments = {}, []
    for r in rows:
        r["site_name"] = sites.get(r["site_id"], "")
        if r["individual"]:
            payments.append(r)
            continue
        cat = cats.get(r["category_id"]) or by_name.get(name_key(r["category"]))
        key = cat["id"] if cat else f"name:{name_key(r['category'])}"
        g = groups.setdefault(key, {"key": key, "category_id": cat["id"] if cat else None, "category": cat["name"] if cat else r["category"],
                                    "in_master": bool(cat), "daily_kharch": 0.0, "wallet_spend": 0.0, "total": 0.0, "entries": 0, "rows": [], "sites": {}})
        field = "daily_kharch" if r["source"] == "Daily Kharch" else "wallet_spend"
        site = g["sites"].setdefault(r["site_id"], {"site_id": r["site_id"], "site_name": r["site_name"] or "—", "daily_kharch": 0.0,
                                                    "wallet_spend": 0.0, "total": 0.0, "entries": 0})
        for bucket in (g, site):
            bucket[field] = money(bucket[field] + r["amount"])
            bucket["total"] = money(bucket["total"] + r["amount"])
            bucket["entries"] += 1
        g["rows"].append(r)
    order = lambda r: (r["date"], r["ref"] or "")  # noqa: E731
    options = sorted(({"key": g["key"], "name": g["category"]} for g in groups.values()), key=lambda c: c["name"].lower())
    out = sorted((g for g in groups.values() if not category_ids or g["key"] in category_ids), key=lambda g: (-g["total"], g["category"]))
    for g in out:
        g["rows"].sort(key=order, reverse=True)
        g["sites"] = sorted(g["sites"].values(), key=lambda s: (-s["total"], s["site_name"]))
    payments.sort(key=order, reverse=True)
    totals = {k: money(sum(g[k] for g in out)) for k in ("daily_kharch", "wallet_spend", "total")}
    wallets = await db.roznamcha_wallets.find(await visible_wallet_query(user), {"_id": 0, "id": 1, "name": 1, "wallet_type": 1}).sort("name", 1).to_list(500)
    return {"categories": out, "totals": {**totals, "entries": sum(g["entries"] for g in out)},
            "payments": {"total": money(sum(r["amount"] for r in payments)), "entries": len(payments), "rows": payments,
                         "note": "Wallet se kisi individual / supplier ko diya paisa. Kharch total me nahi juda: card par payment ke tabs me gina ja chuka hai."},
            "category_options": options, "wallet_options": wallets,
            "filters": {"date_from": date_from, "date_to": date_to, "site_ids": site_ids or [], "wallet_ids": wallet_ids or [],
                        "category_ids": category_ids or []},
            "basis": "Daily Kharch + Wallet Spend, dono ek hi Kharch Category list se. Reverse wali entry minus me dikhti hai."}
