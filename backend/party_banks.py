"""Bank accounts of a party (owner rule 2026-11-24): several per party, one main; the banking name may differ from the party name.
A payment or bill keeps its own copy of the chosen account, so a later change in the master never rewrites history."""
import re
import uuid
from typing import Optional

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field

IFSC = re.compile(r"[A-Z]{4}0[A-Z0-9]{6}")
COPIED = ("id", "banking_name", "bank_name", "account_no", "ifsc")
PARTY_FIELDS = {"_id": 0, "id": 1, "name": 1, "party_type": 1, "bank_accounts": 1, "bank_name": 1, "bank_account_no": 1, "bank_ifsc": 1}


class PartyBank(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: Optional[str] = Field(None, max_length=64)
    banking_name: str = Field(max_length=150)
    bank_name: str = Field(max_length=120)
    account_no: str = Field(max_length=40)
    ifsc: Optional[str] = Field(None, max_length=20)
    branch: Optional[str] = Field(None, max_length=120)
    is_main: bool = False
    active: bool = True


def accounts_of(party):
    """The party's accounts; a party saved before this rule shows its one old account, in its own name."""
    rows = party.get("bank_accounts")
    if rows is None and party.get("bank_account_no"):
        rows = [{"id": "main", "banking_name": party.get("name") or "", "bank_name": party.get("bank_name") or "",
                 "account_no": party["bank_account_no"], "ifsc": party.get("bank_ifsc") or None, "branch": None, "is_main": True, "active": True}]
    return rows or []


def cleaned(rows):
    """Checked list ready to store: ids given, no account twice, exactly one main among the active ones."""
    out, seen = [], set()
    for row in rows:
        data = row.model_dump()
        data["account_no"] = re.sub(r"[\s-]", "", data["account_no"])
        data["ifsc"] = (data["ifsc"] or "").replace(" ", "").upper() or None
        if not data["banking_name"]:
            raise HTTPException(400, "Banking naam likhiye (bank me account jis naam se hai)")
        if not data["bank_name"]:
            raise HTTPException(400, "Bank ka naam likhiye")
        if not re.fullmatch(r"[0-9A-Za-z]{4,34}", data["account_no"]):
            raise HTTPException(400, "Account no. sahi nahi hai: sirf ank / akshar, kam se kam 4")
        if data["ifsc"] and not IFSC.fullmatch(data["ifsc"]):
            raise HTTPException(400, f"IFSC sahi nahi hai: {data['ifsc']} (11 akshar, jaise HDFC0001234)")
        if (data["account_no"], data["ifsc"]) in seen:
            raise HTTPException(400, f"Account no. {data['account_no']} do baar likha hai")
        seen.add((data["account_no"], data["ifsc"]))
        data["id"] = data["id"] or str(uuid.uuid4())
        out.append(data)
    if len({a["id"] for a in out}) != len(out):
        raise HTTPException(400, "Ek bank account do baar bheja gaya")
    live = [a for a in out if a["active"]]
    main = next((a for a in live if a["is_main"]), live[0] if live else None)
    for account in out:
        account["is_main"] = account is main
    return out


def mirror(accounts):
    """The three old single-account fields follow the main account: older lists and checks keep reading them."""
    main = next((a for a in accounts if a["is_main"]), None) or {}
    return {"bank_name": main.get("bank_name"), "bank_account_no": main.get("account_no"), "bank_ifsc": main.get("ifsc")}


def snapshot(party, account_id, kept=None):
    """The copy a payment / bill stores. An entry being edited keeps the copy it already has."""
    if not account_id:
        return None
    if kept and kept.get("id") == account_id:
        return kept
    found = next((a for a in accounts_of(party) if a["id"] == account_id and a.get("active", True)), None)
    if not found:
        raise HTTPException(400, "Party ka yeh bank account master me nahi mila. Dobara chuniye.")
    return {key: found.get(key) for key in COPIED}


def same_party(before, party_id):
    return before if before and before.get("party_id") == party_id else {}


async def bill_bank_fields(db, company_id, request, before=None):
    """Optional on a bill: the party account the money should go to and the company account it should leave from."""
    sent, old, out = request.model_fields_set, same_party(before, request.party_id), {}
    if before is None or "party_bank_account_id" in sent:
        party = await db.parties.find_one({"id": request.party_id, "company_id": company_id}, PARTY_FIELDS) if request.party_bank_account_id else None
        out["party_bank"] = snapshot(party or {}, request.party_bank_account_id, old.get("party_bank"))
    if before is None or "pay_from_bank_account_id" in sent:
        bank_id = request.pay_from_bank_account_id or None
        if bank_id and bank_id != (before or {}).get("pay_from_bank_account_id") and not await db.bank_accounts.find_one(
                {"id": bank_id, "company_id": company_id, "status": "active"}, {"_id": 0, "id": 1}):
            raise HTTPException(400, "Company ka yeh bank account master me active nahi hai")
        out["pay_from_bank_account_id"] = bank_id
    return out
