"""The book: which chapters exist, which the builder asked for, and one call that reads them all."""
import asyncio
import hashlib
import logging
import math
import time
from datetime import datetime
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from deps import db

from . import blocks as b
from . import chapters_budget as plan
from . import chapters_close as close
from . import chapters_company as company
from . import chapters_parties as people
from . import chapters_stock as stock
from .filters import COMPARE_LABEL, day_text, describe, period, period_text
from .sources import Ctx

IST = ZoneInfo("Asia/Kolkata")
logger = logging.getLogger("universal_book")

# key, title, what it holds, reader, what gets a page of its own
CHAPTERS = [
    ("status", "Current Status", "Company card, every site's card, then all sites side by side", company.status, ""),
    ("insights", "Company Insights", "Every Insights card, and a page for each", company.insights, "card"),
    ("summary", "Executive summary", "The figures that matter, at a glance", company.summary, ""),
    ("sites", "Site pages", "One page per site", company.sites, "site"),
    ("budget", "Budget against spend", "Budget, spend and Special Expense, with a page per head", plan.budget, "head"),
    ("stock", "Stock status", "Present stock by item and by site", stock.stock, ""),
    ("items", "Stock item pages", "One page per stock item", stock.items, "item"),
    ("wp", "Work Programme", "Every Work Programme report", stock.wp, ""),
    ("purchases", "Party-wise purchases", "What each party supplied", stock.purchases, ""),
    ("dues", "Dues and advances", "Dues list, advances list and ageing", people.dues, ""),
    ("register", "Individuals register", "Every party: billed, paid, due or advance", people.register, ""),
    ("parties", "Party pages", "One page per party", people.parties, "party"),
    ("definitions", "Definitions", "What each word means", close.definitions, ""),
    ("checks", "Data checks", "The book tied back to its sources", close.checks, ""),
]
KEYS = [c[0] for c in CHAPTERS]
BOOKS = [
    ("whole", "Whole-company book", KEYS),
    ("finance", "Finance book", ["status", "insights", "summary", "budget", "dues", "register", "definitions", "checks"]),
    ("site", "Site book", ["status", "summary", "sites", "wp", "definitions", "checks"]),
    ("stock", "Stock book", ["stock", "items", "wp", "purchases", "definitions", "checks"]),
    ("party", "Party book", ["dues", "register", "parties", "purchases", "definitions", "checks"]),
]


def context(user, state):
    try:
        return Ctx(user, state)
    except ValueError as error:
        raise HTTPException(400, str(error)) from None


def check(state, masters):
    """A saved view may name something deleted since: say so instead of printing a wrong book."""
    known = {"site": ({s["id"] for s in masters["sites"]}, [*state.site_ids, *state.card_site_ids]), "party": ({p["id"] for p in masters["parties"]}, state.party_ids),
             "item": ({i["id"] for i in masters["items"]}, state.item_ids), "item category": ({c["id"] for c in masters["categories"]}, state.category_ids),
             "chapter": (set(KEYS), [*state.sections, *state.order])}
    for name, (have, asked) in known.items():
        if set(asked) - have:
            raise HTTPException(400, f"A chosen {name} no longer exists. Open the filter, choose again and retry.")
    if state.site_ids and set(state.card_site_ids) - set(state.site_ids):
        raise HTTPException(400, "Site cards can be picked only from the sites of this book. Pick the site cards again and retry.")


async def verify(user, state):
    """Period, comparison and every chosen name are checked before any figure is read."""
    ctx = context(user, state)
    check(state, await ctx.masters())
    return ctx


def arranged(state):
    """The chosen chapters, in the builder's own order when one is given; any chapter it does not name follows in the usual order."""
    wanted, by_key = set(state.sections) or set(KEYS), {c[0]: c for c in CHAPTERS}
    return [by_key[key] for key in dict.fromkeys([*state.order, *KEYS]) if key in wanted]


def failed(key, title, reason):
    section = b.section(key, title, "", [b.note(f"This chapter could not be read: {reason}")])
    section["error"] = reason
    return section


async def read(chapter, ctx):
    key, title, _, reader, _ = chapter
    try:
        section = await reader(ctx)
    except HTTPException as error:
        if error.status_code in (401, 403):
            raise
        section = failed(key, title, str(error.detail))
    except Exception:
        logger.exception("universal book: chapter %s failed", key)
        section = failed(key, title, "an unexpected error; the other chapters are complete.")
    section["blocks"] = [x for x in section["blocks"] if b.filled(x)]
    for page in section["entities"]:
        page["blocks"] = [x for x in page["blocks"] if b.filled(x)]
    return section


async def build(user, state, ctx=None):
    """ctx: a ready (already checked) reader; the client portal's book brings its own narrowed one."""
    started = time.perf_counter()
    ctx = ctx or await verify(user, state)
    masters = await ctx.masters()
    sections = list(await asyncio.gather(*(read(c, ctx) for c in arranged(state))))
    now = datetime.now(IST)
    firm = masters["company"]
    meta = {"title": "Universal Report", "company": firm.get("name") or "", "address": firm.get("address") or "",
            "scope": describe(state, masters, ("sites", "party", "items")), "period": {"from": ctx.start, "to": ctx.end, "text": period_text(ctx.span)},
            "as_of": ctx.end, "as_of_text": day_text(ctx.end),
            "compare": {"from": ctx.was[0], "to": ctx.was[1], "text": period_text(ctx.was), "label": COMPARE_LABEL[state.compare]} if ctx.was else None,
            "unit": state.unit, "generated_at": now.strftime("%d %b %Y, %I:%M %p"), "generated_by": user.get("name") or "",
            "ref": hashlib.sha256(f"{ctx.cid}|{state.model_dump_json()}|{now.isoformat()}".encode()).hexdigest()[:10].upper(),
            "checks": next((s.get("checks") for s in sections if s["key"] == "checks"), None),
            "failed": [s["title"] for s in sections if s.get("error")], "took_ms": int((time.perf_counter() - started) * 1000)}
    return {"meta": meta, "sections": sections}


async def estimate(user, state):
    """A quick guess of the book's size from counts only; nothing is calculated."""
    cid, wanted = user["company_id"], set(state.sections) or set(KEYS)
    pick = lambda ids: {"id": {"$in": ids}} if ids else {}  # noqa: E731
    party_query = {"company_id": cid, **pick(state.party_ids), **({"party_type": {"$in": state.party_types}} if state.party_types else {})}
    stock_query = {"company_id": cid, "quantity": {"$gt": 0}, **({"site_id": {"$in": state.site_ids}} if state.site_ids else {}),
                   **({"item_id": {"$in": state.item_ids}} if state.item_ids else {})}
    start, end = period(state)
    sites, parties, items, heads = await asyncio.gather(
        db.sites.count_documents({"company_id": cid, **pick(state.site_ids)}), db.parties.count_documents(party_query), db.inventory_stock.distinct("item_id", stock_query),
        db.monthly_budgets.distinct("category_id", {"company_id": cid, "budget_amount": {"$gt": 0}, "month": {"$gte": start[:8] + "01", "$lte": end[:8] + "01"}}))
    items, cards = len(items), min(len(set(state.card_site_ids)), sites) or sites
    size = {"summary": 2, "insights": 50, "status": 3 + math.ceil(sites / 12) + math.ceil(cards / 2), "sites": 2 + sites, "budget": 3 + len(heads), "stock": 3 + math.ceil(items / 20), "items": 2 + items,
            "wp": 3 + sites, "purchases": 2 + math.ceil(parties / 20), "dues": 4 + math.ceil(parties / 45), "register": 3 + math.ceil(parties / 40),
            "parties": 2 + parties, "definitions": 2, "checks": 2}
    return {"pages": 2 + sum(size[k] for k in KEYS if k in wanted), "sites": sites, "parties": parties, "items": items, "period": {"from": start, "to": end}}
