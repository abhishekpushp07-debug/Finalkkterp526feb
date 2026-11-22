"""Company Challan No (the number on the supplier's paper challan) and Vehicle No.

Typed information only: they never change an amount, stock, a ledger or a checking rule. A bill made from a challan
reads its numbers from that challan; a direct bill keeps the lines the operator typed."""
import re

from fastapi import HTTPException
from pydantic import BaseModel, Field

from deps import db

MAX = 60
NUMBERS = {"_id": 0, "id": 1, "challan_no": 1, "company_challan_no": 1, "vehicle_no": 1}


class BillChallanRef(BaseModel):
    company_challan_no: str = Field(default="", max_length=MAX)
    system_challan_no: str | None = Field(default=None, max_length=MAX)
    vehicle_no: str | None = Field(default=None, max_length=MAX)


def conversion_refs(challan, request):
    """Numbers typed in the Convert to bill window (owner 2026-11-23: they can be changed on the bill). None typed = read from the challan."""
    sent = request and any(getattr(request, key, None) is not None for key in ("company_challan_no", "system_challan_no", "vehicle_no"))
    if not sent:
        return []
    number = clean_no(request.company_challan_no)
    if not number:
        if not clean_no(challan.get("company_challan_no")):
            return []  # an old challan that never had the number
        raise HTTPException(400, "Company Challan No likhiye (supplier ke kaagaz par likha number)")
    return [{"company_challan_no": number, "system_challan_no": clean_no(request.system_challan_no) or challan.get("challan_no") or "",
             "vehicle_no": clean_vehicle(request.vehicle_no)}]


def clean_no(value):
    return re.sub(r"\s+", " ", str(value or "")).strip()


def clean_vehicle(value):
    return clean_no(value).upper() or None


def same(number):
    return {"$regex": f"^{re.escape(number)}$", "$options": "i"}


def amount(doc):
    return doc.get("grand_total") if doc.get("grand_total") is not None else doc.get("total_amount") or 0


async def prepare_challan(request, company_id, before=None):
    """Required on every save of the challan form; warns (409) when this party already has the same number."""
    number = clean_no(request.company_challan_no)
    if not number:
        raise HTTPException(400, "Company Challan No is required (the number written on the supplier's challan)")
    if len(number) > MAX:
        raise HTTPException(400, f"Company Challan No can have at most {MAX} characters")
    request.company_challan_no, request.vehicle_no = number, clean_vehicle(request.vehicle_no)
    unchanged = before and before.get("party_id") == request.party_id and clean_no(before.get("company_challan_no")).casefold() == number.casefold()
    if request.confirm_duplicate or unchanged or not request.party_id:
        return
    query = {"company_id": company_id, "party_id": request.party_id, "company_challan_no": same(number), "status": {"$ne": "cancelled"}}
    if before:
        query["id"] = {"$ne": before["id"]}
    found = await db.challans.find(query, {"_id": 0, "id": 1, "challan_no": 1, "challan_date": 1, "grand_total": 1, "total_amount": 1}
                                   ).sort("challan_date", -1).limit(5).to_list(5)
    if found:
        raise HTTPException(409, {"code": "duplicate_company_challan_no",
            "message": f"Company Challan No {number} is already on another challan of this party",
            "matches": [{"type": "on_other_challan", "company_challan_no": number, "challan_id": c["id"], "challan_no": c.get("challan_no"),
                         "date": c.get("challan_date"), "amount": amount(c)} for c in found]})


async def prepare_bill_refs(request, company_id, before=None):
    """Typed challan lines of a bill. None = leave the stored lines alone (lines not sent).

    A bill made from a challan has one line: it starts with the challan's numbers and can be changed on the bill; the challan stays as it is."""
    if "challan_refs" not in request.model_fields_set:
        return None
    source_id = (before or {}).get("source_challan_id") or getattr(request, "source_challan_id", None)
    source = await db.challans.find_one({"company_id": company_id, "id": source_id}, NUMBERS) if source_id else None
    if source and not request.challan_refs:
        return None
    if source and len(request.challan_refs) != 1:
        raise HTTPException(400, "Challan se bane bill par ek hi challan line hoti hai")
    refs = []
    for index, ref in enumerate(request.challan_refs, 1):
        number = clean_no(ref.company_challan_no)
        if not number:
            raise HTTPException(400, f"Challan line {index}: Company Challan No is required")
        if any(r["company_challan_no"].casefold() == number.casefold() for r in refs):
            raise HTTPException(400, f"Challan line {index}: Company Challan No {number} is written twice on this bill")
        refs.append({"company_challan_no": number, "vehicle_no": clean_vehicle(ref.vehicle_no),
                     **({"system_challan_no": clean_no(ref.system_challan_no) or source.get("challan_no") or ""} if source else {})})
    known = set() if not before or before.get("party_id") != request.party_id else {
        clean_no(r.get("company_challan_no")).casefold() for r in before.get("challan_refs") or []}
    if source:
        known.add(clean_no(source.get("company_challan_no")).casefold())
    fresh = [r["company_challan_no"] for r in refs if r["company_challan_no"].casefold() not in known]
    if not fresh or request.confirm_challan_warnings:
        return refs
    base = {"company_id": company_id, "party_id": request.party_id, "status": {"$ne": "cancelled"}}
    matches = []
    for number in fresh:
        bills = await db.bills.find({**base, "challan_refs.company_challan_no": same(number), **({"id": {"$ne": before["id"]}} if before else {})},
                                    {"_id": 0, "id": 1, "bill_no": 1, "bill_date": 1, "grand_total": 1, "total_amount": 1}).limit(5).to_list(5)
        matches += [{"type": "on_other_bill", "company_challan_no": number, "bill_id": b["id"], "bill_no": b.get("bill_no"),
                     "date": b.get("bill_date"), "amount": amount(b)} for b in bills]
        challans = await db.challans.find({**base, "company_challan_no": same(number), "document_type": {"$ne": "site_to_site"},
                                           **({"id": {"$ne": source["id"]}} if source else {})},
                                          {"_id": 0, "id": 1, "challan_no": 1, "challan_date": 1, "grand_total": 1, "total_amount": 1, "status": 1}).limit(5).to_list(5)
        matches += [{"type": "challan_in_system", "company_challan_no": number, "challan_id": c["id"], "challan_no": c.get("challan_no"),
                     "date": c.get("challan_date"), "amount": amount(c), "status": c.get("status")} for c in challans]
    if matches:
        raise HTTPException(409, {"code": "bill_challan_warnings",
            "message": "A challan number on this bill is already on another bill, or that challan is already recorded in the system "
                       "(use Convert to bill on it: a direct bill receives the same material into stock again)",
            "matches": matches})
    return refs


def refs_of(bill, source_challan=None):
    """Challan lines of a bill, each with company_challan_no, system_challan_no, vehicle_no."""
    if source_challan:
        base = {"company_challan_no": source_challan.get("company_challan_no") or "", "system_challan_no": source_challan.get("challan_no") or "",
                "vehicle_no": source_challan.get("vehicle_no") or ""}
        own = (bill.get("challan_refs") or [None])[0]
        if not own:
            return [{**base, "challan_id": source_challan["id"], "changed_on_bill": False}]
        shown = {"company_challan_no": own.get("company_challan_no") or "", "system_challan_no": own.get("system_challan_no") or base["system_challan_no"],
                 "vehicle_no": own.get("vehicle_no") or ""}
        return [{**shown, "challan_id": source_challan["id"], "changed_on_bill": shown != base}]
    return [{"company_challan_no": r.get("company_challan_no") or "", "system_challan_no": "", "vehicle_no": r.get("vehicle_no") or ""}
            for r in bill.get("challan_refs") or []]


def joined(refs):
    text = lambda key: ", ".join(dict.fromkeys(r[key] for r in refs if r.get(key)))  # noqa: E731
    return {"company_challan_nos": text("company_challan_no"), "system_challan_nos": text("system_challan_no"), "vehicle_nos": text("vehicle_no")}


async def source_challans(company_id, bills):
    ids = list({b["source_challan_id"] for b in bills if b.get("source_challan_id")})
    if not ids:
        return {}
    return {c["id"]: c for c in await db.challans.find({"company_id": company_id, "id": {"$in": ids}}, NUMBERS).to_list(None)}


async def attach_bill_refs(company_id, bills):
    """Every bill carries `challan_refs` plus the joined texts used by lists, reports and exports."""
    challans = await source_challans(company_id, bills)
    for bill in bills:
        refs = refs_of(bill, challans.get(bill.get("source_challan_id")))
        bill.update(challan_refs=refs, **joined(refs))
    return bills


async def search_filter(collection, company_id, text):
    """List search by Company Challan No, System Challan No or Vehicle No (bills: also their own bill number)."""
    pattern = {"$regex": re.escape(clean_no(text)), "$options": "i"}
    on_challan = [{"challan_no": pattern}, {"company_challan_no": pattern}, {"vehicle_no": pattern}]
    if collection == "challans":
        return {"$or": on_challan}
    ids = [c["id"] for c in await db.challans.find({"company_id": company_id, "$or": on_challan}, {"_id": 0, "id": 1}).limit(5000).to_list(5000)]
    return {"$or": [{"bill_no": pattern}, {"challan_refs.company_challan_no": pattern}, {"challan_refs.system_challan_no": pattern},
                    {"challan_refs.vehicle_no": pattern},
                    {"source_challan_id": {"$in": ids}}]}
