"""Plan 12 Dec C: Create Trip (/trip-register) and Kiraya (/kiraya-register): the website's TripForm boxes, rules and words. A blank
rate is the party's rate-list rate (the website form's own prefill); the amounts, Kiraya's meter hours and the katauti come back from
Jaanch (the website's own save, undone), never worked out by the app. Trip's double-fare warning needs "Save anyway", like a duplicate challan."""
import re

import trip_register as tr
import usage_register as ur
from kiraya_register import KIRAYA

from .create import Refuse, Warn, can, doc, field, line, register

LINES = [field("item_id", "Service (rate list se)", "option", True, option="services"), field("unit", "Unit (khaali = rate list ki unit)", "text"),
         field("quantity", "Matra", "number", True), field("rate", "Rate (khaali = rate list ka)", "money")]
CUTS = [field("label", "Katauti kis cheez ki", "text", True), field("amount", "Rakam", "money", True)]


async def services(book, user, party_id) -> dict:
    party = next((p for p in await ur.parties(book, user) if p["id"] == party_id), None)
    return {s["item_id"]: s for s in (party or {}).get("services") or []}


async def options(book, reader, user, values, name) -> list[dict]:
    """Names only for a person without the register's View right (no rate); the rate-list rate only when the website shows it to him."""
    if name != "services":
        return [{"id": p["id"], "name": p["name"]} for p in await ur.parties(book, user)]
    sees = can(user, f"operations.{book.key}.view")
    return [{"id": s["item_id"], "name": s["name"], "units": s["units"], "unit": s["rate_unit"], "rate": s["rate"] if sees else None}
            for s in (await services(book, user, values.get("party_id"))).values()]


async def lines_of(book, user, v) -> list[dict]:
    known = await services(book, user, v["party_id"])
    out = []
    for i, ln in enumerate(v["lines"]):
        s = known.get(ln["item_id"])
        if not s:
            raise Refuse(f"Line {i + 1}: yeh service is party ki rate list me nahi")
        out.append({"item_id": s["item_id"], "unit": str(ln.get("unit") or s["rate_unit"]), "quantity": float(ln["quantity"]),
                    "rate": float(s["rate"] if ln.get("rate") is None else ln["rate"])})
    return out


def head(v):
    return {"entry_date": v["entry_date"], "site_id": v["site_id"], "party_id": v["party_id"], "cuts": [{"label": str(c["label"]).strip(), "amount": float(c["amount"])}
            for c in v.get("cuts") or []], "remarks": str(v.get("remarks") or "")}


def check(v):
    return [] if v.get("lines") else ["Kam se kam ek line me matra bhariye"]


def preview(book, extra):
    def show(saved, v):
        e = doc(saved, book.key) or {}
        return [line("Entry number (save par yahi ya agla)", e.get("entry_no"), "text"), *extra(e),
                *[line(f"{ln.get('item_name')}: {ln.get('quantity'):g} {ln.get('unit') or ''} × {ln.get('rate'):g}", ln.get("amount")) for ln in e.get("lines") or []],
                *([line("Katauti", e["cut_amount"])] if e.get("cut_amount") else []), line("Rakam (katauti ke baad)", e.get("total_amount")),
                line("Checking", "Unchecked", "text")]
    return show


def form(book, key, name, about, website, party_label, own_fields, build, extra):
    return register({
        "key": key, "name": name, "about": about, "website": website, "path": f"/api/{book.key.replace('_', '-')}/entries",
        "right": f"operations.{book.key}.create", "module": book.key,
        "fields": [field("entry_date", "Tareekh", "date", True, default="today"), field("site_id", "Site", "list", True, lst="sites"),
                   field("party_id", party_label, "option", True, option="parties"), *own_fields,
                   field("lines", "Lines (rate list ki service × matra)", "lines", True, columns=LINES, most=50),
                   field("cuts", "Katauti (diesel / maal humne diya, nuksaan)", "lines", columns=CUTS, most=20), field("remarks", "Remarks", "text")],
        "options": lambda reader, user, values, n: options(book, reader, user, values, n), "check": check, "build": build,
        "preview": preview(book, extra), "warnings": lambda r: (r.get("entry") or {}).get("warnings"),
        "entry": lambda r: (r["entry"]["id"], r["entry"].get("entry_no")),
    })


# ── Trip: gaadi, kahan se → kahan, maal, supplier challan no (Dohra bhaada) ──

async def trip_body(reader, user, v):
    challan = str(v.get("supplier_challan_no") or "").strip()
    if challan and not v.get("confirm_duplicate"):
        said = await tr.double_fare(user["company_id"], challan)
        if said:   # its rupee charge belongs to that challan: shown to the owner and to whoever may view challans (Phase 2 A5), else number + date only
            sees = user.get("is_owner") or user.get("is_super_admin") or "operations.challan.view" in user.get("permission_keys", [])
            raise Warn("double_fare", " ".join(said) if sees else re.sub(r" Rs [\d,]+\.\d{2}", "", " ".join(said)))
    return {**head(v), "vehicle_no": str(v["vehicle_no"]).strip(), "from_place": str(v.get("from_place") or ""), "to_place": str(v.get("to_place") or ""),
            "material": str(v.get("material") or ""), "supplier_challan_no": challan, "lines": await lines_of(tr.TRIP, user, v)}


form(tr.TRIP, "trip", "Trip", "Transporter ki gaadi ka bhaada: har trip, rate list se, katauti ke saath.", "/trip-register", "Transporter",
     [field("vehicle_no", "Gaadi no", "text", True), field("from_place", "Kahan se", "text"), field("to_place", "Kahan tak", "text"),
      field("material", "Kya maal", "text"), field("supplier_challan_no", "Supplier challan no (agar supplier ka maal hai)", "text"),
      field("confirm_duplicate", "Phir bhi save (Dohra bhaada ki chetavni ke baad)", "flag", default=False,
            about="Sirf jab Jaanch ne Dohra bhaada ki chetavni di aur aadmi ne 'phir bhi' chuna")],
     trip_body, lambda e: [line("Gaadi", e.get("vehicle_no"), "text")])


# ── Kiraya: machine / gaadi no, meter shuru → band ("Matra me bharo" = the meter's hours on the first line, worked out by the website side) ──

async def kiraya_body(reader, user, v):
    lines = await lines_of(KIRAYA, user, v)
    start, end = v.get("meter_start"), v.get("meter_end")
    if v.get("meter_in_line") and start is not None and end is not None and end > start and lines:
        lines[0]["quantity"] = round(end - start, 4)   # the website form's "Matra me bharo" button, here on the server
    return {**head(v), "thing_no": str(v.get("thing_no") or ""), "meter_start": start, "meter_end": end, "lines": lines}


form(KIRAYA, "kiraya", "Kiraya (istemal)", "Machine, gaadi, shuttering ka kiraya: istemal ke hisaab se, meter ke saath.", "/kiraya-register", "Kiraya party",
     [field("thing_no", "Machine / gaadi no", "text"), field("meter_start", "Meter shuru (optional)", "number"), field("meter_end", "Meter band", "number"),
      field("meter_in_line", "Meter ki ginti pehli line ki matra me (website ka 'Matra me bharo')", "flag", default=False)],
     kiraya_body, lambda e: [line("Meter chala", f"{e['meter_used']:g}", "text")] if e.get("meter_used") is not None else [])
