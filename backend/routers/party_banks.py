"""Party bank accounts for the Payment / Bill dropdown, and "add one more" from those forms."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException

from deps import db, get_current_user, require_permission, create_audit_log
from party_banks import PARTY_FIELDS, PartyBank, accounts_of, cleaned, mirror

router = APIRouter(prefix="/api/parties", tags=["Party bank accounts"])


def shown(accounts):
    return [a for a in accounts if a.get("active", True)]


@router.get("/{party_id}/bank-accounts")
async def party_bank_accounts(party_id: str, user: dict = Depends(get_current_user)):
    party = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, PARTY_FIELDS)
    if not party:
        raise HTTPException(404, "Party not found")
    return {"party_id": party_id, "party_name": party.get("name", ""), "accounts": shown(accounts_of(party))}


PICK_RIGHTS = ("masters.party.view", "finance.payment.create", "finance.payment.edit", "finance.bill.create", "finance.bill.edit",
               "finance.salary.create", "finance.salary.edit")


@router.get("/{party_id}/pay-accounts")
async def party_pay_accounts(party_id: str, user: dict = Depends(get_current_user)):
    """Plan 12 Dec A6: the account picker of the Payment / Bill / Salary forms follows that form's own right (not Party View) and shows
    bank, IFSC and the last 4 digits only; the full number is on the saved entry's own detail."""
    from checking_types import can
    if not any(can(user, key) for key in PICK_RIGHTS):
        raise HTTPException(403, "Payment, Bill ya Salary ka right chahiye")
    party = await db.parties.find_one({"id": party_id, "company_id": user["company_id"]}, PARTY_FIELDS)
    if not party:
        raise HTTPException(404, "Party not found")
    return {"party_id": party_id, "party_name": party.get("name", ""),
            "accounts": [{**a, "account_no": f"••{str(a.get('account_no') or '')[-4:]}"} for a in shown(accounts_of(party))]}


@router.post("/{party_id}/bank-accounts")
async def add_party_bank_account(party_id: str, body: PartyBank, user: dict = Depends(require_permission("master_party"))):
    cid = user["company_id"]
    party = await db.parties.find_one({"id": party_id, "company_id": cid}, PARTY_FIELDS)
    if not party:
        raise HTTPException(404, "Party not found")
    before = accounts_of(party)
    new = cleaned([body.model_copy(update={"id": None, "active": True})])[0]
    if any(a.get("account_no") == new["account_no"] and (a.get("ifsc") or None) == new["ifsc"] for a in shown(before)):
        raise HTTPException(400, f"Account no. {new['account_no']} is party me pehle se hai")
    new["is_main"] = body.is_main or not any(a.get("is_main") for a in shown(before))
    accounts = [{**a, "is_main": bool(a.get("is_main")) and not new["is_main"]} for a in before] + [new]
    await db.parties.update_one({"id": party_id, "company_id": cid}, {"$set": {
        "bank_accounts": accounts, **mirror(accounts), "updated_by": user["id"], "updated_at": datetime.now(timezone.utc).isoformat()}})
    await create_audit_log(cid, "party", party_id, "update", user["id"], user.get("name", ""),
                           {"bank_accounts": before}, {"bank_accounts": accounts})
    return {"message": f"{party.get('name', 'Party')} ka bank account jud gaya", "account": accounts[-1], "accounts": shown(accounts)}
