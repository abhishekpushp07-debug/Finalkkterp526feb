"""FD source positions; dated principal, cash, income and loss stay distinct."""
from fastapi import HTTPException
from deps import db
from supplier_settlement import money
from opening_contracts import opening_signed
from rejected_rule import counting


async def deposit_position(fd, as_of=None):
    query = {"company_id": fd["company_id"], "fd_id": fd["id"]}
    if as_of:
        query["movement_date"] = {"$lte": as_of}
    rows = await db.fd_cash_movements.find(counting(query), {"_id": 0}).sort([("movement_date", 1), ("created_at", 1)]).limit(1001).to_list(1001)
    if len(rows) > 1000:
        raise HTTPException(409, "Deposit history exceeds the review batch; no truncated balance returned")
    effective = not as_of or fd["start_date"] <= as_of
    principal = (opening_signed(fd, as_of) if fd.get("funding_basis") == "opening_balance" else money(fd["principal_amount"])) if effective else 0
    released = money(sum(r.get("principal_returned", 0) for r in rows))
    return {"funding_basis": fd.get("funding_basis", "legacy_funded_assumption"),
            "recorded_principal": principal, "principal_released": released,
            "principal_remaining": money(principal - released),
            "cash_received": money(sum(r.get("amount", 0) for r in rows)),
            "interest_received": money(sum(r.get("interest_received", 0) for r in rows)),
            "principal_loss": money(sum(r.get("principal_loss", 0) for r in rows)), "movements": rows}


async def lien_total(fd, exclude_bg=None):
    query = {"company_id": fd["company_id"], "linked_fd_id": fd["id"], "status": "ACTIVE"}
    if exclude_bg:
        query["id"] = {"$ne": exclude_bg}
    rows = await db.bg_master.find(counting(query), {"_id": 0, "lien_amount": 1}).limit(1001).to_list(1001)
    if len(rows) > 1000:
        raise HTTPException(409, "Review the linked guarantees before changing collateral")
    return money(sum(r.get("lien_amount", fd["principal_amount"]) for r in rows))