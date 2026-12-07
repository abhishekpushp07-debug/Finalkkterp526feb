"""Chapters about the company as a whole: Executive summary, Company Insights, Current Status and the site pages."""
import asyncio
import re
from collections import defaultdict

from . import blocks as b
from kharcha_live import advance_in_total
from .filters import describe, period_text

TABS = [("Financials", ["Revenue", "Current Reports", "Payments", "Cost"]), ("Status", ["Profit", "Dues", "Salary", "Analysis"]),
        ("Ad-Hoc", ["Finance", "Income", "Materials", "Loans"])]
KINDS = {"currency": "money", "percent": "pct"}
# The Current Status card, line by line, in the screen's order: (field, label, company card only).
LINES = [("status_value", "Status", False), ("total_bill_value", "Bill Value", False), ("advance_to_supplier", "Advance to Supplier", False),
         ("non_supplier_cost", "Payments to other individuals", False), ("other_cost", "Other cost", False), ("pc_cost", "PC", False),
         ("total_cost", "Total expense excl suppl", False), ("transfer_kharcha", "Site transfer kharcha", False), ("total_expense", "Total Expense", False),
         ("transfer_income", "Site transfer income", False), ("gross_received", "Gross Received", False), ("income_from_source", "Income from Source", False),
         ("cheque_received", "Cheque Received", False), ("retention_money", "Retention Money", False), ("retention_outstanding", "Retention Outstanding", False),
         ("p2_receivables", "P2 Receivables", True), ("bg_amount", "BG Amount", True), ("total_interest_accrued", "Interest Accrued", True),
         ("supplier_payment", "Supplier payment (information only)", False),
         ("salary_earned", "Salary earned (sirf baaki)", False), ("salary_paid", "Salary paid", False), ("salary_basis_difference", "Salary TDS jama (kharcha − paid)", False),
         ("cash_salary_status_value", "Status · cash-salary comparison", False)]
FORMULA = ("Status = Recognised Govt Revenue + Other Income + Site transfer income − Total Expense. "
           "Total Expense = Bill Value (supplier challan + bill difference) + payments to other individuals + other cost (byaaj diya samet) + PC "
           "+ Site transfer kharcha. Site transfer is counted per counterpart site (received more = kharcha, sent more = income); on the company card "
           "transfers between the shown sites cancel. Supplier payment and Advance to Supplier are shown for information only.")
TONE = {"status_value": "navy", "total_expense": "rose", "total_bill_value": "blue", "gross_received": "green", "cheque_received": "green",
        "income_from_source": "teal", "retention_money": "gold", "retention_outstanding": "gold"}


def screen_cards(kpis):
    """Cards in the order of the Insights screen: tab, then group, then card."""
    groups = defaultdict(list)
    for kpi in kpis:
        groups[kpi.get("group") or "Other"].append(kpi)
    groups["Current Reports"] = [*groups.pop("Suppliers", []), *groups.pop("Parties", []), *groups.pop("Expense", []), *groups.pop("Bills", [])]
    out, seen = [], set()
    for tab, names in TABS:
        for name in names:
            out += [(tab, name, kpi) for kpi in groups.get(name, [])]
            seen.add(name)
    return out + [("More", name, kpi) for name, cards in groups.items() if name not in seen for kpi in cards]


def plain(text):
    """A card's own words as a reader's book prints them: no code names, and nothing that asks to be clicked."""
    return re.sub(r"\s*[—–-]\s*click to [^.|]*", "", str(text), flags=re.I).replace("_", " ") if text else text


def card_key(kpi):
    return kpi.get("drilldown_type"), re.sub(r"\s*\(.*\)$", "", kpi["label"])


def find(kpis, start):
    return next((k for k in kpis if k["label"].startswith(start)), None) or {"value": 0}


def line_value(row, field, company):
    return (row.get("company_other_cost") or row.get("other_cost")) if company and field == "other_cost" else row.get(field)


def income(row):
    return (row.get("effective_revenue") or 0) + (row.get("income_from_source") or 0)


def card_tiles(row, was, company, title=""):
    shown = [(f, label) for f, label, only in LINES if (company or not only) and row.get(f) is not None]
    return b.tiles([b.tile(label, line_value(row, f, company), tone=TONE.get(f), was=line_value(was, f, company) if was else None) for f, label in shown], title)


async def summary(ctx):
    state, unit = ctx.state, ctx.state.unit
    st, an, pos, stock, masters, plan = await asyncio.gather(ctx.status(), ctx.analysis(), ctx.positions(), ctx.stock(), ctx.masters(), ctx.budget())
    plan = plan["totals"]
    was = (await ctx.status(ctx.was))["totals"] if ctx.was else None
    t, kpis, parts = st["totals"], an["kpis"], an.get("profit_components") or {}
    money = lambda v: b.fmt(v, "money", unit, compact=True)  # noqa: E731
    due = sorted((-p["subtotal"]["balance"] for p in pos["parties"] if p["subtotal"]["balance_remarks"] == "DUE"), reverse=True)
    adv = [p["subtotal"]["balance"] for p in pos["parties"] if p["subtotal"]["balance_remarks"] == "ADVANCE"]
    sites = sorted(st["sites"], key=lambda s: s.get("status_value") or 0)
    points = [f"Total expense {money(t.get('total_expense'))}: bills {money(t.get('total_bill_value'))}, "
              + (f"advance to supplier {money(t.get('advance_to_supplier'))}, " if advance_in_total() else "")
              + f"other cost {money(t.get('other_cost'))}, payments to other individuals {money(t.get('non_supplier_cost'))}, PC {money(t.get('pc_cost'))}"
              + (f", site transfer kharcha {money(t.get('transfer_kharcha'))}" if t.get("transfer_kharcha") else "") + "."
              + ("" if advance_in_total() or not t.get("advance_to_supplier") else f" Advance to supplier {money(t.get('advance_to_supplier'))} is information only, not kharcha."),
              due and f"{b.many(len(due), 'party is', 'parties are')} due {money(sum(due))}" + (f"; the top 3 hold {sum(due[:3]) / sum(due) * 100:.1f} % of it." if len(due) > 3 else "."),
              adv and f"{b.many(len(adv), 'party holds', 'parties hold')} an advance of {money(sum(adv))}.",
              stock["total_items"] and f"Stock on hand is worth {money(stock['total_stock_value'])} across {b.many(stock['total_items'], 'item')}.",
              plan["total_budget"] and f"Budget {money(plan['total_budget'])}: spent {money(plan['total_auto_spent'])}, Special Expense "
                                       f"{money(plan['total_special_expense'])}, budget left {money(plan['total_budget_left'])}.",
              len(sites) > 1 and f"{sites[0]['site_name']} has the lowest status ({money(sites[0].get('status_value'))}); "
                                 f"{sites[-1]['site_name']} the highest ({money(sites[-1].get('status_value'))}).",
              was and f"In {period_text(ctx.was)} the status was {money(was.get('status_value'))}; change {money((t.get('status_value') or 0) - (was.get('status_value') or 0))}."]
    spend = [("Supplier challans / bills", parts.get("supplier_bills")), ("Advance to supplier", parts.get("supplier_advance")),
             ("Site transfer kharcha", parts.get("site_transfer")), ("Payments to other individuals", parts.get("payments")), ("Staff advance", parts.get("advance")),
             ("Daily Kharch", parts.get("daily_kharch")), ("Salary", parts.get("salary")), ("Wallet", parts.get("wallet")), ("P2 commission", parts.get("commission")),
             ("BG charges", parts.get("bg_charges")), ("Govt deductions", parts.get("government")), ("PC", parts.get("pc")), ("Interest", parts.get("interest")),
             ("FD loss", parts.get("fd_loss"))]
    w = was or {}
    cards = [b.tile("Recognised income", income(t), tone="green", was=income(w) if was else None),
             b.tile("Total expense", t.get("total_expense"), tone="rose", was=w.get("total_expense")),
             b.tile("Current status", t.get("status_value"), tone="navy", was=w.get("status_value")),
             b.tile("Net profit (Insights)", an["grand_totals"].get("net_profit"), tone="gold"),
             b.tile("Bills raised", t.get("total_bill_value"), tone="blue", was=w.get("total_bill_value")),
             b.tile("Paid to suppliers", t.get("supplier_payment"), tone="teal", was=w.get("supplier_payment")),
             b.tile("Due to parties", sum(due), tone="rose", sub=f"{b.many(len(due), 'party', 'parties')}, all types"),
             b.tile("Advance with parties", sum(adv), tone="purple", sub=f"{b.many(len(adv), 'party', 'parties')}, all types"),
             b.tile("Stock on hand", stock["total_stock_value"], tone="teal", sub=b.many(stock['total_items'], "item")),
             b.tile(find(kpis, "Active Loans").get("label", "Active Loans"), find(kpis, "Active Loans")["value"], tone="slate"),
             b.tile(find(kpis, "Active Fixed Deposits").get("label", "Active Fixed Deposits"), find(kpis, "Active Fixed Deposits")["value"], tone="blue"),
             b.tile(find(kpis, "Active Bank Guarantees").get("label", "Active Bank Guarantees"), find(kpis, "Active Bank Guarantees")["value"], tone="green")]
    return b.section("summary", "Executive summary", "Where the company stands: the figures that matter, at a glance.", [
        b.headline("Current status", t.get("status_value"), sub=f"recognised income {money(income(t))} · total expense {money(t.get('total_expense'))} · {b.many(len(st['sites']), 'site')}",
                   was=w.get("status_value")),
        b.bullets(points), b.tiles(cards), b.donut("Where the expense went", spend, center="expense"),
        b.bars("Current Status by site", [(s["site_name"], s.get("status_value")) for s in sites])], used=describe(state, masters))


async def insights(ctx):
    an, masters = await asyncio.gather(ctx.analysis(), ctx.masters())
    earlier = {card_key(k): k.get("value") for k in (await ctx.analysis(ctx.was))["kpis"]} if ctx.was else {}
    cards = screen_cards(an["kpis"])
    overview, pages = [b.headline("Cards", len(cards), "count", sub="every Company Insights card, in the order of the screen")], []
    for tab, _ in [*TABS, ("More", [])]:
        mine = [c for c in cards if c[0] == tab]
        if not mine:
            continue
        overview.append(b.heading(tab))
        for group in dict.fromkeys(c[1] for c in mine):
            overview.append(b.tiles([b.tile(f"#{k['no']} {plain(k['label'])}", k.get("value"), KINDS.get(k["type"], "count"), was=earlier.get(card_key(k)))
                                     for _, g, k in mine if g == group], group))
    for tab, group, kpi in cards:
        kind, details = KINDS.get(kpi["type"], "count"), kpi.get("details") or {}
        rows = [r for r in details.get("site_breakdown") or [] if r.get("value")]
        total = sum(abs(r["value"]) for r in rows)
        outside = round((kpi.get("value") or 0) - sum(r["value"] for r in rows), 2) if rows and kind == "money" else 0
        split = [{"site": r["site"], "value": r["value"], "share": abs(r["value"]) / total * 100} for r in sorted(rows, key=lambda r: -abs(r["value"]))]
        if abs(outside) >= 1:
            split.append({"site": "Company level (not on any site)", "value": outside, "share": None})
        extra_kind = "money" if kind == "money" else "num"
        pages.append(b.entity(f"kpi-{kpi['no']}", f"#{kpi['no']} {plain(kpi['label'])}", f"{tab} · {group}", [
            b.headline(plain(kpi["label"]), kpi.get("value"), kind, was=earlier.get(card_key(kpi))),
            b.facts([("What it is", plain(details.get("note"))), ("Formula", plain(details.get("formula"))), ("Source", plain(details.get("data_source")))]),
            rows and b.bars("Site-wise", [(r["site"], r["value"]) for r in split if r["share"] is not None], kind),
            rows and b.table("Site-wise figures", [b.col("site", "Site"), b.col("value", "Value", kind), b.col("share", "Share", "pct")], split,
                             total={"site": "Card value", "value": kpi.get("value")} if kind == "money" else None),
            *[b.table(sec.get("title") or "Breakdown", [b.col("label", "Particular"), b.col("value", "Value", extra_kind)],
                      [{"label": str(r.get("label", "")), "value": r.get("value")} for r in sec.get("rows") or []])
              for sec in details.get("extra_sections") or [] if sec.get("rows")]]))
    return b.section("insights", "Company Insights", "Every card of the Insights screen, with its meaning and its site-wise figures.", overview, pages,
                     "Insights card", describe(ctx.state, masters))


def site_cards(sites, totals, was_site, name, chosen=()):
    """Every site's own card, or only the cards of the sites picked in the builder, in the screen's order;
    inactive sites come last under their own heading, as on the Current Status screen."""
    shown = [s for s in sites if s["site_id"] in chosen] if chosen else sites
    some, out, parts = len(shown) < len(sites), [], totals.get("status_segments")
    if sites:
        out.append(b.heading(f"Site cards · {len(shown)} of {b.many(len(sites), 'site')}" if some else f"Site cards · {b.many(len(sites), 'site')}"))
    if some:
        out.append(b.note("Cards are printed only for the sites picked in the builder. The Grand Total card above and the tables that follow cover every site of this book."))
    for at, s in enumerate(shown):
        if s.get("site_status") == "inactive" and (at == 0 or shown[at - 1].get("site_status") != "inactive"):
            out.append(b.heading("Inactive sites"))
            if parts:
                out.append(b.tiles([b.tile("Active sites status", parts["active"].get("status_value"), tone="teal"),
                                    b.tile("+ Inactive sites status", parts["inactive"].get("status_value"), tone="slate"),
                                    b.tile("= Company status", totals.get("status_value"), tone="navy")]))
        out.append({**card_tiles(s, was_site.get(s["site_id"]), False, name(s)), "whole": True})
    return out


async def status(ctx):
    st, masters = await asyncio.gather(ctx.status(), ctx.masters())
    old = await ctx.status(ctx.was) if ctx.was else None
    t, sites, unit = st["totals"], st["sites"], ctx.state.unit
    was_site = {s["site_id"]: s for s in old["sites"]} if old else {}
    name = lambda s: s["site_name"] + (" (Inactive)" if s.get("site_status") == "inactive" else "")  # noqa: E731
    rows = [{"site": name(s), **{f: s.get(f) for f, _, _ in LINES}, "was": (was_site.get(s["site_id"]) or {}).get("status_value")} for s in sites]
    grand = {"site": f"Grand Total · {len(sites)} sites", **{f: line_value(t, f, True) for f, _, _ in LINES}, "was": old["totals"].get("status_value") if old else None}
    cols = lambda fields: [b.col("site", "Site"), *(b.col(f, label, "money") for f, label, _ in LINES if f in fields)]  # noqa: E731
    compare = [b.col("was", "Status earlier", "money")] if old else []
    return b.section("status", "Current Status", "The company card, every site's card, then all sites side by side.", [
        b.headline("Current status · all sites", t.get("status_value"),
                   sub=f"recognised income {b.fmt(income(t), 'money', unit, True)} · total expense {b.fmt(t.get('total_expense'), 'money', unit, True)} · "
                       f"{t.get('active_sites', len(sites))} active and {t.get('inactive_sites', 0)} inactive sites", was=old["totals"].get("status_value") if old else None),
        card_tiles(t, old["totals"] if old else None, True, "Grand Total"), b.note(FORMULA),
        *site_cards(sites, t, was_site, name, set(ctx.state.card_site_ids)),
        sites and b.heading("All sites side by side"),
        b.bars("Status by site", [(name(s), s.get("status_value")) for s in sorted(sites, key=lambda s: s.get("status_value") or 0)], limit=40),
        b.table("All sites · expense side", cols({"status_value", "total_bill_value", "advance_to_supplier", "non_supplier_cost", "other_cost", "pc_cost", "total_cost",
                                                  "transfer_kharcha", "total_expense"}) + compare, rows, grand),
        b.table("All sites · income side", cols({"gross_received", "cheque_received", "income_from_source", "transfer_income", "retention_money", "retention_outstanding"}),
                rows, grand),
        b.table("All sites · for information", cols({"supplier_payment", "salary_earned", "salary_paid"}), rows, grand)],
        used=describe(ctx.state, masters))


async def sites(ctx):
    st, an, pos, stock, buys, masters, wp = await asyncio.gather(ctx.status(), ctx.analysis(), ctx.positions(), ctx.stock(), ctx.purchases(), ctx.masters(),
                                                                 ctx.wp("planned_vs_achieved"))
    old = {s["site_id"]: s for s in (await ctx.status(ctx.was))["sites"]} if ctx.was else {}
    label, pages = masters["type_label"], []
    progress = {r.get("site_id"): r for r in wp["sections"].get("sites") or []}
    for s in st["sites"]:
        sid, site = s["site_id"], s["site_name"]
        cards = [{"no": f"#{k['no']}", "card": plain(k["label"]), "value": r["value"], "kind": KINDS.get(k["type"], "count")} for _, _, k in screen_cards(an["kpis"])
                 for r in (k.get("details") or {}).get("site_breakdown") or [] if r.get("site") == site and r.get("value")]
        people = sorted(({"party": p["party"]["name"], "type": label(p["party"].get("party_type")), "billed": r["bill_total"], "paid": r["pay_total"],
                          "due": max(-r["balance"], 0), "advance": max(r["balance"], 0)}
                         for p in pos["parties"] for r in p["rows"] if r["site_id"] == sid and round(r["balance"])), key=lambda r: -(r["due"] + r["advance"]))
        held = sorted(({"item": c["item"], "unit": c["unit"], "qty": next((q["qty"] for q in c["sites_qty"] if q["site"] == site), 0), "value": v["value"]}
                       for c in stock["item_cards"] for v in c["sites_value"] if v["site"] == site), key=lambda r: -r["value"])
        bought = sorted(({"party": p["party_name"], "materials": len([i for i in p["items"] if any(x["site_id"] == sid for x in i["sites"])]),
                          "value": round(sum(x["value"] for i in p["items"] for x in i["sites"] if x["site_id"] == sid), 2)} for p in buys["parties"]),
                        key=lambda r: -r["value"])
        bought = [r for r in bought if r["value"]]
        work, counts = progress.get(sid), s.get("counts") or {}
        pages.append(b.entity(sid, site, " · ".join(x for x in ("Office" if s.get("is_office") else "Site", "Inactive" if s.get("site_status") == "inactive" else "") if x), [
            b.headline("Status", s.get("status_value"), sub=f"recognised income {b.fmt(income(s), 'money', ctx.state.unit, True)} · "
                                                             f"total expense {b.fmt(s.get('total_expense'), 'money', ctx.state.unit, True)}",
                       was=(old.get(sid) or {}).get("status_value")),
            card_tiles(s, old.get(sid), False),
            b.facts([("Entries in the period", " · ".join(f"{v} {k.replace('_', ' ')}" for k, v in counts.items() if v))]),
            work and b.tiles([b.tile("Work done % (WP)", work.get("achieved_cum"), "pct", "green"), b.tile("Planned %", work.get("planned_cum"), "pct", "blue"),
                              b.tile("Gap (pts)", work.get("gap"), "pct", "rose"), b.tile("Stages", work.get("stages"), "count", "slate")], "Work Programme"),
            cards and b.table("Company Insights at this site", [b.col("no", "#"), b.col("card", "Card"), b.col("value", "Value", "auto")], cards),
            people and b.table(f"Parties at this site · due / advance ({len(people)})", [b.col("party", "Party"), b.col("type", "Type"), b.col("billed", "Billed", "money"),
                               b.col("paid", "Paid", "money"), b.col("due", "Due", "money"), b.col("advance", "Advance", "money")], people[:25],
                               note=f"+ {len(people) - 25} more parties in the Individuals register" if len(people) > 25 else ""),
            held and b.table(f"Stock at this site ({len(held)} items)", [b.col("item", "Item"), b.col("unit", "Unit"), b.col("qty", "Qty", "qty"), b.col("value", "Value", "money")],
                             held[:25], {"item": "Stock value at this site", "value": round(sum(r["value"] for r in held), 2)}),
            bought and b.table("Material purchased for this site, by party", [b.col("party", "Party"), b.col("materials", "Materials", "count"), b.col("value", "Value", "money")],
                               bought[:25], {"party": "Total", "value": round(sum(r["value"] for r in bought), 2)})]))
    return b.section("sites", "Site pages", "One page per site: its card, its parties, its stock and its work.", [
        b.headline("Sites", len(pages), "count", sub="each site in the order of the Current Status screen")], pages, "Site", describe(ctx.state, masters))
