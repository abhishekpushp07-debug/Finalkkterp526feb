"""Phase 2.4a Kiraya (owner 2026-12-07, Kharcha ka Ek Niyam M4a): kiraya register, istemal ke hisaab se — one entry = one date, one
site, one kiraya party, kya cheez (the party's rate-list service: machine, gaadi, shuttering...), unit ghanta / din / mahina, optional
meter shuru-band, matra × rate and any katauti. Register rules are usage_register's; 'Register se bill' is usage_billing's."""
from fastapi import HTTPException

import usage_register as ur
from labour_register import clean, number


def meter(value):
    return None if value is None else number(value, "Meter")


async def kiraya_fields(cid, body):
    start, end = meter(body.meter_start), meter(body.meter_end)
    if (start is None) != (end is None):
        raise HTTPException(400, "Meter shuru aur band dono bhariye (ya dono khaali chhodiye)")
    if start is not None and end < start:
        raise HTTPException(400, "Meter band shuru se kam nahi ho sakta")
    return {"thing_no": clean(body.thing_no, 30, "Machine / gaadi no").upper(), "meter_start": start, "meter_end": end,
            "meter_used": None if start is None else round(end - start, 4)}, []


def kiraya_ref(entry):
    return {"thing_no": entry.get("thing_no") or None,
            "meter": f"{entry['meter_start']:g} → {entry['meter_end']:g}" if entry.get("meter_start") is not None else None}


KIRAYA = ur.Book(key="kiraya_register", model="kiraya", prefix="KR", name="Kiraya Register", who="Kiraya party", one="entry",
                 lines_hint="ghanta, din ya mahina", ref="kiraya", extra=kiraya_fields, ref_extra=kiraya_ref)


async def open_kiraya(cid, party_type):
    return await ur.open_entries(KIRAYA, cid, party_type)


async def ensure_indexes():
    await ur.ensure_indexes(KIRAYA, "kr")
