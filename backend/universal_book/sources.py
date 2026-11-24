"""One place where the book reads the screens' own engines. Nothing here calculates money."""
import asyncio

from deps import db

from . import positions
from .filters import csv, earlier, period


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
