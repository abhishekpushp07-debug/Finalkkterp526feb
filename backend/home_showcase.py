"""Home showcase figures: one number per royal card, read with the same code and the same default view as the page the card opens
(Company Insights, Dues & Advance Book, Cash Day Book). Each figure needs that page's own right; without it the figure is left out."""
import asyncio
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

log = logging.getLogger(__name__)


def can(user, key):
    return bool(user.get("is_super_admin")) or key in user.get("permission_keys", [])


async def insights(user):
    from routers.reports_simple import company_detailed_analysis
    d = await company_detailed_analysis(date_from=None, date_to=None, site_ids=None, party_types=None, include_office="true", view=None, user=user)
    k = {x.get("drilldown_type"): x.get("value") for x in d["kpis"]}
    total = next((x for x in d["kpis"] if x.get("drilldown_type") == "income_total"), {})
    own = [r["value"] for s in ((total.get("details") or {}).get("extra_sections") or []) if str(s.get("title")).startswith("Company ki apni") for r in s["rows"]]
    return d["period"], k, (own[0] if own else 0)


async def dues(user):
    import dues_book
    s = (await dues_book.book(user, date_from=None, date_to=None, site_ids=None, party_types=None, party_ids=None,
                              show="all", hide_settled=False, sort="amount"))["summary"]
    return {"value": s["dues"], "count": s["dues_count"]}


async def cash(user):
    from cash_day_book import cash_day_book
    today = datetime.now(ZoneInfo("Asia/Kolkata")).strftime("%Y-%m-%d")
    s = (await cash_day_book(user, today, today, None))["summary"]
    return {"value": s["cash_out"], "entries": s["entries"], "date": today}


_flying = {}


async def figures(user):
    """One calculation per person + rights + save revision at a time: a second open while the first (or the after-save
    background read) is still counting waits for that same answer instead of counting again (switch SHOWCASE_SHARE_V1)."""
    import json
    from cache import _versioned
    from feature_flags import flag_mode
    key = _versioned("showcase|" + json.dumps([user["company_id"], user.get("id"), sorted(user.get("permission_keys") or []),
                                               sorted(user.get("assigned_site_ids") or []), bool(user.get("is_owner")), bool(user.get("is_super_admin"))]))
    if key is None or flag_mode("SHOWCASE_SHARE_V1", user["company_id"]) != "new":
        return await _figures(user)
    task = _flying.get(key)
    if task is None:
        task = _flying[key] = asyncio.ensure_future(_figures(user))
        task.add_done_callback(lambda _done: _flying.pop(key, None))
    return await asyncio.shield(task)


async def _figures(user):
    from feature_flags import flag_mode
    from universal_book import positions
    if flag_mode("SHOWCASE_SHARE_V1", user["company_id"]) == "new":
        positions.SHARED.set({})   # the insights and dues figures read the same party positions once (this request only)
    boss = bool(user.get("is_owner") or user.get("is_super_admin"))
    jobs = {"insights": insights(user) if can(user, "reports.simple_reports.view") else None,
            "dues": dues(user) if can(user, "reports.dues_advance_book.view") else None,
            "cash": cash(user) if can(user, "reports.cash_day_book.view") else None}
    names = [n for n, job in jobs.items() if job]
    done = dict(zip(names, await asyncio.gather(*(jobs[n] for n in names), return_exceptions=True)))
    for name, value in done.items():
        if isinstance(value, Exception):
            log.warning("home showcase: %s figure skipped (%s)", name, value)
            done[name] = None
    out = {"receipts": None, "expense": None, "dues": done.get("dues"), "cash": done.get("cash")}
    if done.get("insights"):
        period, k, own = done["insights"]
        out["expense"] = {"value": k.get("cost_total_expense"), **period}
        if boss or user.get("is_admin") or not user.get("assigned_site_ids"):   # Pocket 4: company's own Other Income, only for whole-company people
            out["company_income"] = {"value": own, **period}
        if boss:   # the Universal card is the owner's and Super Admin's only
            out["receipts"] = {"value": k.get("revenue_gross"), "net": k.get("revenue_net"), **period}
    return out
