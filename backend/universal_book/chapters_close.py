"""Closing chapters: what each word means, and the checks that tie the book back to its sources."""
import asyncio
from datetime import datetime, timezone

from current_status_comparisons import BASIS as POSITION_BASIS
from routers.party_purchases import BASIS as BOUGHT_BASIS

from . import blocks as b
from .chapters_budget import BASIS as BUDGET_BASIS
from .chapters_company import FORMULA
from .filters import COMPARE_LABEL, csv, describe, period_text

WORDS = [
    ("Current Status", FORMULA),
    ("Recognised income", "Recognised Govt revenue plus income from source, as on the Current Status card."),
    ("Company Insights card", "Each card page prints its own meaning, formula and source, as the Insights screen gives them."),
    ("Billed, Paid, Due, Advance", POSITION_BASIS),
    ("Due brought forward", "What was due to the party on the day before the period starts. An advance on that day is shown as Advance brought forward."),
    ("Days since last payment", "Days from the party's last cash or bank payment to the end date. Never paid = no payment found up to the end date."),
    ("Stock on hand", "Material lying at the sites now with quantity above zero, valued as the Real Stock Status screen values it."),
    ("Purchased material", BOUGHT_BASIS),
    ("Budget, Spent, Special Expense", BUDGET_BASIS),
    ("Work done % (WP)", "Progress entered in the Work Programme, against the planned programme of the same stages."),
    ("Amounts", "Auto writes large figures in Cr (crore) or L (lakh) on tiles and charts, and full rupees in tables. Exact writes every rupee everywhere."),
]
EVERY = ("sites", "party", "items", "period")


async def definitions(ctx):
    masters = await ctx.masters()
    words = list(WORDS)
    if ctx.was:
        words.append(("Earlier period", f"{period_text(ctx.was)} ({COMPARE_LABEL[ctx.state.compare]}). ▲ and ▼ show the change from that period to the chosen one."))
    return b.section("definitions", "Definitions", "What each word in this book means.", [
        b.facts(words), b.note("Filters of this book: " + describe(ctx.state, masters, EVERY))], used=describe(ctx.state, masters, EVERY))


def tie(name, book, source, note="", kind="money"):
    diff = round((book or 0) - (source or 0), 2)
    return {"check": name, "book": round(book or 0, 2), "source": round(source or 0, 2), "diff": diff, "kind": kind,
            "result": "Ties" if abs(diff) < 1 else "Differs", "note": note}


async def ledger_tie(ctx, pos):
    """The largest parties, read again from the party ledger itself."""
    from routers.transactions import get_party_ledger
    top = sorted((p for p in pos["parties"] if not p["ledger_error"]), key=lambda p: -abs(p["subtotal"]["balance"]))[:25]
    gate = asyncio.Semaphore(6)

    async def closing(entry):
        async with gate:
            ledger = await get_party_ledger(entry["party"]["id"], None, ctx.end, ctx.sites, False, ctx.user, 1, 1)
            return ledger["summary"].get("closing_balance") or 0
    closes = await asyncio.gather(*(closing(p) for p in top))
    off = [p["party"]["name"] for p, close in zip(top, closes) if abs(-p["subtotal"]["balance"] - close) >= 1]
    return tie(f"Party balance = party ledger closing · {len(top)} largest parties", sum(-p["subtotal"]["balance"] for p in top), sum(closes),
               "Differs for: " + ", ".join(off[:5]) if off else "")


async def checks(ctx):
    from routers.real_stock_status import real_stock_status
    st, pos, rs, value, buys, masters = await asyncio.gather(ctx.status(), ctx.positions(), ctx.stock(), ctx.valuation(), ctx.purchases(), ctx.masters())
    totals, state, cards = st["totals"], ctx.state, rs["item_cards"]
    # A transfer between two sites of the book is kharcha on the receiving site's card and cancels on the company card.
    inner = round((totals.get("site_transfer_kharcha_sum") or 0) - (totals.get("transfer_kharcha") or 0), 2) if "site_transfer_kharcha_sum" in totals else 0
    rows = [tie(f"Current Status · site cards add up to the company card · {name}", sum(s.get(field) or 0 for s in st["sites"]) - (inner if field == "total_expense" else 0), totals.get(field),
                f"Site cards less {b.fmt(inner, 'money', state.unit)} of site-to-site transfer: kharcha on the receiving site, cancelled on the company card." if inner and field == "total_expense" else "")
            for field, name in (("status_value", "Status"), ("total_expense", "Total Expense"), ("total_bill_value", "Bill Value"))]
    if pos["parties"]:
        rows.append(await ledger_tie(ctx, pos))
    rows.append(tie("Party ledgers · read completely", len(pos["parties"]), len(pos["parties"]) - len(pos["incomplete"]),
                    ", ".join(i["party_name"] for i in pos["incomplete"][:5]), "count"))
    notices = [{"notice": str(w["reason"])} for w in pos["warnings"][:40]]
    rows += [tie("Stock · item pages add up to the stock total", sum(c["total_value"] or 0 for c in cards), rs["total_stock_value"]),
             tie("Stock · site figures add up to the stock total", sum(v["value"] or 0 for c in cards for v in c["sites_value"]), rs["total_stock_value"])]
    if ctx.end >= datetime.now(timezone.utc).date().isoformat():
        rows.append(tie("Stock · Real Stock Status = Inventory valuation report", rs["total_stock_value"],
                        sum(p.get("value") or 0 for p in value["data"] if (p.get("quantity") or 0) > 0)))
    if not (state.party_types or state.party_ids):
        whole = await real_stock_status(site_ids=ctx.sites, item_ids=csv(await ctx.item_ids()), date_from=ctx.start, date_to=ctx.end, movement_types=None,
                                        only_positive=False, user=ctx.user)
        rows.append(tie("Purchases · party-wise total = bought value of Real Stock Status", buys["total_value"],
                        sum(c["total_bought_value"] or 0 for c in whole["item_cards"])))
    plan, split = await asyncio.gather(ctx.budget(), ctx.budget_months())
    if split["whole"] and any(plan["totals"][field] for field in ("total_budget", "total_auto_spent", "total_special_expense")):
        rows += [tie(f"Budget · months add up to the period · {name}", sum(m[at] for h in split["heads"].values() for m in h["months"].values()), plan["totals"][field])
                 for at, (field, name) in enumerate((("total_budget", "Budget"), ("total_auto_spent", "Spent"), ("total_special_expense", "Special Expense")))]
    passed = len([r for r in rows if r["result"] == "Ties"])
    section = b.section("checks", "Data checks", "Every figure here is read twice, from two places, and the two are compared.", [
        b.headline("Checks that tie", passed, "count", sub=f"of {len(rows)} checks · a difference under ₹1 counts as a tie"),
        b.table("Book against source", [b.col("check", "Check"), b.col("book", "In this book", "auto"), b.col("source", "At the source", "auto"),
                                        b.col("diff", "Difference", "auto"), b.col("result", "Result"), b.col("note", "Note")], rows),
        b.table(f"Notes from the party ledgers ({len(pos['warnings'])})", [b.col("notice", "What the ledger says about its own history")], notices,
                note="These are remarks of the ledger engine about old entries. They do not change any figure in this book.")],
        used=describe(state, masters, EVERY))
    section["checks"] = {"passed": passed, "total": len(rows)}
    return section
