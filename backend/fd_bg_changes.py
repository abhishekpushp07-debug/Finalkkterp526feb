"""FD / BG owner rules of 2026-12-01: a new BG needs a free FD of its own site (any bank), a BG Purpose,
and FD / BG Edit and Delete. Every edit goes back to Checking; a delete keeps the full record in fd_bg_deleted
(Checking + history) and takes the entry out of every list and total."""
import re
import uuid
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import db, create_audit_log
from control_sources import today_ist
from deposit_positions import deposit_position, lien_total
from ledger_periods import validate_period
from material_movements import valid_site
from payment_sources import payment_bank
from source_corrections import recheck_update
from supplier_settlement import money
from transaction_queries import assert_site_access
from rejected_rule import counting

ARCHIVE = "fd_bg_deleted"
PURPOSE_SEEDS = (("tender", "Tender"), ("performance_guarantee", "Performance Guarantee"), ("apg", "APG"),
                 ("material_advance", "Material Advance"), ("retention_swap", "Retention Swap"), ("others", "Others"))
NO_FREE_FD = "Is site par koi khaali FD nahi hai. Pehle FD banaiye"


def _now():
    return datetime.now(timezone.utc).isoformat()


def _key(name):
    return " ".join((name or "").split()).casefold()


# ── BG Purposes ──────────────────────────────────────────────────────────────

async def ensure_purposes(cid):
    """The six purposes every company starts with, in this order; a renamed or deleted one is never brought back."""
    if await db.bg_purposes.count_documents({"company_id": cid, "seed_key": {"$exists": True}}, limit=len(PURPOSE_SEEDS)) >= len(PURPOSE_SEEDS):
        return
    now = _now()
    for order, (seed, name) in enumerate(PURPOSE_SEEDS, start=1):
        doc = {"id": str(uuid.uuid4()), "company_id": cid, "name": name, "name_key": _key(name), "sort_order": order,
               "is_others": seed == "others", "status": "active", "created_by": "system", "created_at": now, "updated_at": now}
        await db.bg_purposes.update_one({"company_id": cid, "seed_key": seed}, {"$setOnInsert": doc}, upsert=True)


async def list_purposes(cid):
    await ensure_purposes(cid)
    return await db.bg_purposes.find({"company_id": cid, "status": "active"}, {"_id": 0}).sort([("sort_order", 1), ("name", 1)]).to_list(500)


async def purpose_fields(cid, purpose_id, note, required):
    """purpose_id / purpose_name / purpose_note of a BG; "Others" needs a short note."""
    if not purpose_id:
        if required:
            raise HTTPException(400, "Choose the BG Purpose")
        return {}
    purpose = await db.bg_purposes.find_one({"company_id": cid, "id": purpose_id, "status": "active"}, {"_id": 0})
    if not purpose:
        raise HTTPException(400, "BG Purpose not found or deleted")
    note = " ".join((note or "").split())
    if purpose.get("is_others") and not note:
        raise HTTPException(400, "Write a short note for Others")
    return {"purpose_id": purpose["id"], "purpose_name": purpose["name"], "purpose_note": note or None}


async def assert_purpose_name(cid, name, exclude_id=None):
    clean = " ".join((name or "").split())
    if not clean:
        raise HTTPException(400, "Write the purpose name")
    query = {"company_id": cid, "status": {"$ne": "deleted"}, "$or": [{"name_key": _key(clean)}, {"name": {"$regex": f"^\\s*{re.escape(clean)}\\s*$", "$options": "i"}}]}
    if exclude_id:
        query["id"] = {"$ne": exclude_id}
    if await db.bg_purposes.find_one(query, {"_id": 0, "id": 1}):
        raise HTTPException(409, f"'{clean}' purpose already exists")
    return clean


# ── Free FD for a BG ─────────────────────────────────────────────────────────

async def free_fds(user, site_id, bg_id=None):
    """Running FDs of this site, any bank, that no running BG uses (one FD backs one BG). Record-only FDs come too, marked."""
    assert_site_access(user, site_id)
    cid = user["company_id"]
    taken = {b["linked_fd_id"] for b in await db.bg_master.find(counting({"company_id": cid, "linked_fd_id": {"$nin": [None, ""]}, "status": {"$ne": "CLOSED"}, **({"id": {"$ne": bg_id}} if bg_id else {})}),
                                                                 {"_id": 0, "linked_fd_id": 1}).to_list(20000)}
    rows = await db.fd_master.find(counting({"company_id": cid, "site_id": site_id, "status": "ACTIVE", "id": {"$nin": list(taken)}}),
                                   {"_id": 0, "id": 1, "fd_number": 1, "bank_name": 1, "bank_account_id": 1, "principal_amount": 1, "principal_remaining": 1,
                                    "funding_basis": 1, "start_date": 1, "maturity_date": 1, "site_id": 1}).sort("start_date", -1).to_list(2000)
    for r in rows:
        r["record_only"] = r.get("funding_basis") == "record_only"
    return rows


async def checked_fd(user, fd_id, site_id, issue_date, lien_amount, bg_id=None):
    """The FD a BG may stand on, and the lien it holds."""
    cid = user["company_id"]
    fd = await db.fd_master.find_one(counting({"id": fd_id, "company_id": cid, "status": "ACTIVE"}), {"_id": 0})
    if not fd:
        raise HTTPException(400, "Linked FD not found or not active")
    assert_site_access(user, fd["site_id"])
    if fd["site_id"] != site_id:
        raise HTTPException(409, "FD and BG must be of the same site")
    other = await db.bg_master.find_one(counting({"company_id": cid, "linked_fd_id": fd_id, "status": {"$ne": "CLOSED"}, **({"id": {"$ne": bg_id}} if bg_id else {})}), {"_id": 0, "bg_number": 1})
    if other:
        raise HTTPException(409, f"This FD already backs BG {other.get('bg_number')}: one FD backs only one BG")
    if issue_date < fd["start_date"]:
        raise HTTPException(400, "Guarantee cannot predate its linked FD")
    lien = lien_amount if lien_amount is not None else fd["principal_amount"]
    if money(lien) != lien or lien + await lien_total(fd, exclude_bg=bg_id) > (await deposit_position(fd))["principal_remaining"]:
        raise HTTPException(409, "Linked collateral exceeds remaining unpledged FD principal")
    return fd, lien


# ── Archive (delete keeps everything) ────────────────────────────────────────

async def archive(user, source, doc, reason, label, ref, amount, party):
    now = _now()
    row = {"id": str(uuid.uuid4()), "company_id": user["company_id"], "source": source, "source_id": doc["id"], "entry_label": label,
           "ref": ref, "amount": amount, "site_id": doc.get("site_id"), "site_name": doc.get("site_name"), "party_name": party,
           "delete_date": today_ist(), "delete_reason": reason, "deleted_by_name": user.get("name"), "record": doc,
           "checked_status": "unchecked", "created_by": user["id"], "created_by_name": user.get("name"), "created_at": now, "updated_at": now}
    await db[ARCHIVE].insert_one(row)
    return row


def _reason(text):
    reason = " ".join((text or "").split())
    if len(reason) < 3:
        raise HTTPException(400, "Write the reason for delete")
    return reason


# ── FD ───────────────────────────────────────────────────────────────────────

async def _running_fd(user, fd_id):
    fd = await db.fd_master.find_one({"id": fd_id, "company_id": user["company_id"]}, {"_id": 0})
    if not fd:
        raise HTTPException(404, "FD not found")
    assert_site_access(user, fd["site_id"])
    return fd


async def edit_fd(fd_id, req, user):
    cid = user["company_id"]
    fd = await _running_fd(user, fd_id)
    if fd.get("status") != "ACTIVE":
        raise HTTPException(409, "Only a running FD can be edited")
    validate_period(req.start_date, req.maturity_date)
    if money(req.principal_amount) != req.principal_amount:
        raise HTTPException(400, "FD principal must use at most two decimal places")
    site = await valid_site(user, req.site_id)
    await payment_bank(user, False, req.bank_account_id)
    if await db.fd_master.find_one({"company_id": cid, "bank_account_id": req.bank_account_id, "fd_number": req.fd_number, "id": {"$ne": fd_id}}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This FD number already exists at this bank")
    basis = fd.get("funding_basis") or "funded"
    if req.funding_basis == "opening_balance" and basis != "opening_balance":
        raise HTTPException(400, "Only Opening Balances can make an opening FD")
    money_change = (req.principal_amount != fd["principal_amount"] or req.funding_basis != basis or req.start_date != fd["start_date"]
                    or req.bank_account_id != fd["bank_account_id"] or req.site_id != fd["site_id"])
    if money_change and fd.get("funding_basis") == "opening_balance":
        raise HTTPException(409, "This FD came from Opening Balances: change its amount, bank, site or date there")
    position = await deposit_position(fd)
    if money_change and position["movements"]:
        raise HTTPException(409, "This FD already has a release: its amount, type, bank, site and start date cannot be edited")
    bgs = await db.bg_master.find(counting({"company_id": cid, "linked_fd_id": fd_id}), {"_id": 0, "bg_number": 1, "issue_date": 1, "status": 1}).to_list(50)
    if bgs and req.site_id != fd["site_id"]:
        raise HTTPException(409, f"This FD backs BG {', '.join(b['bg_number'] for b in bgs)}: FD and BG must stay on the same site")
    running = [b for b in bgs if b.get("status") == "ACTIVE"]
    if any(req.start_date > b["issue_date"] for b in running):
        raise HTTPException(409, "FD start date cannot be after its BG's issue date")
    if running and money(req.principal_amount - position["principal_released"]) < await lien_total(fd):
        raise HTTPException(409, "FD principal cannot go below the collateral its BG holds")
    bank = await db.bank_accounts.find_one({"id": req.bank_account_id, "company_id": cid}, {"_id": 0, "bank_name": 1})
    update = {"site_id": req.site_id, "site_name": site["name"], "bank_account_id": req.bank_account_id, "bank_name": (bank or {}).get("bank_name", ""),
              "fd_number": req.fd_number, "principal_amount": req.principal_amount,
              "principal_remaining": req.principal_amount if not position["movements"] else fd.get("principal_remaining"),
              "start_date": req.start_date, "maturity_date": req.maturity_date, "interest_rate": req.interest_rate,
              "maturity_amount": req.maturity_amount or req.principal_amount, "notes": req.notes}
    if req.funding_basis != basis:
        update["funding_basis"] = req.funding_basis
    await db.fd_master.update_one({"id": fd_id, "company_id": cid}, recheck_update(update))
    await create_audit_log(cid, "fd", fd_id, "edit", user["id"], user["name"], before_data=fd, after_data={**fd, **update})
    return {"message": "FD updated · sent to Checking", "fd": {**fd, **update, "checked_status": "unchecked"}}


async def delete_fd(fd_id, req, user):
    cid = user["company_id"]
    reason = _reason(req.reason)
    fd = await _running_fd(user, fd_id)
    if fd.get("status") != "ACTIVE" or (await deposit_position(fd))["movements"]:
        raise HTTPException(409, "This FD is broken, closed or released: it cannot be deleted")
    if fd.get("funding_basis") == "opening_balance":
        raise HTTPException(409, "This FD came from Opening Balances: remove it there")
    linked = await db.bg_master.find({"company_id": cid, "linked_fd_id": fd_id}, {"_id": 0, "bg_number": 1}).to_list(20)
    if linked:
        raise HTTPException(409, f"This FD is linked to BG {', '.join(b['bg_number'] for b in linked)}. First change that BG's FD")
    row = await archive(user, "fd_master", fd, reason, "FD delete", fd.get("fd_number"), fd.get("principal_amount"), fd.get("bank_name"))
    await db.fd_master.delete_one({"id": fd_id, "company_id": cid})
    await create_audit_log(cid, "fd", fd_id, "delete", user["id"], user["name"], before_data=fd, after_data={"deleted": True, "reason": reason, "archive_id": row["id"]})
    return {"message": "FD deleted · kept in history and sent to Checking", "archive_id": row["id"]}


# ── BG ───────────────────────────────────────────────────────────────────────

async def _running_bg(user, bg_id):
    bg = await db.bg_master.find_one({"id": bg_id, "company_id": user["company_id"]}, {"_id": 0})
    if not bg:
        raise HTTPException(404, "BG not found")
    assert_site_access(user, bg["site_id"])
    return bg


async def edit_bg(bg_id, req, user):
    cid = user["company_id"]
    bg = await _running_bg(user, bg_id)
    if bg.get("status") != "ACTIVE":
        raise HTTPException(409, "Only a running BG can be edited")
    validate_period(req.issue_date, req.expiry_date)
    site = await valid_site(user, req.site_id)
    await payment_bank(user, False, req.bank_account_id)
    if money(req.bg_amount) != req.bg_amount:
        raise HTTPException(400, "Guarantee amount must use at most two decimal places")
    if await db.bg_master.find_one({"company_id": cid, "bank_account_id": req.bank_account_id, "bg_number": req.bg_number, "id": {"$ne": bg_id}}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This guarantee number already exists at this bank")
    charges = await db.bg_charges.find(counting({"company_id": cid, "bg_id": bg_id}), {"_id": 0, "charge_date": 1}).to_list(1000)
    if charges and req.site_id != bg["site_id"]:
        raise HTTPException(409, "This BG has charges: its site cannot be changed")
    if charges and req.issue_date > min(c["charge_date"] for c in charges):
        raise HTTPException(409, "Issue date cannot be after this BG's first charge")
    if bg.get("linked_fd_id") and not req.linked_fd_id:
        raise HTTPException(400, "Linked FD is required")
    collateral_change = req.linked_fd_id != bg.get("linked_fd_id") or (req.linked_fd_id and req.lien_amount is not None and req.lien_amount != bg.get("lien_amount"))
    if collateral_change and await db.bg_lien_events.find_one({"company_id": cid, "bg_id": bg_id}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This BG's collateral was changed by a dated correction: use 'Change pledged FD collateral'")
    lien = 0
    if req.linked_fd_id:
        _, lien = await checked_fd(user, req.linked_fd_id, req.site_id, req.issue_date, req.lien_amount, bg_id)
    elif req.lien_amount:
        raise HTTPException(400, "Collateral amount needs a linked FD")
    purpose = await purpose_fields(cid, req.purpose_id, req.purpose_note, required=bool(bg.get("purpose_id")))
    bank = await db.bank_accounts.find_one({"id": req.bank_account_id, "company_id": cid}, {"_id": 0, "bank_name": 1})
    update = {"site_id": req.site_id, "site_name": site["name"], "bg_number": req.bg_number, "bank_account_id": req.bank_account_id,
              "bank_name": (bank or {}).get("bank_name", ""), "beneficiary_name": req.beneficiary_name, "bg_amount": req.bg_amount,
              "issue_date": req.issue_date, "expiry_date": req.expiry_date, "linked_fd_id": req.linked_fd_id or None, "lien_amount": lien,
              "notes": req.notes, **purpose}
    await db.bg_master.update_one({"id": bg_id, "company_id": cid}, recheck_update(update))
    if bg.get("linked_fd_id") != update["linked_fd_id"]:
        if bg.get("linked_fd_id"):
            await db.fd_master.update_one({"id": bg["linked_fd_id"], "company_id": cid}, {"$pull": {"linked_bg_ids": bg_id}})
        if update["linked_fd_id"]:
            await db.fd_master.update_one({"id": update["linked_fd_id"], "company_id": cid}, {"$addToSet": {"linked_bg_ids": bg_id}})
    await create_audit_log(cid, "bg", bg_id, "edit", user["id"], user["name"], before_data=bg, after_data={**bg, **update})
    return {"message": "BG updated · sent to Checking", "bg": {**bg, **update, "checked_status": "unchecked"}}


async def delete_bg(bg_id, req, user):
    cid = user["company_id"]
    reason = _reason(req.reason)
    bg = await _running_bg(user, bg_id)
    if bg.get("status") != "ACTIVE":
        raise HTTPException(409, "This BG is closed: it cannot be deleted")
    if bg.get("total_charges") or await db.bg_charges.find_one({"company_id": cid, "bg_id": bg_id}, {"_id": 0, "id": 1}):
        raise HTTPException(409, "This BG has charges: it cannot be deleted")
    row = await archive(user, "bg_master", bg, reason, "BG delete", bg.get("bg_number"), bg.get("bg_amount"), bg.get("beneficiary_name"))
    await db.bg_master.delete_one({"id": bg_id, "company_id": cid})
    if bg.get("linked_fd_id"):
        await db.fd_master.update_one({"id": bg["linked_fd_id"], "company_id": cid}, {"$pull": {"linked_bg_ids": bg_id}})
    await create_audit_log(cid, "bg", bg_id, "delete", user["id"], user["name"], before_data=bg, after_data={"deleted": True, "reason": reason, "archive_id": row["id"]})
    return {"message": "BG deleted · kept in history and sent to Checking", "archive_id": row["id"]}
