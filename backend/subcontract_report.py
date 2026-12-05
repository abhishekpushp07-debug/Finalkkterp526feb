"""S7 Subcontract report (owner 2026-12-03). Read only. Every contractor -> their thekas: kimat, kaam / haazri, bill, katauti, GST,
retention, baaki; and the contractor's ledger position (bills, paid, retention held, payable now, advance, balance) from the supplier report.

Period rule: bill, katauti, GST, kaam and haazri are for From..To (From empty = from the start); retention held, baaki, bina-bill
entries and the ledger position are as of To. Paid exists only per contractor (payments go to the contractor, not to a theka).
A bill that covers more than one theka is shared by each theka's kaam + Fixed amount; the last theka takes the paisa remainder."""
import asyncio
from collections import defaultdict
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException

from bill_settlement_core import positions
from deps import db
from rejected_rule import counting
from labour_deals import sees_money
from labour_register import DAY_TYPES, PUBLIC, today
from master_changes import GONE
from subcontracts import a_date, shown, unit_key, works_of
from supplier_settlement import money
from transaction_queries import site_scope

STATUSES = ("active", "closed")
BILL_FIELDS = {"_id": 0, "id": 1, "bill_no": 1, "bill_date": 1, "grand_total": 1, "gst_amount": 1, "retention_amount": 1, "withholding_amount": 1,
               "settlement_contract_version": 1, "checked_status": 1, "sc_parts": 1, "sc_totals": 1, "register_refs": 1, "subcontract_ids": 1, "site_id": 1}
ENTRY_FIELDS = {"_id": 0, "subcontract_id": 1, "entry_date": 1, "bill_id": 1, "total_amount": 1,
                "attendance.item_id": 1, "attendance.item_name": 1, "attendance.day_type": 1, "attendance.count": 1, "attendance.amount": 1,
                "work.item_id": 1, "work.item_name": 1, "work.unit": 1, "work.quantity": 1, "work.amount": 1}
LEDGER_KEYS = (("billed", "period_invoice_face"), ("paid", "period_cash_paid"), ("retention_held", "held_retention"), ("payable_now", "payable_now"),
               ("advance", "unapplied_advance"), ("liability", "supplier_liability"), ("balance", "net_position"))
MONEY_KEYS = ("billed_gross", "billed_gross_to_date", "katauti", "gst", "bill_net", "retention_kept", "retention_held")
CENT = Decimal("0.01")


def dec(value):
    return Decimal(str(value or 0))


def ids_of(value):
    return list(dict.fromkeys(x.strip() for x in (value or "").split(",") if x.strip()))[:300]


def split(total, shares):
    """total over the shares in proportion; the last share takes the paisa remainder so the parts add up to total exactly."""
    keys, whole, total = list(shares), sum(shares.values(), Decimal(0)), dec(total)
    out, used = {}, Decimal(0)
    for key in keys[:-1]:
        out[key] = (total * shares[key] / whole).quantize(CENT, ROUND_HALF_UP) if whole else Decimal(0)
        used += out[key]
    out[keys[-1]] = total - used
    return out


def period_of(date_from, date_to):
    end = a_date(date_to, "'Tak' tareekh") if date_to else today()
    start = a_date(date_from, "'Se' tareekh") if date_from else None
    if start and start > end:
        raise HTTPException(400, "'Se' tareekh 'Tak' se pehle ki honi chahiye")
    return start, end


async def entry_facts(cid, ids, start, end):
    """Per theka: kaam matra (period and up to To), haazri din (period), entry rakam (period), bina-bill entries (up to To)."""
    out = {t: {"kaam": {}, "haazri": {}, "entries": 0, "haazri_amount": Decimal(0), "kaam_amount": Decimal(0), "unbilled": 0, "unbilled_amount": Decimal(0)} for t in ids}
    rows = await db.labour_register.find(counting({"company_id": cid, "subcontract_id": {"$in": ids}, "status": "active", "entry_date": {"$lte": end}}),
                                         ENTRY_FIELDS).to_list(None)
    billed_by = {b["id"]: b["bill_date"] for b in await db.bills.find(counting({"company_id": cid, "id": {"$in": list({e["bill_id"] for e in rows if e.get("bill_id")})}}),
                                                                     {"_id": 0, "id": 1, "bill_date": 1}).to_list(None)}
    for e in rows:
        f, inside = out[e["subcontract_id"]], not start or e["entry_date"] >= start
        if not e.get("bill_id") or billed_by.get(e["bill_id"], "") > end:  # billed only after To: on To it was still bina-bill
            f["unbilled"] += 1
            f["unbilled_amount"] += dec(e.get("total_amount"))
        for w in e.get("work") or []:
            row = f["kaam"].setdefault((w.get("item_id"), unit_key(w.get("unit"))), {"item_name": w.get("item_name"), "unit": w.get("unit"), "qty": 0.0, "qty_to_date": 0.0})
            row["qty_to_date"] += w.get("quantity") or 0
            if inside:
                row["qty"] += w.get("quantity") or 0
                f["kaam_amount"] += dec(w.get("amount"))
        if not inside:
            continue
        f["entries"] += 1
        for a in e.get("attendance") or []:
            row = f["haazri"].setdefault(a.get("item_id"), {"item_name": a.get("item_name"), "days": 0.0, "overtime": 0.0})
            if a.get("day_type") == "overtime":
                row["overtime"] += a.get("count") or 0
            else:
                row["days"] += (a.get("count") or 0) * DAY_TYPES.get(a.get("day_type"), ("", 1.0))[1]
            f["haazri_amount"] += dec(a.get("amount"))
    return out


async def bill_facts(cid, ids, start, end):
    """Per theka: its share of every subcontract bill up to To (money for From..To, retention held as of To) and the bill list."""
    out = {t: {"money": defaultdict(Decimal), "bills": []} for t in ids}
    bills = await db.bills.find(counting({"company_id": cid, "subcontract_ids": {"$in": ids}, "status": {"$ne": "cancelled"}, "bill_date": {"$lte": end}}),
                                BILL_FIELDS).sort("bill_date", 1).to_list(None)
    pos = await positions(cid, bills, end)
    for b in bills:
        shares = {tid: sum((dec(r.get("amount")) for r in b.get("register_refs") or [] if r.get("theka_id") == tid), Decimal(0))
                  + sum((dec(p.get("amount")) for p in b.get("sc_parts") or [] if p.get("theka_id") == tid), Decimal(0)) for tid in b.get("subcontract_ids") or []}
        if not shares:
            continue
        t, p = b.get("sc_totals") or {}, pos.get(b["id"], {})
        parts = {k: split(v, shares) for k, v in (("katauti", dec(t.get("katauti_before")) + dec(t.get("katauti_after"))), ("gst", b.get("gst_amount")),
                                                   ("bill_net", b.get("grand_total")), ("retention_kept", b.get("retention_amount")), ("retention_held", p.get("retention_held")))}
        inside = not start or b["bill_date"] >= start
        for tid, share in shares.items():
            if tid not in out:
                continue
            m = out[tid]["money"]
            m["billed_gross_to_date"] += share
            m["retention_held"] += parts["retention_held"][tid]
            if inside:
                m["billed_gross"] += share
                for k in ("katauti", "gst", "bill_net", "retention_kept"):
                    m[k] += parts[k][tid]
            out[tid]["bills"].append({"id": b["id"], "bill_no": b.get("bill_no"), "bill_date": b["bill_date"], "in_period": inside, "share": money(share),
                                      "bill_net": money(parts["bill_net"][tid]), "retention_held": money(parts["retention_held"][tid]),
                                      "checked_status": b.get("checked_status"), "shared": len(shares) > 1})
    return out


async def ledgers(user, start, end, site_ids, party_ids, types):
    """The contractor's own position from the supplier report (the same numbers as Ledgers / Dues), summed over the chosen sites."""
    from supplier_reports import supplier_report
    if not party_ids:
        return {}
    result = await supplier_report(user, start, end, site_ids=site_ids or None, party_ids=party_ids, party_types=sorted(types))
    out = defaultdict(lambda: {k: Decimal(0) for k, _ in LEDGER_KEYS})
    for row in result["table"]:
        for key, src in LEDGER_KEYS:
            out[row["supplier_id"]][key] += dec(row.get(src))
    return {pid: {k: money(v) for k, v in row.items()} for pid, row in out.items()}


def theka_row(theka, works, sites, entry, bill):
    view = shown(theka, works, True)
    work = works.get(theka["work_id"]) or {}
    m = {k: money(bill["money"][k]) for k in MONEY_KEYS}
    total = view["worth"]["total"]
    m["baaki"] = money(dec(total) - dec(m["billed_gross_to_date"])) if total else None
    planned, plan_unit = work.get("planned_qty"), unit_key(work.get("unit_symbol"))
    kaam = []
    for (_, unit), row in sorted(entry["kaam"].items(), key=lambda kv: kv[1]["item_name"] or ""):
        in_plan = bool(planned) and unit == plan_unit
        kaam.append({**row, "qty": round(row["qty"], 4), "qty_to_date": round(row["qty_to_date"], 4),
                     "plan_pct": round(row["qty_to_date"] * 100 / planned, 1) if in_plan else None, "over": in_plan and row["qty_to_date"] > planned + 1e-9})
    return {"id": theka["id"], "site_id": theka["site_id"], "site_name": sites.get(theka["site_id"], ""), "work_id": theka["work_id"], "work_name": view["work_name"],
            "work_status": view.get("work_status"), "status": theka.get("status"), "start_date": theka.get("start_date"), "party_id": theka["party_id"],
            "kimat": view["worth"], "plan": {"qty": planned, "unit": work.get("unit_symbol")}, "kaam": kaam,
            "haazri": [{**r, "days": round(r["days"], 4), "overtime": round(r["overtime"], 4)} for r in sorted(entry["haazri"].values(), key=lambda r: r["item_name"] or "")],
            "entries": entry["entries"], "entry_amount": {"haazri": money(entry["haazri_amount"]), "kaam": money(entry["kaam_amount"]),
                                                          "total": money(entry["haazri_amount"] + entry["kaam_amount"])},
            "unbilled": {"count": entry["unbilled"], "amount": money(entry["unbilled_amount"])}, "money": m, "bills": bill["bills"]}


def add_up(rows, keys):
    return {k: money(sum((dec((r.get(k) if isinstance(r, dict) else 0)) for r in rows), Decimal(0))) for k in keys}


async def report(user, site_ids=None, party_ids=None, work_ids=None, status=None, date_from=None, date_to=None):
    if not sees_money(user):
        raise HTTPException(403, "Subcontract ki rakam dekhne ki ijazat nahi (Owner, Super Admin ya bill banane wale)")
    if status not in (None, "", "all", *STATUSES):
        raise HTTPException(400, "Status: active, closed ya all")
    cid, (start, end) = user["company_id"], period_of(date_from, date_to)
    scope, parties, works_wanted = site_scope(user, site_ids or None), ids_of(party_ids), ids_of(work_ids)
    query = {"company_id": cid, "status": status if status in STATUSES else GONE, **scope,
             **({"party_id": {"$in": parties}} if parties else {}), **({"work_id": {"$in": works_wanted}} if works_wanted else {})}
    thekas, every = await asyncio.gather(
        db.subcontracts.find(query, PUBLIC).sort("created_at", 1).to_list(None),
        db.subcontracts.find({"company_id": cid, "status": GONE, **scope}, {"_id": 0, "party_id": 1, "work_id": 1, "site_id": 1}).to_list(None))
    ids, party_set = [t["id"] for t in thekas], list(dict.fromkeys(t["party_id"] for t in thekas))
    all_sites = {t["site_id"] for t in every}
    works, site_rows, party_rows, entries, bills = await asyncio.gather(
        works_of(cid, all_sites), db.sites.find({"company_id": cid, "id": {"$in": list(all_sites)}}, {"_id": 0, "id": 1, "name": 1}).to_list(None),
        db.parties.find({"company_id": cid, "id": {"$in": list({t["party_id"] for t in every})}}, {"_id": 0, "id": 1, "name": 1, "party_type": 1}).to_list(None),
        entry_facts(cid, ids, start, end), bill_facts(cid, ids, start, end))
    names = {p["id"]: p for p in party_rows}
    ledger = await ledgers(user, start, end, site_ids, [p for p in party_set if p in names], {names[p].get("party_type") for p in party_set if names.get(p, {}).get("party_type")})
    sites = {s["id"]: s["name"] for s in site_rows}
    grouped = defaultdict(list)
    for t in thekas:
        grouped[t["party_id"]].append(theka_row(t, works, sites, entries[t["id"]], bills[t["id"]]))
    contractors = []
    for pid in party_set:
        rows = sorted(grouped[pid], key=lambda r: (r["status"] != "active", r["site_name"].lower(), (r["work_name"] or "").lower()))
        totals = {**add_up([r["money"] for r in rows], MONEY_KEYS), "kimat": add_up([r["kimat"] for r in rows], ("total",))["total"],
                  "unbilled": add_up([r["unbilled"] for r in rows], ("amount",))["amount"],
                  "baaki": add_up([r["money"] for r in rows if r["money"]["baaki"] is not None], ("baaki",))["baaki"]}
        contractors.append({"party_id": pid, "party_name": (names.get(pid) or {}).get("name", "Subcontractor nahi mila"), "party_type": (names.get(pid) or {}).get("party_type"),
                            "thekas": rows, "totals": totals, "ledger": ledger.get(pid)})
    contractors.sort(key=lambda c: c["party_name"].lower())
    summary = {**add_up([c["totals"] for c in contractors], (*MONEY_KEYS, "kimat", "unbilled", "baaki")),
               **{f"ledger_{k}": v for k, v in add_up([c["ledger"] or {} for c in contractors], [k for k, _ in LEDGER_KEYS]).items()},
               "contractors": len(contractors), "thekas": len(thekas), "active": sum(t.get("status") == "active" for t in thekas)}
    options = {"parties": sorted(({"id": p["id"], "name": p["name"]} for p in party_rows), key=lambda o: o["name"].lower()),
               "works": sorted(({"id": w, "name": works[w]["name"], "site_name": sites.get(works[w]["site_id"], "")} for w in {t["work_id"] for t in every} if w in works),
                               key=lambda o: (o["site_name"].lower(), o["name"].lower()))}
    return {"period": {"from": start, "to": end}, "summary": summary, "contractors": contractors, "options": options,
            "basis": "Bill / katauti / GST / kaam / haazri: chuni tareekhon ke beech. Retention roka, baaki, bina-bill entries aur ledger: 'Tak' tareekh par. "
                     "Paid sirf subcontractor ka (payment subcontractor ko hota hai, subcontract ko nahi). Kai subcontracts wala bill har subcontract ke kaam + Fixed ke hisse se baanta gaya."}
