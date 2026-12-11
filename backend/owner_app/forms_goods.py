"""Pipeline v4 Pocket 9: Create Supplier Challan and Individual Bill (non-supplier only: a supplier's goods come only by Challan), the
website's /challans/new and /bills/new boxes, rules and words. The money is worked out exactly like the website's billPricing.js
(Decimal, every figure to the paisa, ROUND_HALF_UP) and the website save checks it again."""
from decimal import ROUND_HALF_UP, Decimal

from .create import Refuse, can, doc, field, line, register

CHARGES = ["transport", "labour", "other"]
BOXES = ["discount_value", "gst_percent", *[f"{c}_charge" for c in CHARGES], *[f"{c}_gst_percent" for c in CHARGES]]
GST_BOXES = ["gst_percent", *[f"{c}_gst_percent" for c in CHARGES]]
DISCOUNT = [{"id": "flat", "name": "Flat ₹"}, {"id": "percent", "name": "Percent %"}]
BILL_TYPES = {"subcontractor_bill": "subcontractor", "labour_bill": "labour_contractor", "staff_claim": "staff", "office_expense": "supplier"}
BUILT_IN = {"subcontractor_bill": "Subcontractor Bill", "labour_bill": "Labour Bill", "staff_claim": "Staff Claim", "office_expense": "Office Expense"}
NOT_HERE = {"supplier", "tax_office", "lender"}
OFFICE = "office_expense"   # the website's Office Expense bill: a supplier's office kharcha (not his goods: goods come by Challan)


def dec(x):
    return Decimal(str(x if x not in (None, "") else 0))


def money(x):
    return dec(x).quantize(Decimal("0.01"), ROUND_HALF_UP)


def price_line(ln):
    amount = money(dec(ln.get("quantity")) * dec(ln.get("rate")))
    tax = money(amount * dec(ln.get("tax_percent")) / 100)
    return amount, tax


def price(v, lines):
    """priceBill: GST % on material after discount; a charge carries GST only with its own GST %."""
    subtotal = sum((price_line(ln)[0] for ln in lines), Decimal(0))
    line_tax = sum((price_line(ln)[1] for ln in lines), Decimal(0))
    discount = money(subtotal * dec(v.get("discount_value")) / 100 if v.get("discount_type") == "percent" else dec(v.get("discount_value")))
    charges = sum((money(v.get(f"{c}_charge")) for c in CHARGES), Decimal(0))
    on_charges = sum((money(v.get(f"{c}_charge")) * dec(v.get(f"{c}_gst_percent")) / 100 for c in CHARGES), Decimal(0))
    gst = money((subtotal - discount) * dec(v.get("gst_percent")) / 100 + on_charges)
    return {"subtotal": subtotal, "line_tax": line_tax, "discount": discount, "charges": charges, "gst": gst,
            "grand": subtotal - discount + charges + gst + line_tax}


def priced(v, p):
    return {**{b: float(v.get(b) or 0) for b in BOXES}, "discount_type": v.get("discount_type") or "flat",
            "discount_amount": float(p["discount"]), "gst_amount": float(p["gst"]), "grand_total": float(p["grand"]),
            "is_audit": any((v.get(b) or 0) > 0 for b in GST_BOXES)}


async def items(reader, values, kind=None, sees=True):
    party = values.get("party_id")
    if not party:
        return []
    query = {"limit": 200, "supplier_id": party, **({"site_id": values["site_id"]} if values.get("site_id") else {}), **({"kind": kind} if kind else {})}
    rows = (await reader.get("/api/masters/smart/items", query)).get("items") or []
    out = []
    for it in rows:
        units = [u["symbol"] for u in it.get("valid_units") or []]
        unit = it.get("last_rate_unit") if it.get("last_rate_unit") in units else (units[0] if len(units) == 1 else "")
        out.append({"id": it["id"], "name": it["name"], "category": it.get("category_name") or it.get("category"), "units": units, "unit": unit,
                    "last_rate": it.get("last_rate") if sees else None, "service": it.get("category_kind") == "service"})
    return out


async def stages(user: dict, values: dict) -> list[dict]:
    """The website form's stage list (names only), also for a person without the Work Programme right."""
    from routers.work_programme import site_stages_dropdown
    if not values.get("site_id"):
        return []
    rows = (await site_stages_dropdown(values["site_id"], user)).get("stages") or []
    return [{"id": s["id"], "name": s["stage_name"], "default": bool(s.get("is_default"))} for s in rows]


def lines_check(lines):
    for i, ln in enumerate(lines or []):
        if not ln.get("item_id") or not ln.get("unit"):
            return [f"Line {i + 1}: item aur unit dono chuniye"]
    return [] if lines else ["Kam se kam ek line (item) chahiye"]


async def resolved_lines(reader, v, kind, taxed):
    known = {it["id"]: it for it in await items(reader, v, kind)}
    out = []
    for i, ln in enumerate(v["line_items"]):
        it = known.get(ln["item_id"])
        if not it:
            raise Refuse(f"Line {i + 1}: yeh item is party ki category mein nahi hai")
        if ln["unit"] not in it["units"]:
            raise Refuse(f"Line {i + 1}: unit {', '.join(it['units']) or '-'} me se chuniye")
        amount, tax = price_line(ln)
        row = {"item_id": it["id"], "item_name": it["name"], "unit": ln["unit"], "quantity": float(ln.get("quantity") or 0), "rate": float(ln.get("rate") or 0),
               "amount": float(amount), "remarks": str(ln.get("remarks") or ""), "wp_stage_id": ln.get("wp_stage_id") or ""}
        if taxed:
            row |= {"description": str(ln.get("description") or ""), "track_inventory": not it["service"], "tax_percent": float(ln.get("tax_percent") or 0),
                    "tax_amount": float(tax), "total_amount": float(amount + tax)}
        out.append(row)
    return out


async def party(reader, party_id):
    return (await reader.get(f"/api/parties/{party_id}")).get("party") or {}


LINE_COLUMNS = [field("item_id", "Item", "option", True, option="items", about="options/items?party_id=&site_id= ; unit = item ka `unit` (ya `units` me se)"),
                field("unit", "Unit", "text", True), field("quantity", "Quantity", "number", True), field("rate", "Rate", "money", True),
                field("wp_stage_id", "Kaam ka stage (optional)", "option", option="stages")]
PRICING = [field("discount_type", "Discount", "choice", choices=DISCOUNT, default="flat"), field("discount_value", "Discount value", "number", default=0),
           *[f for c, label in (("transport", "Transport"), ("labour", "Labour Charge"), ("other", "Other Charge"))
             for f in (field(f"{c}_charge", label, "money", default=0), field(f"{c}_gst_percent", f"{label} GST %", "number", default=0))],
           field("gst_percent", "GST % (maal par, discount ke baad)", "number", default=0)]


# ── Supplier Challan ──

async def challan_options(reader, user: dict, values: dict, name: str) -> list[dict]:
    return await (items(reader, values, "material", can(user, "operations.challan.view")) if name == "items" else stages(user, values))


def challan_check(v):
    if not str(v.get("company_challan_no") or "").strip():
        return ["Company Challan No likhiye (supplier ke kaagaz par likha number)"]
    return lines_check(v.get("line_items"))


async def challan_body(reader, user, v):
    p = await party(reader, v["party_id"])
    if p.get("party_type") != "supplier":
        raise Refuse("Challan sirf supplier ka: supplier chuniye")
    lines = await resolved_lines(reader, v, "material", False)
    figures = price(v, v["line_items"])
    return {"challan_date": v["challan_date"], "site_id": v["site_id"], "party_id": v["party_id"], "party_name": p.get("name", ""), "party_type": "supplier",
            "company_challan_no": str(v["company_challan_no"]).strip(), "vehicle_no": str(v.get("vehicle_no") or "").strip(), "remarks": str(v.get("remarks") or ""),
            **priced(v, figures), "line_items": lines, "confirm_duplicate": bool(v.get("confirm_duplicate"))}


def challan_preview(saved, v):
    c = doc(saved, "challans") or {}
    stock = [s for s in saved if s["collection"] == "stock_transactions" and not s["before"]]
    return [line("Challan number (save par yahi ya agla)", c.get("challan_no"), "text"), line("Maal (subtotal)", c.get("total_amount")),
            *([line("Discount", c["discount_amount"])] if c.get("discount_amount") else []), *([line("GST", c["gst_amount"])] if c.get("gst_amount") else []),
            line("Kul (grand total)", c.get("grand_total")), line("Stock me aayega", f"{len(stock)} line", "text"),
            line("Audit", "Haan" if c.get("is_audit") else "Nahi", "text"), line("Checking", "Unchecked", "text")]


register({
    "key": "challan", "name": "Supplier Challan", "about": "Supplier se aaya maal (stock me aata hai).", "website": "/challans/new", "path": "/api/challans",
    "right": "operations.challan.create", "module": "challans",
    "fields": [field("challan_date", "Challan date", "date", True, default="today"), field("site_id", "Site", "list", True, lst="sites"),
               field("party_id", "Supplier", "list", True, lst="parties", about="parties list, filter type = supplier"),
               field("company_challan_no", "Company Challan No (supplier ke kaagaz par)", "text", True), field("vehicle_no", "Vehicle no", "text"),
               field("line_items", "Maal ki lines", "lines", True, columns=LINE_COLUMNS, most=50), *PRICING, field("remarks", "Remarks", "text"),
               field("confirm_duplicate", "Phir bhi save (same challan no ki chetavni ke baad)", "flag", default=False,
                     about="Sirf jab Jaanch ne same number ki chetavni di aur aadmi ne 'phir bhi' chuna")],
    "options": challan_options, "check": challan_check, "build": challan_body, "preview": challan_preview,
    "entry": lambda r: ((r.get("challan") or {}).get("id") or r.get("id"), (r.get("challan") or {}).get("challan_no") or r.get("challan_no")),
})


# ── Individual Bill (subcontractor / labour contractor / staff claim / other non-supplier types) ──

async def bill_options(reader, user: dict, values: dict, name: str) -> list[dict]:
    if name == "bill_types":   # the website form's list: its built-in types, then the company's own (never supplier / transfer / lender)
        rows = (await reader.get("/api/bill-types")).get("bill_types") or []
        own = [{"id": bt["code"], "name": bt.get("label") or bt.get("name") or bt["code"], "party_type": bt.get("party_type") or bt.get("party_type_code") or "supplier"}
               for bt in rows if bt.get("is_active", True) is not False and bt["code"] not in (*BUILT_IN, "supplier_bill", "site_transfer_bill")]
        return [{"id": k, "name": n, "party_type": BILL_TYPES[k]} for k, n in BUILT_IN.items()] + [t for t in own if t["party_type"] not in NOT_HERE]
    return await (items(reader, values, sees=can(user, "finance.bill.view")) if name == "items" else stages(user, values))


def bill_check(v):
    if v.get("party_type") in NOT_HERE and not (v.get("bill_type") == OFFICE and v.get("party_type") == "supplier"):
        return ["Supplier ka maal Challan se aata hai: supplier Bill app se nahi banta"] if v.get("party_type") == "supplier" else ["Is party type ka Bill app se nahi banta"]
    return lines_check(v.get("line_items"))


async def bill_body(reader, user, v):
    types = {t["id"]: t for t in await bill_options(reader, user, v, "bill_types")}
    if v["bill_type"] not in types:
        raise Refuse("Yeh bill type app se nahi banta (supplier ka maal Challan se)")
    p = await party(reader, v["party_id"])
    office = v["bill_type"] == OFFICE and p.get("party_type") == "supplier"
    if (p.get("party_type") in NOT_HERE and not office) or p.get("party_type") != v["party_type"]:
        raise Refuse("Supplier ka maal Challan se aata hai: supplier Bill app se nahi banta" if p.get("party_type") == "supplier" else "Party is party type ki nahi")
    default_stage = next((s["id"] for s in await stages(user, v) if s["default"]), "")
    lines = [{**ln, "wp_stage_id": ln["wp_stage_id"] or default_stage} for ln in await resolved_lines(reader, v, None, True)]
    figures = price(v, v["line_items"])
    return {"bill_date": v["bill_date"], "bill_type": v["bill_type"], "site_id": v["site_id"], "party_id": v["party_id"], "party_name": p.get("name", ""),
            "party_type": v["party_type"], "due_date": v.get("due_date") or "", "supplier_invoice_no": str(v.get("supplier_invoice_no") or ""),
            "remarks": str(v.get("remarks") or ""), **priced(v, figures), "retention_amount": float(v.get("retention_amount") or 0),
            **({"is_audit": True} if (v.get("withholding_amount") or 0) > 0 else {}),   # website: TDS withheld keeps the bill In Audit
            "withholding_amount": float(v.get("withholding_amount") or 0), "party_bank_account_id": None, "pay_from_bank_account_id": None,
            "challan_refs": [], "confirm_challan_warnings": bool(v.get("confirm_duplicate")), "line_items": lines,
            "subtotal": float(figures["subtotal"]), "tax_amount": float(figures["line_tax"] + figures["gst"]), "total_amount": float(figures["subtotal"])}


def bill_preview(saved, v):
    b = doc(saved, "bills") or {}
    held = (b.get("retention_amount") or 0) + (b.get("withholding_amount") or 0)
    return [line("Bill number (save par yahi ya agla)", b.get("bill_no"), "text"), line("Subtotal", b.get("subtotal")),
            *([line("GST / tax", b["tax_amount"])] if b.get("tax_amount") else []), line("Kul (grand total)", b.get("grand_total")),
            *([line("Retention + Individual TDS roka", held), line("Abhi dena (initial payable)", round((b.get("grand_total") or 0) - held, 2))] if held else []),
            line("Checking", "Unchecked", "text")]


register({
    "key": "bill", "name": "Individual Bill", "about": "Subcontractor, labour contractor, staff claim jaise bill. Supplier ka maal sirf Challan se.",
    "website": "/bills/new", "path": "/api/bills", "right": "finance.bill.create", "module": "bills",
    "fields": [field("bill_type", "Bill type", "option", True, option="bill_types", about="Chunte hi party type usi ka (option ka party_type)."),
               field("bill_date", "Bill date", "date", True, default="today"), field("site_id", "Site", "list", True, lst="sites"),
               field("party_type", "Party type", "list", True, lst="party-types", about="Supplier / Tax Office / Lender nahi (Supplier sirf Office Expense me)"),
               field("party_id", "Party", "list", True, lst="parties", about="parties list, filter type = party_type"),
               field("due_date", "Due date", "date"), field("supplier_invoice_no", "Party ka bill / invoice no", "text"),
               field("line_items", "Bill ki lines", "lines", True, most=50, columns=[*LINE_COLUMNS[:4], field("tax_percent", "Line tax %", "number", default=0),
                                                                                      field("description", "Description", "text"), LINE_COLUMNS[4]]),
               *PRICING, field("retention_amount", "Retention held", "money", default=0, when={"field": "party_type", "in": ["labour", "labour_contractor", "subcontractor"]}),
               field("withholding_amount", "Individual TDS withheld", "money", default=0, when={"field": "party_type", "in": ["labour", "labour_contractor", "subcontractor"]}),
               field("remarks", "Remarks", "text"),
               field("confirm_duplicate", "Phir bhi save (chetavni ke baad)", "flag", default=False)],
    "options": bill_options, "check": bill_check, "build": bill_body, "preview": bill_preview,
    "entry": lambda r: ((r.get("bill") or {}).get("id") or r.get("id"), (r.get("bill") or {}).get("bill_no") or r.get("bill_no")),
})
