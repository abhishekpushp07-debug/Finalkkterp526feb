"""Edit of an opening (owner 2026-12: "Har ek mein Edit button jodo").
A draft: everything but its kind / source. A posted opening: reference and notes always; the amount (and Dr / Cr) only where the
opening is one stored figure on its master (bank, wallet, party) — those masters are set again, a wallet may not go short on any day.
Other posted kinds and every posted date are corrected through their own module (their opening already became that module's entries).
An edit sends a posted opening back for verification."""
from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import create_audit_log, db
from opening_contracts import KINDS, OpeningDraft
from opening_posting import stamp, validate_post
from opening_rejects import repost, withdrawn
from supplier_settlement import money

MASTER_KINDS = ("bank", "wallet", "party")
DRAFT_FIELDS = ("site_id", "effective_date", "amount", "direction", "quantity", "wp_stage_id", "unit", "component", "retention_basis", "reference", "notes")
UNCHECK = {"checked_by": "", "checked_at": "", "checker_comment": "", "first_opened_at": "", "opened_by": "", "page_session_id": "", "open_count": "",
           "flagged_by": "", "flagged_at": "", "flag_reason": "", "flag_kind": "", "flagged_by_name": ""}


class OpeningEdit(BaseModel):
    site_id: str | None = None
    effective_date: str
    amount: float = Field(gt=0, allow_inf_nan=False)
    direction: str = "credit"
    quantity: float | None = None
    wp_stage_id: str | None = None
    unit: str | None = None
    component: str = "other"
    retention_basis: str = "earned"
    reference: str = Field(min_length=1, max_length=200)
    notes: str = Field(default="", max_length=1000)
    correction_reason: str = Field(default="", max_length=500)


async def wallet_low(cid, wallet, opening):
    rows = await db.roznamcha_entries.aggregate([
        {"$match": {"company_id": cid, "wallet_id": wallet["id"], "source_rejected": {"$ne": True}}},
        {"$group": {"_id": "$entry_date", "net": {"$sum": {"$cond": [{"$eq": ["$entry_type", "CREDIT"]}, "$amount", {"$multiply": ["$amount", -1]}]}}}},
        {"$sort": {"_id": 1}}], maxTimeMS=10000).to_list(None)
    running = low = money(opening)
    for row in rows:
        running = money(running + row["net"])
        low = min(low, running)
    return low


async def set_master(user, entry, new):
    """The master keeps exactly the edited opening figure (same fields post_native wrote)."""
    cid, kind = user["company_id"], entry["kind"]
    signed = -new["amount"] if kind in ("party", "bank") and new["direction"] == "debit" else new["amount"]
    source = await db[KINDS[kind]["collection"]].find_one({"company_id": cid, "id": entry["entity_id"]}, {"_id": 0})
    if not source or source.get("source_opening_balance_id") != entry["id"]:
        raise HTTPException(409, "This master's opening no longer belongs to this entry; it needs a reviewed reconciliation")
    fields = {"opening_balance": new["amount"], "opening_events": [{"source_id": entry["id"], "effective_date": entry["effective_date"], "amount": signed}],
              "updated_at": stamp()}
    if kind == "bank":
        fields["opening_balance"] = signed
    if kind == "party":
        fields["opening_balance_type"] = "dr" if signed < 0 else "cr"
    if kind == "wallet":
        before, after = await wallet_low(cid, source, source.get("opening_balance", 0)), await wallet_low(cid, source, new["amount"])
        if after < 0 and after < before:
            raise HTTPException(409, f"{source.get('name')} ka paisa aage kharch ho chuka hai: is opening se balance {after:.2f} ho jayega")
        fields["current_balance"] = money(source.get("current_balance", 0) - source.get("opening_balance", 0) + new["amount"])
    await db[KINDS[kind]["collection"]].update_one({"company_id": cid, "id": source["id"]}, {"$set": fields})


async def edit_opening(user, entry, req):
    if entry["status"] == "cancelled":
        raise HTTPException(409, "A cancelled draft is not edited; make a new opening")
    reason = req.correction_reason.strip()
    if entry.get("checked_status") == "checked" and len(reason) < 3:
        raise HTTPException(400, "A correction reason is required for a verified opening")
    asked = req.model_dump(exclude={"correction_reason"})
    extra, unset = {}, dict(UNCHECK)
    if withdrawn(entry):
        # a final Rejected posted opening: its native entries already left; post the corrected figures again (same source and date)
        if asked["effective_date"] != entry["effective_date"]:
            raise HTTPException(409, "A posted opening keeps its date; correct the date through its source module")
        if entry["kind"] not in ("party", "bank") and asked["direction"] != "credit":
            raise HTTPException(400, "Debit direction applies only to a party balance or bank overdraft")
        new = {**entry, "amount": money(asked["amount"]), "direction": asked["direction"], "reference": asked["reference"].strip(), "notes": asked["notes"]}
        if entry["kind"] == "stock":
            if not asked.get("quantity") or asked["quantity"] <= 0:
                raise HTTPException(400, "Opening stock needs a quantity")
            new["quantity"] = asked["quantity"]
        extra = {"native_source_id": await repost(user, entry, new), "reposted_at": stamp()}
        unset.update(withdrawn_at="", withdrawn_by="")
    elif entry["status"] == "draft":
        checked = OpeningDraft(kind=entry["kind"], entity_id=entry["entity_id"], **asked).model_dump(mode="json")
        new = {**entry, **{k: checked[k] for k in DRAFT_FIELDS}}
        await validate_post(user, new)
    else:
        new = {**entry, "reference": asked["reference"].strip(), "notes": asked["notes"]}
        money_change = (money(asked["amount"]) != money(entry["amount"]) or asked["direction"] != entry.get("direction", "credit")
                        or asked.get("quantity") != entry.get("quantity"))
        if asked["effective_date"] != entry["effective_date"]:
            raise HTTPException(409, "A posted opening keeps its date; correct the date through its source module")
        if money_change and entry["kind"] not in MASTER_KINDS:
            raise HTTPException(409, "This posted opening already became its module's entries; correct the amount there")
        if money_change:
            if entry["kind"] not in ("party", "bank") and asked["direction"] != "credit":
                raise HTTPException(400, "Debit direction applies only to a party balance or bank overdraft")
            new.update(amount=money(asked["amount"]), direction=asked["direction"])
            await set_master(user, entry, new)
    update = {k: new.get(k) for k in DRAFT_FIELDS}
    update.update(checked_status="unchecked", correction_reason=reason or None, revision=int(entry.get("revision") or 1) + 1,
                  updated_by=user["id"], updated_at=stamp(), **extra)
    await db.opening_balances.update_one({"company_id": user["company_id"], "id": entry["id"], "status": entry["status"]},
                                         {"$set": update, "$unset": unset})
    after = {**{k: v for k, v in entry.items() if k not in unset}, **update}
    await create_audit_log(user["company_id"], "opening_balance", entry["id"], "update", user["id"], user.get("name", ""), entry, after)
    return after
