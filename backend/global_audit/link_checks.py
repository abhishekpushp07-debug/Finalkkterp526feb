"""Read-only checks over complete linked sets; never infer a posting from an unpaid due."""
from deps import db
from access_control.record_scope import can_view
from supplier_settlement import money


class LinkChecks:
    def __init__(self, user):
        self.user, self.checks = user, []
        self.tenant = {"company_id": user["company_id"]}

    def allowed(self, key, title, resources):
        if all(can_view(self.user, resource) for resource in resources):
            return True
        self.checks.append({"key": key, "title": title, "status": "restricted",
                            "message": "Not evaluated: separate linked-record access required."})
        return False

    def result(self, key, title, ok, message, **evidence):
        self.checks.append({"key": key, "title": title, "status": "matched" if ok else "warning",
                            "message": "Recorded links match this check." if ok else message, **evidence})

    async def total(self, collection, query, field):
        rows = await db[collection].aggregate([
            {"$match": {**query, **self.tenant}},
            {"$group": {"_id": None, "total": {"$sum": f"${field}"}, "count": {"$sum": 1}}},
            {"$project": {"_id": 0, "total": 1, "count": 1}},
        ], maxTimeMS=10000).to_list(1)
        return rows[0] if rows else {"total": 0, "count": 0}

    async def amount(self, key, title, collection, query, field, expected, resources):
        if not self.allowed(key, title, resources):
            return
        actual = await self.total(collection, query, field)
        expected, total = money(expected), money(actual["total"])
        self.result(key, title, total == expected and (expected == 0 or actual["count"] > 0),
                    "Expected linked posting missing or amounts do not match the recorded source.",
                    expected_amount=expected, linked_amount=total,
                    issue_kind="missing" if not actual["count"] and expected else "inconsistent" if total != expected else None)

    async def exists(self, key, title, collection, query, resources):
        if self.allowed(key, title, resources):
            rows = await db[collection].find({**query, **self.tenant}, {"_id": 0, "id": 1}).limit(2).to_list(2)
            self.result(key, title, len(rows) == 1,
                        "Expected linked posting missing." if not rows else "Duplicate automatic postings found.",
                        issue_kind="missing" if not rows else "duplicate" if len(rows) > 1 else None)

    async def mirrors(self, key, title, collection, query, target, reverse_field, pointer, resources,
                      comparisons=(), signed_amount=None):
        """Each child needs exactly one correctly linked mirror; no preview truncation."""
        if not self.allowed(key, title, resources):
            return
        equality = [{"$eq": [f"$mirror.{reverse_field}", "$id"]}]
        if pointer:
            equality.append({"$eq": ["$mirror.id", f"${pointer}"]})
        equality += [{"$eq": [{"$ifNull": [f"$mirror.{right}", None]},
                               {"$ifNull": [f"${left}", None]}]} for left, right in comparisons]
        if signed_amount is not None:
            equality.append({"$eq": ["$mirror.amount", {"$multiply": ["$amount", signed_amount]}]})
        matching_refs = [{"$eq": [f"${reverse_field}", "$$child"]}]
        if pointer:
            matching_refs.append({"$eq": ["$id", "$$pointer"]})
        rows = await db[collection].aggregate([
            {"$match": {**query, **self.tenant}},
            {"$lookup": {"from": target, "let": {"child": "$id", "pointer": f"${pointer}" if pointer else None}, "pipeline": [
                {"$match": {**self.tenant, "$expr": {"$or": matching_refs}}},
                {"$limit": 2}, {"$project": {"_id": 0}}], "as": "mirrors"}},
            {"$set": {"mirror": {"$arrayElemAt": ["$mirrors", 0]}}},
            {"$match": {"$expr": {"$not": [{"$and": [
                {"$eq": [{"$size": "$mirrors"}, 1]}, *equality]}]}}},
            {"$group": {"_id": None, "unmatched": {"$sum": 1},
                "missing": {"$sum": {"$cond": [{"$eq": [{"$size": "$mirrors"}, 0]}, 1, 0]}},
                "duplicate": {"$sum": {"$cond": [{"$gt": [{"$size": "$mirrors"}, 1]}, 1, 0]}},
                "inconsistent": {"$sum": {"$cond": [{"$eq": [{"$size": "$mirrors"}, 1]}, 1, 0]}}}},
            {"$project": {"_id": 0}},
        ], maxTimeMS=10000).to_list(1)
        count = rows[0]["unmatched"] if rows else 0
        self.result(key, title, not count,
                    "Expected linked posting missing, duplicated, or inconsistent with its source.",
                    unmatched_records=count,
                    issue_counts={k: rows[0][k] if rows else 0 for k in ("missing", "duplicate", "inconsistent")})

    def response(self):
        status = "warning" if any(c["status"] == "warning" for c in self.checks) else (
            "partial" if any(c["status"] in ("restricted", "unresolved") for c in self.checks) else (
                "checked" if self.checks else "not_evaluated"))
        return {"status": status, "checks": self.checks,
                "basis": "Only recorded automatic-link expectations checked; unpaid dues are not missing postings. No records changed. This is not full journey certification."}