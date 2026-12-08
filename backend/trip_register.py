"""Phase 2.3 Transporter (owner 2026-12-07, Kharcha ka Ek Niyam M3): one trip = one date, one site, one transporter, the gaadi,
kahan se -> kahan, kya maal, the transporter's rate-list lines (trip / ton / km / din / ghanta) and any katauti (diesel ya maal humne
diya, nuksaan). The register rules are usage_register's; this book adds the trip's own fields and the Dohra bhaada warning."""
import re

from fastapi import HTTPException

import usage_register as ur
from deps import db
from labour_register import clean
from rejected_rule import counting


async def double_fare(cid, challan_no):
    """Dohra bhaada: the supplier challan named on the trip (our no or his, any case) already carries a transport charge."""
    if not challan_no:
        return []
    same = {"$regex": f"^\\s*{re.escape(challan_no.strip())}\\s*$", "$options": "i"}
    rows = await db.challans.find(counting({"company_id": cid, "party_type": "supplier", "transport_charge": {"$gt": 0},
                                            "$or": [{"challan_no": same}, {"company_challan_no": same}]}),
                                  {"_id": 0, "challan_no": 1, "challan_date": 1, "transport_charge": 1}).to_list(3)
    return [f"Dohra bhaada? Challan {c['challan_no']} ({c.get('challan_date', '')}) me pehle se transport charge Rs {c['transport_charge']:,.2f} hai. "
            "Supplier ko bhaada diya ho to yahan dobara na gine." for c in rows]


async def trip_fields(cid, body):
    vehicle = clean(body.vehicle_no, 20, "Gaadi no").upper()
    if not vehicle:
        raise HTTPException(400, "Gaadi no likhiye")
    challan = clean(body.supplier_challan_no, 40, "Supplier challan no")
    return {"vehicle_no": vehicle, "from_place": clean(body.from_place, 80, "Kahan se"), "to_place": clean(body.to_place, 80, "Kahan tak"),
            "material": clean(body.material, 80, "Maal"), "supplier_challan_no": challan}, await double_fare(cid, challan)


def trip_ref(trip):
    return {"vehicle_no": trip.get("vehicle_no"), "route": " → ".join(p for p in (trip.get("from_place"), trip.get("to_place")) if p)}


TRIP = ur.Book(key="trip_register", model="trip", prefix="TR", name="Trip Register", who="Transporter", one="trip",
               lines_hint="trip, ton, km, din ya ghanta", ref="trip", extra=trip_fields, ref_extra=trip_ref)
ACTIONS = ur.ACTIONS


def can(user, action):
    return ur.can(TRIP, user, action)


def rights(user):
    return ur.rights(TRIP, user)


async def transporter(cid, party_id):
    return await ur.party_of(TRIP, cid, party_id)


async def open_trips(cid, party_type):
    return await ur.open_entries(TRIP, cid, party_type)


async def transporters(user):
    return await ur.parties(TRIP, user)


async def save_rate(user, body):
    return await ur.save_rate(TRIP, user, body)


async def create_entry(user, body):
    return await ur.create_entry(TRIP, user, body)


async def load_entry(user, entry_id):
    return await ur.load_entry(TRIP, user, entry_id)


async def edit_entry(user, entry_id, body):
    return await ur.edit_entry(TRIP, user, entry_id, body)


async def cancel_entry(user, entry_id, reason):
    return await ur.cancel_entry(TRIP, user, entry_id, reason)


async def find_entries(user, limit=2000, vehicle_no=None, **filters):
    return await ur.find_entries(TRIP, user, limit, extra={"vehicle_no": vehicle_no.strip().upper()} if vehicle_no else None, **filters)


totals_of = ur.totals_of


async def ensure_indexes():
    await ur.ensure_indexes(TRIP, "tr")
