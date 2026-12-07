"""Chapters about people: Dues and advances, the Individuals register and one page per party.

A party is never shown as a list of its bills or payments: only where it stands (billed, paid, due or advance).
"""
import asyncio
from collections import defaultdict
from datetime import date

from . import blocks as b
from .filters import day_text, describe, period_text
from .positions import idle_days

BILL_LABELS = {"bills": "Bills", "challans": "Bina-bill challan", "opening": "Opening due", "salary": "Salary earned", "loan": "Loan principal", "interest": "Interest", "other": "Other"}
PAY_LABELS = {"cash": "Cash / bank paid", "tds": "Individual TDS (your entry)", "advance": "Advance (net)", "recovery": "Salary recovery",
              "opening_advance": "Opening advance", "other": "Other"}
BANDS = ("0–30 days", "31–60 days", "61–90 days", "Over 90 days", "Never paid")
HEADLINE = {"DUE": "Due to this party", "ADVANCE": "Advance with this party", "SETTLED": "Settled"}
USED = ("sites", "party", "period")
SUMS = ("brought", "billed", "paid", "due", "advance")
MONEY = [b.col("brought", "Due brought forward", "money"), b.col("billed", "Billed", "money"), b.col("paid", "Paid", "money"), b.col("due", "Due", "money"),
         b.col("advance", "Advance", "money")]


def band(days):
    return 4 if days is None else 0 if days <= 30 else 1 if days <= 60 else 2 if days <= 90 else 3


def month_text(month):
    return date.fromisoformat(month + "-01").strftime("%b %Y")


def add(rows, keys=SUMS):
    return {k: round(sum(r.get(k) or 0 for r in rows), 2) for k in keys}


def figures(pos):
    """One position as the book writes it: due and advance are two columns, never a sign."""
    return {"brought": 0 - pos["before_balance"], "billed": pos["bill_total"], "paid": pos["pay_total"], "due": max(-pos["balance"], 0), "advance": max(pos["balance"], 0)}


def line(entry, label, end):
    party, sub = entry["party"], entry["subtotal"]
    return {"id": party["id"], "party": party["name"], "type": label(party.get("party_type")), **figures(sub), "status": sub["balance_remarks"].title(),
            "last_bill": entry["last_bill"] or None, "last_paid": entry["last_paid"] or None, "idle": idle_days(entry, end)}


async def earlier(ctx):
    return {p["party"]["id"]: p["subtotal"] for p in (await ctx.positions(ctx.was))["parties"]} if ctx.was else {}


def due_then(old, rows):
    return round(sum(max(-old[r["id"]]["balance"], 0) for r in rows if r["id"] in old), 2) if old else None


async def families(ctx):
    """Payables and receivables by kind, from the Party Summary report's own engine."""
    nat = await ctx.natives()
    owed = defaultdict(lambda: [0, 0.0])
    for row in nat["sections"].get("payables") or []:
        cell = owed[row.get("family_label") or row.get("family") or "Other"]
        cell[0], cell[1] = cell[0] + 1, cell[1] + (row.get("amount") or 0)
    rows = [{"side": "Payable", "kind": kind, "count": count, "amount": round(amount, 2)} for kind, (count, amount) in sorted(owed.items(), key=lambda kv: -kv[1][1])]
    rows += [{"side": "Receivable", "kind": f.get("family_label") or f.get("family"), "count": f.get("count"), "amount": f.get("amount")}
             for f in nat["sections"].get("by_family") or []]
    return rows, nat.get("basis") or ""


async def dues(ctx):
    pos, masters, old = await asyncio.gather(ctx.positions(), ctx.masters(), earlier(ctx))
    state, unit = ctx.state, ctx.state.unit
    rows = [line(e, masters["type_label"], ctx.end) for e in pos["parties"]]
    due = sorted((r for r in rows if r["status"] == "Due"), key=lambda r: -r["due"])
    adv = sorted((r for r in rows if r["status"] == "Advance"), key=lambda r: -r["advance"])
    total_due, total_adv = round(sum(r["due"] for r in due), 2), round(sum(r["advance"] for r in adv), 2)
    by_type, heat, by_site = defaultdict(float), defaultdict(lambda: [0.0] * len(BANDS)), defaultdict(float)
    for r in due:
        by_type[r["type"]] += r["due"]
        heat[r["type"]][band(r["idle"])] += r["due"]
    for entry in pos["parties"]:
        for cell in entry["rows"]:
            if round(cell["balance"]) < 0:
                by_site[cell["site_name"]] -= cell["balance"]
    bands = [{"type": kind, **{f"b{i}": round(v, 2) or None for i, v in enumerate(vals)}, "total": round(sum(vals), 2)}
             for kind, vals in sorted(heat.items(), key=lambda kv: -sum(kv[1]))]
    band_cols = [b.col("type", "Party type"), *(b.col(f"b{i}", name, "money") for i, name in enumerate(BANDS)), b.col("total", "Total due", "money")]
    plain = not (state.party_types or state.party_ids or state.positions or state.due_above or state.unpaid_days)
    kinds, basis = await families(ctx) if plain else ([], "")
    never, stale = [r for r in due if r["idle"] is None], [r for r in due if r["idle"] is not None and r["idle"] > 90]
    seen = [b.col("last_bill", "Last bill", "date"), b.col("last_paid", "Last payment", "date")]
    return b.section("dues", "Dues and advances", "Who is to be paid, who holds an advance, and for how long.", [
        b.headline("Total due to parties", total_due, sub=f"{b.many(len(due), 'party is', 'parties are')} due · {b.many(len(adv), 'party holds', 'parties hold')} an advance of "
                   f"{b.fmt(total_adv, 'money', unit, True)} · as of {day_text(ctx.end)}", was=due_then(old, rows)),
        b.tiles([b.tile("Total due", total_due, tone="rose"), b.tile("Parties due", len(due), "count", "navy"),
                 b.tile("Advance with parties", total_adv, tone="purple"), b.tile("Parties in advance", len(adv), "count", "teal"),
                 b.tile("Settled parties", len(rows) - len(due) - len(adv), "count", "slate"),
                 b.tile("Largest due", due[0]["due"] if due else 0, tone="gold", sub=due[0]["party"] if due else ""),
                 b.tile("Never paid", len(never), "count", "rose", sub=b.fmt(sum(r["due"] for r in never), "money", unit, True)),
                 b.tile("Not paid for 90+ days", len(stale), "count", "blue", sub=b.fmt(sum(r["due"] for r in stale), "money", unit, True))]),
        b.donut("Due by party type", sorted(by_type.items(), key=lambda kv: -kv[1]), center="due"),
        b.table("Due by days since last payment · party type × band", band_cols, bands,
                {"type": "All parties", **{f"b{i}": round(sum(v[i] for v in heat.values()), 2) for i in range(len(BANDS))}, "total": total_due},
                heat=[f"b{i}" for i in range(len(BANDS))]),
        b.bars("Top dues", [(r["party"], r["due"]) for r in due]),
        b.bars("Due by site", sorted(by_site.items(), key=lambda kv: -kv[1])),
        b.bars("Top advances", [(r["party"], r["advance"]) for r in adv], limit=10),
        b.table(f"Dues list ({len(due)})", [b.col("party", "Party"), b.col("type", "Type"), b.col("billed", "Billed", "money"), b.col("paid", "Paid", "money"),
                                             b.col("due", "Due", "money"), *seen, b.col("idle", "Days since payment", "count")], due,
                {"party": "Total due", **add(due, ("billed", "paid", "due"))}),
        b.table(f"Advances list ({len(adv)})", [b.col("party", "Party"), b.col("type", "Type"), b.col("billed", "Billed", "money"), b.col("paid", "Paid", "money"),
                                                 b.col("advance", "Advance", "money"), *seen], adv, {"party": "Total advance", **add(adv, ("billed", "paid", "advance"))}),
        kinds and b.table("Payables and receivables by kind · whole company", [b.col("side", "Side"), b.col("kind", "Kind"), b.col("count", "Entries", "count"),
                                                                              b.col("amount", "Amount", "money")], kinds, note=basis)],
        used=describe(state, masters, USED))


async def register(ctx):
    pos, masters, old = await asyncio.gather(ctx.positions(), ctx.masters(), earlier(ctx))
    rows = sorted((line(e, masters["type_label"], ctx.end) for e in pos["parties"]), key=lambda r: (r["type"], r["party"].lower()))
    for r in rows:
        r["billed_was"], r["paid_was"] = (old.get(r["id"]) or {}).get("bill_total"), (old.get(r["id"]) or {}).get("pay_total")
    listed, by_type = [], defaultdict(float)
    for kind in dict.fromkeys(r["type"] for r in rows):
        mine = [r for r in rows if r["type"] == kind]
        by_type[kind] = sum(r["billed"] for r in mine)
        listed += [*mine, {"party": f"{kind} · total", "type": b.many(len(mine), "party", "parties"), **add(mine), "_total": True}]
    months = defaultdict(lambda: [0.0, 0.0])
    for entry in pos["parties"]:
        for m in entry["months"]:
            months[m["month"]][0] += m["bill"]
            months[m["month"]][1] += m["paid"]
    shown = sorted(months)[-12:]
    total = add(rows)
    was = add([{"billed": r["billed_was"], "paid": r["paid_was"]} for r in rows], ("billed", "paid")) if old else {}
    count = lambda word: len([r for r in rows if r["status"] == word])  # noqa: E731
    compare = [b.col("billed_was", "Billed earlier", "money"), b.col("paid_was", "Paid earlier", "money")] if old else []
    failed = ", ".join(i["party_name"] for i in pos["incomplete"])
    return b.section("register", "Individuals register", "Every party in one list: billed, paid, due or advance, and status.", [
        b.headline("Parties in this register", len(rows), "count", sub=f"billed {b.fmt(total['billed'], 'money', ctx.state.unit, True)} · paid "
                   f"{b.fmt(total['paid'], 'money', ctx.state.unit, True)} · {period_text(ctx.span)}"),
        b.tiles([b.tile("Billed", total["billed"], tone="blue", was=was.get("billed")), b.tile("Paid", total["paid"], tone="green", was=was.get("paid")),
                 b.tile("Due at the end", total["due"], tone="rose"), b.tile("Advance at the end", total["advance"], tone="purple"),
                 b.tile("Due brought forward", total["brought"], tone="slate"), b.tile("Parties due", count("Due"), "count", "navy"),
                 b.tile("Parties in advance", count("Advance"), "count", "teal"), b.tile("Settled parties", count("Settled"), "count", "gold")]),
        b.donut("Billed by party type", sorted(by_type.items(), key=lambda kv: -kv[1]), center="billed"),
        shown and b.columns("Billed and paid by month" + (" · last 12 months" if len(months) > 12 else ""), [month_text(m) for m in shown],
                            [("Billed", [round(months[m][0], 2) for m in shown]), ("Paid", [round(months[m][1], 2) for m in shown])]),
        b.table(f"Individuals register ({len(rows)} parties)", [b.col("party", "Party"), b.col("type", "Type", pdf=False), *MONEY, b.col("status", "Status"),
                                                                 b.col("last_bill", "Last bill", "date"), b.col("last_paid", "Last payment", "date"), *compare], listed,
                {"party": "Grand total", "type": b.many(len(rows), "party", "parties"), **total},
                note="Due at the end = Due brought forward + Billed − Paid. A minus figure under Due brought forward is an advance brought forward."),
        failed and b.note(f"Ledger could not be read for: {failed}. These parties are shown without figures.")],
        used=describe(ctx.state, masters, USED))


def brief(sub):
    """The party's ledger in a few lines: what came forward, what was billed, what was paid, what is left."""
    rows = [{"line": "Advance brought forward" if sub["before_balance"] > 0 else "Due brought forward", "amount": abs(sub["before_balance"])}]
    rows += [{"line": "+ " + BILL_LABELS.get(key, key.title()), "amount": value} for key, value in sub["bill_parts"].items()]
    rows.append({"line": "Billed in the period", "amount": sub["bill_total"], "_total": True})
    rows += [{"line": "− " + PAY_LABELS.get(key, key.title()), "amount": value} for key, value in sub["pay_parts"].items()]
    rows.append({"line": "Paid in the period", "amount": sub["pay_total"], "_total": True})
    return rows


async def parties(ctx):
    pos, masters, buys, old = await asyncio.gather(ctx.positions(), ctx.masters(), ctx.purchases(), earlier(ctx))
    label, unit, pages = masters["type_label"], ctx.state.unit, []
    supplied = {p["party_id"]: p for p in buys["parties"]}
    for entry in pos["parties"]:
        party, sub, was = entry["party"], entry["subtotal"], old.get(entry["party"]["id"])
        word, days, bought = sub["balance_remarks"], idle_days(entry, ctx.end), supplied.get(party["id"])
        months = [{"month": month_text(m["month"]), "billed": m["bill"], "paid": m["paid"], "net": round(m["bill"] - m["paid"], 2)} for m in entry["months"]]
        places = [{"site": r["site_name"], **figures(r)} for r in entry["rows"]]
        material = [{"item": i["item"], "unit": i["unit"], "qty": i["qty"], "value": i["value"], "sites": ", ".join(s["site"] for s in i["sites"]), "docs": i["doc_count"]}
                    for i in (bought or {}).get("items") or []]
        pages.append(b.entity(party["id"], party["name"], " · ".join(x for x in (label(party.get("party_type")), party.get("phone"),
                                                                                  party.get("gstin") and f"GSTIN {party['gstin']}") if x), [
            b.headline(HEADLINE[word], abs(sub["balance"]), sub=f"billed {b.fmt(sub['bill_total'], 'money', unit, True)} · paid {b.fmt(sub['pay_total'], 'money', unit, True)} · "
                                                                 f"{period_text(ctx.span)}"),
            b.tiles([b.tile("Billed", sub["bill_total"], tone="blue", was=was and was["bill_total"]), b.tile("Paid", sub["pay_total"], tone="green", was=was and was["pay_total"]),
                     b.tile("Advance brought forward" if sub["before_balance"] > 0 else "Due brought forward", abs(sub["before_balance"]), tone="slate"),
                     b.tile("Largest bill", entry["largest_bill"], tone="gold"), b.tile("Bills", entry["bills"], "count", "navy"),
                     b.tile("Payments", entry["payments"], "count", "teal"), b.tile("Last bill", entry["last_bill"] or None, "date", "purple"),
                     b.tile("Last payment", entry["last_paid"] or None, "date", "rose", sub=f"{b.many(days, 'day')} ago" if days is not None else "")]),
            b.facts([("Sites", ", ".join(r["site"] for r in places)),
                     ("Earlier period", was and f"{period_text(ctx.was)}: billed {b.fmt(was['bill_total'], 'money', unit, True)} · paid "
                                                f"{b.fmt(was['pay_total'], 'money', unit, True)} · {was['balance_remarks'].lower()} {b.fmt(abs(was['balance']), 'money', unit, True)}"),
                     ("Ledger", entry["ledger_error"] and f"could not be read ({entry['ledger_error']})")]),
            len(months) > 1 and b.columns("Billed and paid by month", [m["month"] for m in months[-12:]],
                                          [("Billed", [m["billed"] for m in months[-12:]]), ("Paid", [m["paid"] for m in months[-12:]])]),
            b.table("Ledger in brief", [b.col("line", "Particular"), b.col("amount", "Amount", "money")], brief(sub),
                    {"line": {"DUE": "Due at the end", "ADVANCE": "Advance at the end", "SETTLED": "Settled at the end"}[word], "amount": abs(sub["balance"])}),
            places and b.table("Site-wise position", [b.col("site", "Site"), *MONEY], places, {"site": "All sites", **figures(sub)}),
            months and b.table("Month by month", [b.col("month", "Month"), b.col("billed", "Billed", "money"), b.col("paid", "Paid", "money"),
                                                  b.col("net", "Billed − paid", "money")], months, {"month": "Period", **add(months, ("billed", "paid", "net"))}),
            material and b.table("Material supplied in the period", [b.col("item", "Material"), b.col("unit", "Unit"), b.col("qty", "Qty", "qty"), b.col("value", "Value", "money"),
                                                                     b.col("sites", "Sites"), b.col("docs", "Challans / bills", "count")], material,
                                 {"item": "Total", "value": bought["total_value"], "docs": bought["doc_count"]})], tag=word))
    return b.section("parties", "Party pages", "One page per party: where it stands, site by site and month by month.", [
        b.headline("Party pages", len(pages), "count", sub="one page per party, in A to Z order")], pages, "Party", describe(ctx.state, masters, USED))
