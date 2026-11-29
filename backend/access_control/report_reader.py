"""Explicit read-only report boundary. Scope is applied BEFORE grouping/paging.

Only report routers opt into this adapter. It never wraps business writes or
changes authentication. Unknown collection shapes fail closed, not company-wide.
"""
from fastapi import HTTPException
from contextvars import ContextVar
import hashlib
import json
from transaction_queries import site_scope
from .salary_scope import salary_scope, salary_payment_pipeline

DIRECT = {
    "bills", "payments", "expenses", "govt_receipts", "other_income", "other_expenses",
    "challans", "inventory_stock", "stock_transactions", "roznamcha_expenses",
    "p2_deals", "bg_expenses", "bg_master", "fd_master", "staff_advances",
    "loans_v2", "opening_balances",
}
LOOKUPS = {
    "loan_payments_v2": ("loans_v2", "loan_id"),
    "loan_disbursements_v2": ("loans_v2", "loan_id"),
    "bill_withholding_remittances": ("bills", "bill_id"),
    "bill_retention_events": ("bills", "bill_id"),
    "bg_charges": ("bg_master", "bg_id"),
    "p2_receipts": ("p2_deals", "p2_deal_id"),
    "fd_cash_movements": ("fd_master", "fd_id"),
}
MASTER_NAMES = {"items", "units", "item_categories", "expense_categories", "party_types",
                "payment_types", "bill_types", "labour_categories", "departments", "hsn_codes"}
report_context = ContextVar("authorized_report_scope", default=None)


def scope_ids(user, requested=None):
    return site_scope(user, requested).get("site_id", {}).get("$in", [])


class ReportCursor:
    def __init__(self, collection, stages):
        self.collection, self.stages = collection, stages
        self.order, self.offset, self.cap = None, 0, None

    def sort(self, key, direction=None):
        self.order = dict(key) if isinstance(key, list) else {key: direction}
        return self

    def skip(self, count):
        if not 0 <= count <= 10000:
            raise HTTPException(400, "Use narrower report filters beyond 10000 rows")
        self.offset = count
        return self

    def limit(self, count):
        self.cap = count
        return self

    def max_time_ms(self, _value):
        return self

    async def to_list(self, length=None):
        pipeline = list(self.stages)
        if self.order:
            pipeline.append({"$sort": self.order})
        if self.offset:
            pipeline.append({"$skip": self.offset})
        requested = self.cap if self.cap is not None else length
        cap = min(requested or 10000, 10000)
        pipeline.append({"$limit": cap + 1})
        rows = await self.collection.aggregate(pipeline, maxTimeMS=30000).to_list(cap + 1)
        if len(rows) > cap:
            raise HTTPException(409, "Report exceeds its complete-row limit; narrow the filters")
        return rows


class ReportCollection:
    def __init__(self, reader, name):
        self.reader, self.name = reader, name
        self.raw = reader.raw[name]

    def prefix(self):
        stages = self.scope_prefix()
        if self.name in {"parties", "bank_accounts", "roznamcha_wallets"}:
            from opening_contracts import opening_expression
            signed = opening_expression((report_context.get() or {}).get("cutoff"))
            stages += [{"$set": {"__opening_signed": signed}}, {"$set": {
                "opening_balance": {"$abs": "$__opening_signed"} if self.name == "parties" else "$__opening_signed",
                **({"opening_balance_type": {"$cond": [{"$lt": ["$__opening_signed", 0]}, "dr", "cr"]}} if self.name == "parties" else {})}},
                {"$unset": "__opening_signed"}]
        return stages

    def scope_prefix(self):
        user, ids = self.reader.user, self.reader.ids
        tenant = {"company_id": user["company_id"]}
        if self.name == "companies":
            return [{"$match": {"id": user["company_id"]}},
                    {"$project": {"_id": 0, "id": 1, "name": 1}}]
        if not ids:
            return [{"$match": tenant}]
        selected = {"$in": ids}
        if self.name == "payments":
            return [{"$match": {**tenant, "site_id": selected}},
                {"$lookup": {"from": "salary_slips", "let": {"slip": "$source_salary_slip_id"}, "pipeline": [
                    {"$match": {**tenant, **salary_scope(user, self.reader.requested),
                                "$expr": {"$eq": ["$id", "$$slip"]}}},
                    {"$project": {"_id": 0, "id": 1}}], "as": "_salary_source"}},
                {"$lookup": {"from": "opening_balances", "let": {"slip": "$source_salary_slip_id"}, "pipeline": [
                    {"$match": {**tenant, "site_id": selected, "kind": "salary_arrears", "status": "posted", "$expr": {"$eq": ["$id", "$$slip"]}}},
                    {"$project": {"_id": 0, "id": 1}}], "as": "_salary_opening"}},
                {"$match": {"$or": [{"source_salary_slip_id": {"$in": [None, ""]}},
                                      {"_salary_source.0.id": {"$exists": True}}, {"_salary_opening.0.id": {"$exists": True}}]}},
                {"$unset": ["_salary_source", "_salary_opening"]}]
        if self.name == "p2_deals":
            return [{"$match": {**tenant, "$expr": {"$in": [
                {"$ifNull": ["$office_site_id", "$site_id"]}, ids]}}}]
        if self.name in DIRECT:
            return [{"$match": {**tenant, "site_id": selected}}]
        if self.name == "salary_slips":
            return [{"$match": {**tenant, **salary_scope(user, self.reader.requested)}}]
        if self.name == "salary_staff":
            return [{"$match": {**tenant, **salary_scope(user, self.reader.requested, "site_allocations")}}]
        if self.name == "salary_payments":
            return salary_payment_pipeline(user, tenant, self.reader.requested)
        if self.name == "salary_tds_deposits":
            # One deposit may carry staff of several sites: it shows only when every one of its lines is inside the selected sites.
            return [{"$match": {**tenant, "site_ids.0": {"$exists": True}, "site_ids": {"$not": {"$elemMatch": {"$nin": ids}}}}}]
        if self.name in LOOKUPS:
            parent, link = LOOKUPS[self.name]
            parent_scope = {"$expr": {"$and": [{"$eq": ["$id", "$$parent"]},
                {"$in": [{"$ifNull": ["$office_site_id", "$site_id"]}, ids]}]}} if parent == "p2_deals" else {
                "site_id": selected, "$expr": {"$eq": ["$id", "$$parent"]}}
            stages = [{"$match": tenant}, {"$lookup": {"from": parent, "let": {"parent": f"${link}"}, "pipeline": [
                {"$match": {**tenant, **parent_scope}},
                {"$project": {"_id": 0, "id": 1}}], "as": "_scope_parent"}}]
            if parent == "bills":
                stages += [{"$lookup": {"from": "opening_balances", "let": {"parent": f"${link}"}, "pipeline": [
                    {"$match": {**tenant, **parent_scope, "kind": {"$in": ["supplier_retention", "supplier_tax"]}, "status": "posted"}},
                    {"$project": {"_id": 0, "id": 1}}], "as": "_scope_opening"}},
                    {"$match": {"$or": [{"_scope_parent.0.id": {"$exists": True}}, {"_scope_opening.0.id": {"$exists": True}}]}},
                    {"$unset": ["_scope_parent", "_scope_opening"]}]
            else:
                stages += [{"$match": {"_scope_parent.0.id": {"$exists": True}}}, {"$unset": "_scope_parent"}]
            return stages
        if self.name == "sites":
            return [{"$match": {**tenant, "id": selected}}]
        if self.name == "site_transfers_v2":
            return [{"$match": {**tenant, "source_site_id": selected, "destination_site_id": selected}}]
        if self.name == "stock_transfers":
            return [{"$match": {**tenant, "from_site_id": selected, "to_site_id": selected}}]
        if self.name == "parties":
            # Names/contact belong to company master data; a financial report may
            # include only parties actually assigned/referenced within its sites.
            stages = [{"$match": tenant}]
            for coll in ("bills", "payments", "challans"):
                stages.append({"$lookup": {"from": coll, "let": {"party": "$id"}, "pipeline": [
                    {"$match": {**tenant, "site_id": selected, "$expr": {"$eq": ["$party_id", "$$party"]}}},
                    {"$limit": 1}, {"$project": {"_id": 0, "id": 1}}], "as": f"_scope_{coll}"}})
            stages.append({"$lookup": {"from": "opening_balances", "let": {"party": "$id"}, "pipeline": [
                {"$match": {**tenant, "site_id": selected, "status": "posted", "kind": {"$in": ["party", "supplier_retention", "supplier_tax", "staff_advance"]}, "$expr": {"$eq": ["$entity_id", "$$party"]}}},
                {"$limit": 1}, {"$project": {"_id": 0, "id": 1}}], "as": "_scope_openings"}})
            stages += [{"$match": {"$or": [{"assigned_site_id": selected}, {"_scope_openings.0.id": {"$exists": True}},
                *[{f"_scope_{c}.0.id": {"$exists": True}} for c in ("bills", "payments", "challans")]]}},
                {"$set": {"opening_balance": {"$cond": [{"$in": ["$assigned_site_id", ids]},
                    {"$ifNull": ["$opening_balance", 0]}, 0]},
                    "opening_events": {"$cond": [{"$in": ["$assigned_site_id", ids]}, {"$ifNull": ["$opening_events", "$$REMOVE"]}, []]}}},
                {"$unset": ["_scope_bills", "_scope_payments", "_scope_challans", "_scope_openings"]}]
            return stages
        if self.name == "projects":
            # Project-wide WO/budget is visible only when every attached site is
            # in scope; never show a full-project budget beside partial costs.
            return [{"$match": tenant}, {"$lookup": {"from": "sites", "let": {"project": "$id"}, "pipeline": [
                {"$match": {**tenant, "$expr": {"$eq": ["$project_id", "$$project"]}}},
                {"$project": {"_id": 0, "id": 1}}], "as": "_scope_sites"}},
                {"$match": {"_scope_sites.0.id": {"$exists": True},
                            "_scope_sites": {"$not": {"$elemMatch": {"id": {"$nin": ids}}}}}},
                {"$unset": "_scope_sites"}]
        if self.name == "audit_logs":
            return [{"$match": {**tenant, "site_id": selected}}]
        if self.name == "users":
            return [{"$match": {**tenant, "assigned_site_ids": {"$in": ids}}}]
        if self.name in {"equipment", "vehicles"}:
            return [{"$match": {**tenant, "$or": [{"site_id": selected}, {"assigned_site_id": selected}]}}]
        if self.name == "bank_accounts":
            # Report bank names may be resolved, but company balances/account
            # numbers must not escape via financial-reconciliation helpers.
            return [{"$match": tenant}, {"$project": {"_id": 0, "id": 1, "name": 1, "bank_name": 1, "status": 1}}]
        if self.name in MASTER_NAMES:
            return [{"$match": tenant}]
        raise HTTPException(403, f"No scoped report contract for collection: {self.name}")

    def find(self, query=None, projection=None):
        stages = self.prefix() + [{"$match": query or {}}]
        if projection:
            stages.append({"$project": projection})
        return ReportCursor(self.raw, stages)

    async def find_one(self, query=None, projection=None):
        stages = self.prefix() + [{"$match": query or {}}, {"$limit": 1}]
        if projection:
            stages.append({"$project": projection})
        rows = await self.raw.aggregate(stages, maxTimeMS=10000).to_list(1)
        return rows[0] if rows else None

    def aggregate(self, pipeline, **kwargs):
        if any(set(stage) & {"$out", "$merge", "$unionWith", "$lookup"} for stage in pipeline):
            raise HTTPException(400, "Report aggregation needs an explicit scoped join contract")
        return ReportCursor(self.raw, self.prefix() + pipeline)

    async def count_documents(self, query, **kwargs):
        rows = await self.raw.aggregate(self.prefix() + [{"$match": query}, {"$count": "count"}], maxTimeMS=10000).to_list(1)
        return rows[0]["count"] if rows else 0


class ReportReader:
    def __init__(self, raw, user, requested=None):
        self.raw, self.user, self.requested = raw, user, requested
        self.ids = scope_ids(user, requested)

    def __getattr__(self, name):
        return ReportCollection(self, name)

    def __getitem__(self, name):
        return ReportCollection(self, name)


def report_reader(raw, user, requested=None):
    # Unrestricted reads preserve existing company semantics but queries below
    # still add the tenant fence; no old shared cached result is used for scopes.
    return ReportReader(raw, user, requested)


def current_report_sites():
    context = report_context.get()
    return scope_ids(context["user"], context.get("requested")) if context else []


class ReportDBProxy:
    def __init__(self, raw):
        self.raw = raw

    def __getattr__(self, name):
        context = report_context.get()
        if not context or (not current_report_sites() and name not in {"parties", "bank_accounts", "roznamcha_wallets"}):
            return self.raw[name]
        return report_reader(self.raw, context["user"], context.get("requested"))[name]

    def __getitem__(self, name):
        return self.__getattr__(name)


class ReportCacheProxy:
    def __init__(self, cache):
        self.cache = cache

    def scoped_key(self, key):
        context = report_context.get()
        # Version all keys so old unscoped snapshots can never be reused.
        scope = {"company": (context or {}).get("user", {}).get("company_id"),
                 "sites": sorted(current_report_sites())}
        digest = hashlib.sha256(json.dumps(scope, sort_keys=True).encode()).hexdigest()[:24]
        return f"scoped-report-v170:{digest}:{key}"

    async def get(self, key):
        return await self.cache.get(self.scoped_key(key))

    async def set(self, key, value, **kwargs):
        return await self.cache.set(self.scoped_key(key), value, **kwargs)

    async def get_or_compute(self, key, company_id, compute, ttl=60):
        # Single flight: when many users open the same report at once, it is calculated once.
        return await self.cache.get_or_compute(self.scoped_key(key), company_id, compute, ttl=ttl)


async def scoped_profit(company_id, **kwargs):
    from profit_engine import calculate_profit
    ids = current_report_sites()
    if ids:
        supplied = kwargs.get("site_ids")
        if supplied and not set(supplied).issubset(ids):
            raise HTTPException(403, "Profit scope exceeds assigned sites")
        kwargs["site_ids"] = supplied or ids
    return await calculate_profit(company_id, **kwargs)


async def scoped_profit_by_site(company_id, **kwargs):
    from profit_engine import calculate_profit_by_site
    return await calculate_profit_by_site(company_id, site_ids=current_report_sites() or None, **kwargs)