"""The Tax Office type, its two offices and the Tax Payment type as the company's first save makes them (the offices with fixed ids), so a
payment form can offer them before that save (R-BUG-495). Nothing here is saved by a view: `unmade` only says what is not made yet."""
import re
import uuid
from datetime import datetime, timezone

from deps import db

TYPE = "tax_office"
HEADS = {"income_tax": "Income Tax (TDS)", "gst": "GST"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def office_id(cid: str, head: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"sitepe-tax-office:{cid}:{head}"))   # fixed id: a second start can never add a copy


def type_doc(cid: str) -> dict:
    return {"id": str(uuid.uuid4()), "company_id": cid, "code": TYPE, "label": "Tax Office", "icon": "Landmark", "sort_order": 90,
            "is_system": True, "is_active": True, "no_bill": True, "created_at": now(), "updated_at": now()}


def office_doc(cid: str, head: str) -> dict:
    name = HEADS[head]
    return {"id": office_id(cid, head), "company_id": cid, "party_type": TYPE, "tax_head": head, "name": name, "name_lower": name.lower(),
            "code": "", "phone": "", "email": "", "address": "", "gstin": "", "pan": "", "opening_balance": 0.0, "opening_balance_type": "cr",
            "assigned_site_id": None, "status": "active", "is_system": True, "created_by": "system", "created_at": now(), "updated_at": now()}


def payment_doc(cid: str) -> dict:
    return {"id": str(uuid.uuid4()), "company_id": cid, "code": "tax_payment", "name": "Tax Payment", "applicable_party_types": [TYPE],
            "is_system": True, "is_active": True, "description": "Income Tax / GST: bank, challan / UTR, period", "created_at": now(), "updated_at": now()}


async def unmade_type(cid: str) -> list[dict]:
    return [] if await db.party_types.find_one({"company_id": cid, "code": TYPE}, {"_id": 1}) else [type_doc(cid)]


async def unmade_offices(cid: str) -> list[dict]:
    made = {p["id"] async for p in db.parties.find({"company_id": cid, "id": {"$in": [office_id(cid, h) for h in HEADS]}}, {"_id": 0, "id": 1})}
    return [office_doc(cid, h) for h in HEADS if office_id(cid, h) not in made]


async def unmade_payment(cid: str) -> list[dict]:
    return [] if await db.payment_types.find_one({"company_id": cid, "code": "tax_payment"}, {"_id": 1}) else [payment_doc(cid)]


async def shown_offices(cid: str, filters: dict, more: bool) -> list[dict]:
    """The unmade offices an Individuals list shows with these filters (type, status, search, client tag), only on its last page (R-BUG-512)."""
    search = (filters.get("name_lower") or {}).get("$regex")
    if more or filters.get("party_type") not in (None, TYPE) or filters.get("status") not in (None, "active") or "client_company_id" in filters:
        return []
    return [o for o in await unmade_offices(cid) if not search or re.search(search, o["name_lower"], re.IGNORECASE)]
