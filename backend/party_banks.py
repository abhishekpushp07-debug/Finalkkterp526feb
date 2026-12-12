"""Bank accounts of a party (owner rule 2026-11-24): several per party, one main; the banking name may differ from the party name.
A payment or bill keeps its own copy of the chosen account, so a later change in the master never rewrites history."""
import re
import uuid
from typing import Any, Optional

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


FALLBACK = "Party Master ka main account (payment me chuna nahi gaya tha)"


async def payee_of(db: Any, company_id: str, doc: dict, party_id: str | None) -> dict | None:
    """Checking (plan 11 Dec): the party / staff account the money went to. The copy the payment kept; an older payment that chose none
    shows the party's main account today, marked as such. Cash, a TDS-only payment or no party = none."""
    if doc.get("party_bank"):
        return doc["party_bank"]
    if doc.get("is_cash") or doc.get("payment_mode") == "cash" or doc.get("payment_kind") == "tds_only" or not party_id:
        return None
    party = await db.parties.find_one({"id": party_id, "company_id": company_id}, PARTY_FIELDS)
    main = next((a for a in accounts_of(party or {}) if a.get("is_main") and a.get("active", True)), None)
    return {**{key: main.get(key) for key in COPIED}, "fallback": FALLBACK} if main else None


def masked(rows: list) -> list:
    """Lists keep only the last 4 digits of the payee account; the full number is only on the entry's own detail."""
    for row in rows:
        bank = row.get("party_bank")
        if isinstance(bank, dict) and bank.get("account_no"):
            row["party_bank"] = {**bank, "account_no": f"••{str(bank['account_no'])[-4:]}"}
    return rows


def payee_text(bank: dict) -> str:
    """Banking name · bank · full account · IFSC (only on the entry's own detail; lists keep the last 4 digits)."""
    return " · ".join(x for x in (bank.get("banking_name"), bank.get("bank_name"), bank.get("account_no") and f"A/c {bank['account_no']}",
                                  bank.get("ifsc") and f"IFSC {bank['ifsc']}") if x)


async def staff_party(db: Any, company_id: str, doc: dict) -> str | None:
    """Plan 12 Dec A5: an older salary payout kept no staff_party_id; its slip (else the staff record) knows the staff member's Individual."""
    slip = await db.salary_slips.find_one({"company_id": company_id, "id": doc["slip_id"]}, {"_id": 0, "party_id": 1}) if doc.get("slip_id") else None
    if (slip or {}).get("party_id"):
        return slip["party_id"]
    staff = await db.salary_staff.find_one({"company_id": company_id, "id": doc["staff_id"]}, {"_id": 0, "masters_party_id": 1}) if doc.get("staff_id") else None
    return (staff or {}).get("masters_party_id")


async def payout_rows(db: Any, company_id: str, doc: dict, party_id: str | None) -> list[dict]:
    """A salary payment's Checking rows: the company bank it went from and the staff account it went to."""
    rows = []
    party_id = party_id or (None if doc.get("party_bank") else await staff_party(db, company_id, doc))
    if doc.get("bank_account_id") and doc.get("payment_mode") != "cash":
        bank = await db.bank_accounts.find_one({"id": doc["bank_account_id"], "company_id": company_id}, {"_id": 0, "bank_name": 1, "name": 1, "account_no": 1}) or {}
        last4 = str(bank.get("account_no") or "")[-4:]
        rows.append({"label": "Kis bank se (company)", "value": " · ".join(x for x in (bank.get("bank_name") or bank.get("name") or "Bank", last4 and f"a/c ••{last4}") if x)})
    payee = await payee_of(db, company_id, doc, party_id)
    if payee:
        rows.append({"label": "Kis account me gaya (staff)", "value": payee_text(payee)})
        if payee.get("fallback"):
            rows.append({"label": "Account kaunsa", "value": payee["fallback"]})
    return rows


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
