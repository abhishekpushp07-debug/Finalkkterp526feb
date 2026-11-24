"""One place where the book reads the screens' own engines. Nothing here calculates money."""
import asyncio
from collections import defaultdict
from datetime import date

from dateutil.relativedelta import relativedelta

from deps import db

from . import positions
from .filters import csv, earlier, period

BUDGET_MONTHS = 36


class Ctx:
    """Filters of one book plus a cache, so a source shared by several chapters is read once."""

    def __init__(self, user, state):
        self.user, self.state, self.cid = user, state, user["company_id"]
        self.span, self.was = period(state), earlier(state)
        self.start, self.end = self.span
        self.sites = csv(state.site_ids)
        self._cache = {}

    def once(self, key, factory):
        if key not in self._cache:
            self._cache[key] = asyncio.ensure_future(factory())
        return self._cache[key]

    def masters(self):
        async def load():
            find = lambda name, fields, sort="name": db[name].find({"company_id": self.cid}, {"_id": 0, **{f: 1 for f in fields}}).sort(sort, 1).to_list(None)  # noqa: E731
            company, sites, parties, items, categories, types = await asyncio.gather(
                db.companies.find_one({"id": self.cid}, {"_id": 0, "name": 1, "code": 1, "address": 1, "phone": 1}),
                find("sites", ("id", "name", "status", "is_office")),
                find("parties", ("id", "name", "party_type", "phone", "gstin", "status")),
                find("items", ("id", "name", "unit", "category_id", "category")),
                find("item_categories", ("id", "name")),
                find("party_types", ("code", "label"), "sort_order"))
            labels = {t["code"]: t.get("label") or t["code"] for t in types}
            return {"company": company or {}, "sites": sites, "parties": parties, "items": items, "categories": categories,
                    "type_labels": labels, "type_label": lambda code: labels.get(code) or str(code or "other").replace("_", " ").title()}
        return self.once("masters", load)

    def item_ids(self):
        """Chosen items plus every item of a chosen category (None = no item filter)."""
        async def load():
            state = self.state
            if not (state.item_ids or state.category_ids):
                return None
            chosen = set(state.item_ids)
            chosen.update(i["id"] for i in (await self.masters())["items"] if i.get("category_id") in set(state.category_ids))
            return sorted(chosen) or ["-"]
        return self.once("item_ids", load)

    def analysis(self, span=None):
        """Company Insights cards (the Insights screen's own endpoint)."""
        from routers.reports_simple import company_detailed_analysis
        start, end = span or self.span
        return self.once(("analysis", start, end), lambda: company_detailed_analysis(
            date_from=start, date_to=end, site_ids=self.sites, party_types=None, include_office="true", view=None, user=self.user))

    def status(self, span=None):
        """Current Status: company totals and one row per site (the Current Status screen's own engine)."""
        from routers.dashboard_widgets import compute_partb_site_table
        start, end = span or self.span

        async def load():
            rows, totals, _ = await compute_partb_site_table(company_id=self.cid, from_date=start, to_date=end,
                                                             site_ids=list(self.state.site_ids) or None, user=self.user)
            return {"sites": rows, "totals": totals}
        return self.once(("status", start, end), load)

    def positions(self, span=None):
        """Party positions of the period. An earlier period comes back whole, so every chosen party finds its earlier figures."""
        start, end = span or self.span
        state = self.state

        async def load():
            data = await positions.collect(self.user, start, end, self.sites, state.party_types, state.party_ids, state.include_idle)
            return data if span else positions.narrowed(data, state, end)
        return self.once(("positions", start, end), load)

    def stock(self):
        """Real Stock Status: stock on hand now, and what moved in the period."""
        from routers.real_stock_status import real_stock_status

        async def load():
            return await real_stock_status(site_ids=self.sites, item_ids=csv(await self.item_ids()), date_from=self.start, date_to=self.end,
                                           movement_types=None, only_positive=True, user=self.user)
        return self.once("stock", load)

    def valuation(self, view="valuation"):
        from inventory_report_views import inventory_view

        async def load():
            return await inventory_view(view, self.user, {"sites": self.sites, "site_ids": None, "items": csv(await self.item_ids()), "parties": None,
                                                         "txn_types": None, "date_from": None, "date_to": self.end, "days": 90, "keyword": None,
                                                         "amount_min": None, "amount_max": None})
        return self.once(("valuation", view), load)

    def purchases(self, span=None):
        from routers.party_purchases import party_purchases
        start, end = span or self.span

        async def load():
            data = await party_purchases(site_ids=self.sites, item_ids=csv(await self.item_ids()), date_from=start, date_to=end, user=self.user)
            wanted_types, wanted_ids = set(self.state.party_types), set(self.state.party_ids)
            if wanted_types or wanted_ids:
                types = {p["id"]: p.get("party_type") for p in (await self.masters())["parties"]}
                keep = [p for p in data["parties"] if (not wanted_ids or p["party_id"] in wanted_ids)
                        and (not wanted_types or types.get(p["party_id"]) in wanted_types)]
                data = {**data, "parties": keep, "party_count": len(keep), "total_value": round(sum(p["total_value"] for p in keep), 2)}
            return data
        return self.once(("purchases", start, end), load)

    def scope(self):
        """Chosen sites as the Budget screen takes them: only the heads of those sites, and no company-level Special Expense."""
        return {"site_id": {"$in": list(self.state.site_ids)}} if self.state.site_ids else {}

    def budget(self, span=None):
        """Budget against spend between two dates: the Budget screen's own between-two-dates engine."""
        from routers.budget import range_report
        start, end = span or self.span
        return self.once(("budget", start, end), lambda: range_report(self.cid, start, end, self.scope()))

    def budget_months(self):
        """The same heads month by month, from the sources the Budget screen itself names: {"heads": {id: {"head", "months": {YYYY-MM: [budget, spent, special]}}}}.
        A very long period is split for its last 36 months only ("whole" tells whether every month is there)."""
        from budget_actuals import month_actuals
        from routers.budget import is_manual_head
        from special_expenses import special_months

        async def load():
            scope, end = self.scope(), self.end
            start = max(self.start, (date.fromisoformat(end).replace(day=1) - relativedelta(months=BUDGET_MONTHS - 1)).isoformat())
            heads = await db.budget_categories.find({"company_id": self.cid, "is_active": True, **scope}, {"_id": 0}).to_list(500)
            gate = asyncio.Semaphore(8)

            async def spent(head):
                async with gate:
                    return {} if is_manual_head(head) else await month_actuals(self.cid, head.get("category_key", ""), head.get("site_id"), start, end) or {}
            plans, special, *autos = await asyncio.gather(
                db.monthly_budgets.find({"company_id": self.cid, "category_id": {"$in": [h["id"] for h in heads]}, "budget_amount": {"$gt": 0},
                                         "month": {"$gte": start[:8] + "01", "$lte": end[:8] + "01"}}, {"_id": 0, "category_id": 1, "month": 1, "budget_amount": 1}).to_list(None),
                special_months(self.cid, start, end) if not scope else asyncio.sleep(0, {}), *(spent(h) for h in heads))
            out = {}
            for head, auto in zip(heads, autos):
                months = defaultdict(lambda: [0.0, 0.0, 0.0])
                for plan in plans:
                    if plan["category_id"] == head["id"]:
                        months[plan["month"][:7]][0] += plan["budget_amount"]
                for month, amount in auto.items():
                    months[month][1] += amount
                if is_manual_head(head) or head.get("category_key") == "pc":
                    for month, amount in (special.get(head["id"]) or {}).items():
                        months[month][2] += amount
                out[head["id"]] = {"head": head, "months": dict(months)}
            return {"heads": out, "from": start, "whole": start == self.start}
        return self.once("budget_months", load)

    def natives(self):
        """Receivables and payables by family (the Party Summary report's own engine)."""
        from liability_reports import balance_report
        return self.once("natives", lambda: balance_report(self.user, None, self.end, self.sites))

    def wp(self, name):
        import wp_material_reports as material
        import wp_progress_reports as progress
        dated = {"movement_vs_plan", "monthly_trend"}
        module = progress if name in ("planned_vs_achieved", "slippage") else material
        args = (self.user, self.sites, self.start, self.end) if name in dated else (self.user, self.sites, self.end)
        return self.once(("wp", name), lambda: getattr(module, name)(*args))
