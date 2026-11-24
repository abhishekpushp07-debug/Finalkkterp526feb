"""Budget against spend: the Budget screen's between-two-dates view, with a page per budget head.

Special Expense (spend typed by hand) always keeps its own column: it is never mixed into Spent.
"""
import asyncio
from datetime import date

from budget_actuals import actual_basis

from . import blocks as b
from .filters import describe, period_text
from .sources import BUDGET_MONTHS

TYPES = {"PREDEFINED": "Company head", "SITE": "Site head", "CUSTOM": "Other head"}
BASIS = ("Budget is the full budget of every month the period touches; Spent is only of the chosen dates. Special Expense is spend typed by hand: "
         "it has its own column and is taken off Budget left. A site head and a company head can count the same expense, so the totals are "
         "planning totals as on the Budget screen, not the company's consolidated expense.")
PC_BASIS = "Total of PC entries by PC date. A rejected entry is not counted; a reversal is a minus entry."
MONEY = [b.col("budget", "Budget", "money"), b.col("spent", "Spent", "money"), b.col("special", "Special Expense", "money"),
         b.col("total", "Spent with Special", "money"), b.col("left", "Budget left", "money")]
SUMS = ("budget", "spent", "special", "total", "left")
FIELDS = (("budget", "budget_amount"), ("spent", "auto_spent"), ("special", "special_expense"), ("total", "total_with_special"), ("left", "budget_left"))


def month_text(month):
    return date.fromisoformat(month + "-01").strftime("%b %Y")


def figures(row):
    return {key: row[field] for key, field in FIELDS}


def add(rows):
    return {key: round(sum(r[key] for r in rows), 2) for key in SUMS}


def used(row):
    return round(row["total"] / row["budget"] * 100, 1) if row["budget"] else None


def word(row):
    return "No budget" if not row["budget"] else "Over budget" if row["left"] < 0 else "Within budget"


def month_rows(months):
    """[budget, spent, special] of each month as table rows, oldest first."""
    return [{"month": month_text(m), "budget": v[0], "spent": v[1], "special": v[2], "total": round(v[1] + v[2], 2), "left": round(v[0] - v[1] - v[2], 2)}
            for m, v in sorted(months.items()) if any(v)]


def basis_of(head):
    key = head.get("category_key", "")
    manual = actual_basis(key) == "Manual planning category."
    return "Special Expense only: this head has no feature of its own, so its spend is typed by hand, date-wise." if manual else PC_BASIS if key == "pc" else actual_basis(key)


async def budget(ctx):
    now, split, masters = await asyncio.gather(ctx.budget(), ctx.budget_months(), ctx.masters())
    old = {r["category_id"]: figures(r) for r in (await ctx.budget(ctx.was))["rows"]} if ctx.was else {}
    old_total = add(list(old.values())) if ctx.was else {}
    unit, heads, sites = ctx.state.unit, split["heads"], {s["id"]: s["name"] for s in masters["sites"]}
    money = lambda v: b.fmt(v, "money", unit, True)  # noqa: E731
    rows = [{"id": r["category_id"], "head": r["category_name"], "type": TYPES.get(r["category_type"], "Other head"), **figures(r)} for r in now["rows"]]
    quiet = len([r for r in rows if not (r["budget"] or r["spent"] or r["special"])])
    rows = [r for r in rows if r["budget"] or r["spent"] or r["special"]]
    for r in rows:
        r.update(used=used(r), status=word(r), budget_was=(old.get(r["id"]) or {}).get("budget"), total_was=(old.get(r["id"]) or {}).get("total"))
    total = figures({field: now["totals"][name] for field, name in (("budget_amount", "total_budget"), ("auto_spent", "total_auto_spent"),
                     ("special_expense", "total_special_expense"), ("total_with_special", "total_with_special"), ("budget_left", "total_budget_left"))})
    over = sorted((r for r in rows if r["status"] == "Over budget"), key=lambda r: r["left"])
    bare = [r for r in rows if r["status"] == "No budget"]
    listed = []
    for kind in dict.fromkeys(r["type"] for r in rows):
        mine = [r for r in rows if r["type"] == kind]
        part = add(mine)
        listed.append({"head": f"{kind}s · total", "type": b.many(len(mine), "head"), **part, "used": used(part), "_total": True,
                       "budget_was": sum(r["budget_was"] or 0 for r in mine) if ctx.was else None, "total_was": sum(r["total_was"] or 0 for r in mine) if ctx.was else None})
        listed[-1:-1] = mine
    by_month = {}
    for entry in heads.values():
        for month, values in entry["months"].items():
            cell = by_month.setdefault(month, [0.0, 0.0, 0.0])
            for at in range(3):
                cell[at] += values[at]
    months = month_rows(by_month)
    recent, big = months[-12:], sorted(rows, key=lambda r: -max(r["budget"], r["total"]))[:10]
    span = "" if split["whole"] else f" · last {BUDGET_MONTHS} months"
    compare = [b.col("budget_was", "Budget earlier", "money", pdf=False), b.col("total_was", "Spent with Special earlier", "money")] if ctx.was else []
    pages = []
    for r in rows:
        entry = heads.get(r["id"]) or {"head": {}, "months": {}}
        mine, was, site = month_rows(entry["months"]), old.get(r["id"]), sites.get(entry["head"].get("site_id"))
        peak = max(mine, key=lambda m: m["total"], default=None)
        pages.append(b.entity(r["id"], r["head"], " · ".join(x for x in (r["type"], site) if x), [
            b.headline("Budget left", r["left"], sub=f"budget {money(r['budget'])} · spent {money(r['spent'])} · Special Expense {money(r['special'])} · "
                                                     f"{period_text(ctx.span)}", was=was and was["left"]),
            b.tiles([b.tile("Budget", r["budget"], tone="blue", was=was and was["budget"]), b.tile("Spent", r["spent"], tone="rose", was=was and was["spent"]),
                     b.tile("Special Expense", r["special"], tone="gold", was=was and was["special"]),
                     b.tile("Spent with Special", r["total"], tone="navy", was=was and was["total"]),
                     b.tile("Budget used", r["used"], "pct", "teal"), b.tile("Months with a budget", len([m for m in mine if m["budget"]]), "count", "slate"),
                     b.tile("Highest spend in a month", peak and peak["total"], tone="purple", sub=peak["month"] if peak else ""),
                     b.tile("Spend a month, on average", round(sum(m["total"] for m in mine) / len(mine), 2) if mine else None, tone="green")]),
            b.facts([("How spend is counted", basis_of(entry["head"])),
                     ("Earlier period", was and f"{period_text(ctx.was)}: budget {money(was['budget'])} · spent with Special Expense {money(was['total'])} · "
                                                f"budget left {money(was['left'])}")]),
            len(mine) > 1 and b.columns("Budget and spend by month" + (" · last 12 months" if len(mine) > 12 else ""), [m["month"] for m in mine[-12:]],
                                        [("Budget", [m["budget"] for m in mine[-12:]]), ("Spent", [m["spent"] for m in mine[-12:]]),
                                         ("Special Expense", [m["special"] for m in mine[-12:]])]),
            mine and b.table("Month by month" + span, [b.col("month", "Month"), *MONEY], mine,
                             {"month": "Period", **{k: r[k] for k in SUMS}} if split["whole"] else None)], tag=r["status"].upper()))
    if not rows:
        return b.section("budget", "Budget against spend", "What was planned, what was spent, and what is left, head by head.", [
            b.note("No budget is set and nothing was spent on any budget head in this period. Budgets are entered on the Budget screen.")],
            used=describe(ctx.state, masters))
    return b.section("budget", "Budget against spend", "What was planned, what was spent, and what is left, head by head.", [
        b.headline("Budget left", total["left"], sub=f"budget {money(total['budget'])} · spent {money(total['spent'])} · Special Expense {money(total['special'])} · "
                                                     f"{b.many(now['months_counted'], 'month')} · {b.many(len(rows), 'head')}", was=old_total.get("left")),
        b.tiles([b.tile("Budget", total["budget"], tone="blue", was=old_total.get("budget")), b.tile("Spent", total["spent"], tone="rose", was=old_total.get("spent")),
                 b.tile("Special Expense", total["special"], tone="gold", was=old_total.get("special")),
                 b.tile("Spent with Special", total["total"], tone="navy", was=old_total.get("total")),
                 b.tile("Budget used", used(total), "pct", "teal"), b.tile("Heads over budget", len(over), "count", "rose", sub=money(-sum(r["left"] for r in over))),
                 b.tile("Heads with no budget", len(bare), "count", "slate", sub=f"spent {money(sum(r['total'] for r in bare))}"),
                 b.tile("Heads within budget", len(rows) - len(over) - len(bare), "count", "green")]),
        b.note(BASIS),
        big and b.columns("Budget and spend by head" + (" · 10 largest" if len(rows) > 10 else ""), [r["head"] for r in big],
                  [("Budget", [r["budget"] for r in big]), ("Spent", [r["spent"] for r in big]), ("Special Expense", [r["special"] for r in big])]),
        b.bars("Over budget by", [(r["head"], -r["left"]) for r in over]),
        len(recent) > 1 and b.columns("Budget and spend by month" + (" · last 12 months" if len(months) > 12 else ""), [m["month"] for m in recent],
                                      [("Budget", [m["budget"] for m in recent]), ("Spent", [m["spent"] for m in recent]),
                                       ("Special Expense", [m["special"] for m in recent])]),
        b.donut("Special Expense by head", sorted(((r["head"], r["special"]) for r in rows), key=lambda kv: -kv[1]), center="special"),
        b.table(f"Budget heads ({len(rows)})", [b.col("head", "Budget head"), b.col("type", "Type", pdf=False), *MONEY, b.col("used", "Used", "pct"),
                                                b.col("status", "Status"), *compare], listed, {"head": "All heads", "type": b.many(len(rows), "head"), **total, "used": used(total),
                                                                                 "budget_was": old_total.get("budget"), "total_was": old_total.get("total")},
                note=f"{b.many(quiet, 'more head has', 'more heads have')} neither a budget nor any spend in the period, and {'is' if quiet == 1 else 'are'} left out." if quiet else ""),
        months and b.table("Month by month · all heads" + span, [b.col("month", "Month"), *MONEY], months, {"month": "Period", **total} if split["whole"] else None)],
        pages, "Budget head", describe(ctx.state, masters))
