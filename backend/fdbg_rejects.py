"""Phase 3 FD / BG (owner rule): a final Rejected FD, FD release / closure, BG or BG charge counts nowhere (bank, FD asset, BG exposure,
FD lien, site cost, profit, CA / Tally). A Rejected release's interest (fd_income) and a Rejected charge's site expense (bg_expenses) follow it.
A reversed release is not Rejected (its reversal already cancels it); only the FD's latest standing release waits for a final Reject.
A Rejected FD / BG is fixed by Edit; a BG's charges are its own entries (bank money paid) and stand on their own decision.
A Rejected "BG close" never happened: the BG runs again and goes back to Checking (as a Rejected P2 deal cancel does)."""
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import create_audit_log, db
from rejected_rule import REJECTED, counting, counts
from supplier_settlement import money

MODULES = ("fd_master", "fd_cash_movements", "bg_master", "bg_charges")
MIRROR = {"fd_cash_movements": ("fd_income", "source_cash_movement_id"), "bg_charges": ("bg_expenses", "bg_charge_id")}
UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "",
           "open_count": "", "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}
WAITS = "isliye final Reject tab tak rukta hai"
REVERSED = ("Yeh FD release reverse ho chuki hai, isliye pehle hi hisaab se bahar hai. Reject nahi hoti: Approve kariye. "
            "Reverse galat ho to us reversal entry ko Reject kariye.")
LATER = f"Is FD ki baad wali entry khadi hai, {WAITS}. Pehle baad wali entry Reject ya Reverse kariye."
LIEN = f"Is reversal ke bina FD me BG ki giravi (lien) jitna paisa nahi bachta, {WAITS}. Pehle BG ki FD / lien theek kariye."
FD_MOVES = f"Is FD ki release / closure khadi hai, {WAITS}. Pehle woh entry Reject ya Reverse kariye."
FD_OPENING = "Yeh FD Opening Balances se aayi hai: use wahin theek kariye (yahan Reject nahi hoti)."
CLOSE_TAKEN = f"BG band hone ke baad uski FD khaali nahi rahi, {WAITS}. Pehle FD khaali kariye."
REJECTED_FD = "Reject hui FD hisaab se bahar hai: release / close nahi hoti. Sudhaar ke liye Edit kariye."
REJECTED_BG = "Reject hui BG hisaab se bahar hai: band nahi hoti, naya charge nahi lagta. Sudhaar ke liye Edit kariye."


def stamp():
    return datetime.now(timezone.utc).isoformat()


def refuse_rejected(record, kind="fd"):
    if not counts(record):
        raise HTTPException(409, REJECTED_FD if kind == "fd" else REJECTED_BG)


async def _fd(cid, fd_id):
    return await db.fd_master.find_one({"company_id": cid, "id": fd_id}, {"_id": 0})


async def guard(user, module, entry, wanted, outcome):
    """Before Checking writes."""
    from deposit_positions import deposit_position, lien_total
    cid = user["company_id"]
    if module == "fd_cash_movements" and wanted == REJECTED and await db.fd_cash_movements.find_one(
            counting({"company_id": cid, "reverses_movement_id": entry["id"]}), {"_id": 0, "id": 1}):
        raise HTTPException(409, REVERSED)
    if outcome != REJECTED:
        return
    if module == "fd_cash_movements":
        fd = await _fd(cid, entry["fd_id"])
        position = await deposit_position(fd)
        if position["movements"] and position["movements"][-1]["id"] != entry["id"]:
            raise HTTPException(409, LATER)
        if entry.get("reverses_movement_id") and money(position["principal_remaining"] + (entry.get("principal_returned") or 0)) < await lien_total(fd):
            raise HTTPException(409, LIEN)
    elif module == "fd_master":
        if entry.get("funding_basis") == "opening_balance":
            raise HTTPException(409, FD_OPENING)
        if (await deposit_position(entry))["movements"]:
            raise HTTPException(409, FD_MOVES)
        bg = await db.bg_master.find_one(counting({"company_id": cid, "linked_fd_id": entry["id"], "status": {"$ne": "CLOSED"}}), {"_id": 0, "bg_number": 1})
        if bg:
            raise HTTPException(409, f"Yeh FD BG {bg.get('bg_number')} ke peeche giravi hai, {WAITS}. Pehle BG ki FD badliye ya BG band kariye.")
    elif module == "bg_master" and entry.get("status") == "CLOSED" and entry.get("linked_fd_id"):
        fd = await db.fd_master.find_one(counting({"company_id": cid, "id": entry["linked_fd_id"], "status": "ACTIVE"}), {"_id": 0})
        other = fd and await db.bg_master.find_one(counting({"company_id": cid, "linked_fd_id": fd["id"], "status": {"$ne": "CLOSED"},
                                                             "id": {"$ne": entry["id"]}}), {"_id": 0, "id": 1})
        if not fd or other:
            raise HTTPException(409, CLOSE_TAKEN)
        lien = money(entry["lien_amount"] if entry.get("lien_amount") is not None else fd.get("principal_amount") or 0)
        if lien + await lien_total(fd, exclude_bg=entry["id"]) > (await deposit_position(fd))["principal_remaining"]:
            raise HTTPException(409, CLOSE_TAKEN)


async def follow(user, module, entry, outcome):
    """After the final decision: mirrors take it; a Rejected entry's FD / BG figures are counted again without it."""
    cid = user["company_id"]
    if module in MIRROR:
        collection, link = MIRROR[module]
        await db[collection].update_many({"company_id": cid, link: entry["id"]}, {"$set": {"checked_status": outcome, "updated_at": stamp()}})
    if outcome != REJECTED:
        return
    if module == "bg_charges":
        await recount_charges(cid, entry["bg_id"])
    elif module == "fd_cash_movements":
        await refresh_fd(cid, entry["fd_id"])
    elif module == "bg_master" and entry.get("status") == "CLOSED":
        await close_rejected(user, entry)


async def recount_charges(cid, bg_id):
    rows = await db.bg_charges.aggregate([{"$match": counting({"company_id": cid, "bg_id": bg_id})},
                                          {"$group": {"_id": None, "total": {"$sum": "$total_amount"}}}]).to_list(1)
    total = money(rows[0]["total"] if rows else 0)
    await db.bg_master.update_one({"company_id": cid, "id": bg_id}, {"$set": {"total_charges": total, "updated_at": stamp()}})
    return total


async def refresh_fd(cid, fd_id):
    """The FD's remaining principal, cash, interest, loss and status from its standing movements."""
    from deposit_positions import deposit_position
    fd = await _fd(cid, fd_id)
    position = await deposit_position(fd)
    last = position["movements"][-1] if position["movements"] else None
    closed = bool(last) and not position["principal_remaining"]
    update = {"principal_remaining": position["principal_remaining"], "amount_received": position["cash_received"],
              "interest_earned": position["interest_received"], "principal_loss": position["principal_loss"],
              "status": ("MATURED" if last["movement_date"] >= fd["maturity_date"] else "BROKEN") if closed else "ACTIVE",
              "close_date": last["movement_date"] if closed else None, "closure_cash_id": last["id"] if closed else None,
              "maturity_received": position["cash_received"] if closed else 0, "updated_at": stamp()}
    await db.fd_master.update_one({"company_id": cid, "id": fd_id}, {"$set": update})


async def close_rejected(user, bg):
    """A Rejected BG close never happened: the BG runs again (back in Checking as a BG); the close stays in its history."""
    cid, now = user["company_id"], stamp()
    decided = await db.bg_master.find_one({"company_id": cid, "id": bg["id"]}, {"_id": 0, "checker_comment": 1})
    record = {"closed_at": bg.get("closed_at"), "closed_by": bg.get("closed_by"), "reason": (decided or {}).get("checker_comment"),
              "rejected_by": user["id"], "rejected_by_name": user.get("name", ""), "rejected_at": now}
    await db.bg_master.update_one({"company_id": cid, "id": bg["id"]},
                                  {"$set": {"status": "ACTIVE", "checked_status": "unchecked", "updated_at": now},
                                   "$unset": {"closed_at": "", "closed_by": "", **UNCHECK}, "$push": {"rejected_closes": record}})
    await create_audit_log(cid, "bg", bg["id"], "close_rejected", user["id"], user.get("name", ""),
                           {"status": "CLOSED", "closed_at": bg.get("closed_at")}, {"status": "ACTIVE", **record})
