"""Challan helpers: a site transfer's dispatch challan shown with its transfer no and sites, and the site check on edit."""
from fastapi import HTTPException

from deps import db
from routers.site_lifecycle import guard_site_active


def edited_site(site, before):
    """The site of an edited challan must exist; moving it needs an active site, as on create."""
    if not site:
        raise HTTPException(status_code=404, detail="Site not found")
    if site["id"] != before.get("site_id"):
        guard_site_active(site)


async def name_transfers(company_id: str, challans: list[dict]) -> list[dict]:
    """Company Challan No = the transfer no, Party = 'Sender site → Receiver site' (display only, never saved)."""
    moved = [c for c in challans if c.get("document_type") == "site_to_site" and c.get("transfer_id")]
    if not moved:
        return challans
    ids = list({c["transfer_id"] for c in moved})
    trips = {t["id"]: t for t in await db.site_transfers_v2.find({"company_id": company_id, "id": {"$in": ids}},
             {"_id": 0, "id": 1, "transfer_no": 1, "source_site_name": 1, "destination_site_name": 1}).to_list(len(ids))}
    for c in moved:
        trip = trips.get(c["transfer_id"]) or {}
        c["transfer_no"] = trip.get("transfer_no")
        c["company_challan_no"] = c.get("company_challan_no") or trip.get("transfer_no")
        c["party_name"] = c.get("party_name") or f"{trip.get('source_site_name') or '—'} → {trip.get('destination_site_name') or '—'}"
    return challans
