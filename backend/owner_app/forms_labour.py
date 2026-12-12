"""Plan 12 Dec C: Create Labour entry (haazri) (/labour-register, LabourEntryForm): the website form's own boxes, rules and words.
A deal's stage (subcontract) or a deal's part is chosen like on the website; a blank rate is the part's rate or the rate list's (the
website form's prefill; a stage's rates are always the stage's own). The amount comes back from Jaanch, never from the app."""
import labour_deals
import labour_register as lr
import subcontracts as sc

from .create import Refuse, can, doc, field, line, register

OUTSIDE = "outside"
DAYS = [{"id": k, "name": v[0]} for k, v in lr.DAY_TYPES.items()]
CHARGE = [{"id": "attendance", "name": "Haazri par"}, {"id": "work", "name": "Kaam par"}]


async def contractor(user, party_id):
    return next((c for c in await lr.contractors(user) if c["id"] == party_id), None)


async def thekas(user, v) -> list[dict]:
    """The site's stages of this contractor's deals (open deal, active stage), like the website's useEntryThekas."""
    if not (v.get("site_id") and v.get("party_id")):
        return []
    data = await sc.site_view(user, v["site_id"])
    closed = {d["id"] for d in data.get("deals") or [] if d.get("status") == "closed"}
    names = {d["id"]: d.get("name") for d in data.get("deals") or []}
    return [{**t, "deal_name": names.get(t.get("deal_id"))} for t in data.get("thekas") or []
            if t.get("party_id") == v["party_id"] and t.get("status") == "active" and t.get("deal_id") not in closed]


async def parts(user, v) -> list[dict]:
    if not (v.get("site_id") and v.get("party_id")):
        return []
    data = await labour_deals.list_deals(user, v["site_id"], v["party_id"])
    deal = (data.get("deals") or [None])[0]
    return [p for p in (deal or {}).get("parts") or [] if not data.get("frozen") and p.get("status") == "open"]


async def options(reader, user: dict, values: dict, name: str) -> list[dict]:
    if name == "contractors":
        return [{"id": c["id"], "name": c["name"]} for c in await lr.contractors(user)]
    if name == "stages":
        rows = await thekas(user, values)
        return [{"id": t["id"], "name": f"{t['deal_name']} · {t.get('work_name')}" if t.get("deal_name") else t.get("work_name")} for t in rows] + \
            ([{"id": OUTSIDE, "name": "Subcontract ke bahar (rate list ka rate)"}] if rows else [])
    if name == "parts":
        rows = await parts(user, values)
        return [{"id": p["id"], "name": f"{p['name']} · {p['method']}"} for p in rows] + ([{"id": "none", "name": "Bina deal"}] if rows else [])
    sees = can(user, "operations.labour_register.view")
    party = await contractor(user, values.get("party_id"))
    return [{"id": s["item_id"], "name": s["name"], "units": s["units"], "unit": s["rate_unit"], "rate": s["rate"] if sees else None}
            for s in (party or {}).get("services") or []]


def check(v):
    if not v.get("attendance") and not v.get("work"):
        return ["Kam se kam ek line me haazri ki ginti ya kaam ki matra bhariye"]
    return []


def priced(rows, services, part, kind):
    """A blank rate = the part's own rate when the part charges on this side, else the rate list (the website form's prefill)."""
    own = {r["item_id"]: r.get("rate") for r in (part or {}).get("rates") or []} if part and part.get("method") == kind else {}
    out = []
    for i, ln in enumerate(rows or []):
        s = services.get(ln["item_id"])
        if not s:
            raise Refuse(f"Line {i + 1}: har line ki service is contractor ki service list se chuniye")
        rate = ln.get("rate") if ln.get("rate") is not None else own.get(s["item_id"], s["rate"])
        out.append({"item_id": s["item_id"], "day_type": ln.get("day_type") or "full", "count": float(ln["count"]), "rate": float(rate or 0)} if kind == "attendance"
                   else {"item_id": s["item_id"], "unit": str(ln.get("unit") or s["rate_unit"]), "quantity": float(ln["quantity"]), "rate": float(rate or 0)})
    return out


async def body(reader, user, v):
    party = await contractor(user, v["party_id"])
    if not party:
        raise Refuse("Contractor chuniye (supplier, staff aur lender register me nahi aate)")
    stages, deal_parts = await thekas(user, v), await parts(user, v)
    theka = next((t for t in stages if t["id"] == v.get("stage")), None)
    if stages and not v.get("stage"):
        raise Refuse('Deal ka stage chuniye (ya "Subcontract ke bahar")')
    part = None if theka else next((p for p in deal_parts if p["id"] == v.get("deal_part_id")), None)
    if not theka and deal_parts and not v.get("deal_part_id"):
        raise Refuse('Hissa chuniye (ya "Bina deal")')
    services = {s["item_id"]: s for s in party["services"]}
    attendance, work = priced(v.get("attendance"), services, part, "attendance"), priced(v.get("work"), services, part, "work")
    free = v.get("charge_on") if v.get("charge_on") in ("attendance", "work") else ("attendance" if attendance else "work")
    charge = "both" if theka else (part["method"] if part else free)
    return {"entry_date": v["entry_date"], "site_id": v["site_id"], "party_id": v["party_id"], "attendance": attendance, "work": work,
            "charge_on": None if charge == "fixed" else charge, "deal_part_id": part["id"] if part else None, "work_id": None,
            "subcontract_id": theka["id"] if theka else None, "outside_theka": not theka and (bool(stages) or v.get("stage") == OUTSIDE),
            "workers": [w.strip() for w in str(v.get("workers") or "").split(",") if w.strip()], "remarks": str(v.get("remarks") or "")}


def preview(saved, v):
    e = doc(saved, "labour_register") or {}
    rows = [*(e.get("attendance") or []), *(e.get("work") or [])]
    return [line("Entry number (save par yahi ya agla)", e.get("entry_no"), "text"),
            *[line(f"{r.get('item_name')}: {r.get('day_label') or r.get('unit')} {r.get('count', r.get('quantity')):g} × {r.get('rate'):g}", r.get("amount")) for r in rows],
            line("Rakam kis par", {"attendance": "Haazri par", "work": "Kaam par", "both": "Haazri + kaam (stage)", "fixed": "Fixed deal (₹0)"}.get(e.get("charge_on"), e.get("charge_on")), "text"),
            *([line("Deal ka hissa", e["deal_part_name"], "text")] if e.get("deal_part_name") else []),
            *([line("Deal ka stage", e["work_name"], "text")] if e.get("work_name") else []),
            line("Rakam", e.get("total_amount")), line("Checking", "Unchecked", "text")]


register({
    "key": "labour", "name": "Labour entry (haazri)", "about": "Thekedar ki haazri aur kaam: rate list ya deal ke hisaab se.", "website": "/labour-register",
    "path": "/api/labour-register/entries", "right": "operations.labour_register.create", "module": "labour_register",
    "fields": [field("entry_date", "Date", "date", True, default="today"), field("site_id", "Site", "list", True, lst="sites"),
               field("party_id", "Contractor", "option", True, option="contractors"),
               field("stage", "Deal · Stage (agar is site par is contractor ke deal stage hain)", "option", option="stages",
                     about="options/stages khaali = yeh box nahi; warna stage ya 'Subcontract ke bahar' zaroori"),
               field("deal_part_id", "Hissa (is site aur contractor ka deal)", "option", option="parts",
                     about="options/parts khaali = yeh box nahi; warna hissa ya 'Bina deal' zaroori (stage chuna ho to nahi)"),
               field("attendance", "Haazri (service × ginti × rate)", "lines", most=50, columns=[
                   field("item_id", "Service", "option", True, option="services"), field("day_type", "Din", "choice", True, choices=DAYS, default="full"),
                   field("count", "Ginti", "number", True), field("rate", "Rate (khaali = rate list / hisse ka)", "money")]),
               field("work", "Kaam hua (service × matra × unit × rate)", "lines", most=50, columns=[
                   field("item_id", "Service", "option", True, option="services"), field("unit", "Unit (khaali = rate list ki)", "text"),
                   field("quantity", "Matra", "number", True), field("rate", "Rate (khaali = rate list / hisse ka)", "money")]),
               field("charge_on", "Rakam kis par (deal / stage na ho to)", "choice", choices=CHARGE,
                     about="Doosra sirf record rahega, taaki bill dugna na bane. Khaali = jisme line ho"),
               field("workers", "Mazdooron ke naam (optional, comma se)", "text"), field("remarks", "Remarks", "text")],
    "options": options, "check": check, "build": body, "preview": preview, "warnings": lambda r: (r.get("entry") or {}).get("warnings"),
    "entry": lambda r: (r["entry"]["id"], r["entry"].get("entry_no")),
})
