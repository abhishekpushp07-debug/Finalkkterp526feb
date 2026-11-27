"""Persist preimages BEFORE writes. Never auto-steal a held company lock.

On standalone Mongo this compensates ordinary errors. A killed worker or failed
rollback leaves a durable lock and requires an operator-led recovery. Nothing
here asserts native ACID or high-contention throughput.
"""
import time
from copy import deepcopy

from bson import BSON, ObjectId
from fastapi import HTTPException
from motor.motor_asyncio import AsyncIOMotorCollection
from pymongo.write_concern import WriteConcern
from pymongo.errors import DuplicateKeyError

from .context import active_journal


class Journal:
    def __init__(self, raw_db, command_id):
        self.db, self.command_id = raw_db, command_id
        self.steps, self.seen, self.bytes = [], set(), 0
        self.renewed_at, self.lost = time.monotonic(), False
        self.commands = raw_db.business_commands.with_options(
            write_concern=WriteConcern(w="majority", j=True))

    def assert_owner(self):
        # Stop writing well before anyone may take the company lock over (recovery.FENCE < LEASE).
        from .recovery import FENCE
        if self.lost or time.monotonic() - self.renewed_at > FENCE:
            raise HTTPException(503, "Save could not confirm its company lock and was stopped safely. Please save again.")

    async def remember(self, collection, doc_id, before):
        self.assert_owner()
        key = (collection, str(doc_id))
        if key in self.seen:
            return
        step = {"collection": collection, "document_id": doc_id,
                "before": deepcopy(before)}
        size = len(BSON.encode(step))
        if len(self.steps) >= 1000 or self.bytes + size > 4_000_000:
            raise HTTPException(413, "This change is too large for one safe save. Split it into smaller entries.")
        result = await self.commands.update_one(
            {"_id": self.command_id, "state": "running"},
            {"$push": {"preimages": step}})
        if result.matched_count != 1:
            raise HTTPException(409, "Save ownership changed. No further changes were applied.")
        self.steps.append(step)
        self.seen.add(key)
        self.bytes += size

    async def rollback(self):
        # Company lock remains held throughout. Restoring the FIRST preimage
        # also undoes repeated writes to the same document in this command.
        await self.db.audit_logs.delete_many({"audit_version": 2, "command_id": self.command_id})
        for step in reversed(self.steps):
            collection = self.db[step["collection"]]
            if step["before"] is None:
                await collection.delete_one({"_id": step["document_id"]})
            else:
                await collection.replace_one({"_id": step["document_id"]},
                                             step["before"], upsert=True)


class JournalCollection:
    def __init__(self, raw):
        self.raw = raw

    def __getattr__(self, name):
        return getattr(self.raw, name)

    def _audit_context(self):
        from .context import request_context
        from global_audit.service import auditable
        context = request_context.get() or {}
        return {**context, "actor": context.get("actor")} if auditable(self.raw.name) else None

    def _assert_company(self, doc):
        context = self._audit_context()
        if not context or not context.get("actor"): return
        value = doc.get("company_id", context["actor"]["company_id"]) if doc else None
        if isinstance(value, dict) and set(value) == {"$literal"}: value = value["$literal"]
        if value == "$company_id": return
        if context and doc and value != context["actor"]["company_id"]:
            raise HTTPException(403, "Cannot mutate another company's records")

    async def _assert_site_open(self, docs, update=None):
        # Inactive site = view only: one lock for every entry write of the app.
        from .context import request_context
        from site_lock import assert_open, written
        await assert_open(self.raw, request_context.get(), [*docs, *written(update)], update)

    def _assert_update(self, value):
        if isinstance(value, list):
            for stage in value:
                for key in ("$set", "$addFields", "$replaceWith"):
                    if isinstance(stage.get(key), dict): self._assert_company(stage[key])
        elif isinstance(value, dict):
            self._assert_company(value.get("$set", value))
            self._assert_company(value.get("$setOnInsert", {}))

    async def _audit_after(self, rows, inserted=()):
        context = self._audit_context()
        if active_journal.get() or not context: return
        from global_audit.service import emit_single
        pairs = [(row, row["_id"]) for row in rows] + [(None, pk) for pk in inserted]
        audit_ids, events = [], []
        try:
            for before, pk in pairs:
                after = await self.raw.find_one({"_id": pk})
                audit_id = await emit_single(self.raw.database, self.raw.name, before, after, context, events)
                if audit_id: audit_ids.append(audit_id)
        except Exception:
            if audit_ids: await self.raw.database.audit_logs.delete_many({"audit_version": 2, "id": {"$in": audit_ids}})
            for before, pk in reversed(pairs):
                if before is None: await self.raw.delete_one({"_id": pk})
                else: await self.raw.replace_one({"_id": pk}, before, upsert=True)
            raise
        from owner_alerts import record_checked_changes
        await record_checked_changes(self.raw.database, events, context)

    async def insert_one(self, document, **kwargs):
        self._assert_company(document)
        await self._assert_site_open([document])
        journal = active_journal.get()
        if journal is None:
            result = await self.raw.insert_one(document, **kwargs)
            await self._audit_after([], [result.inserted_id])
            return result
        fresh = "_id" not in document
        document.setdefault("_id", ObjectId())
        # A just-generated ObjectId cannot already exist; only caller-supplied identities need the check.
        if not fresh and await self.raw.find_one({"_id": document["_id"]}, {"_id": 1}):
            raise DuplicateKeyError("Document identity already exists")
        await journal.remember(self.raw.name, document["_id"], None)
        return await self.raw.insert_one(document, **kwargs)

    async def insert_many(self, documents, **kwargs):
        documents = list(documents)
        for document in documents: self._assert_company(document)
        await self._assert_site_open(documents)
        journal = active_journal.get()
        if journal is None:
            result = await self.raw.insert_many(documents, **kwargs)
            await self._audit_after([], result.inserted_ids)
            return result
        for document in documents:
            fresh = "_id" not in document
            document.setdefault("_id", ObjectId())
            if not fresh and await self.raw.find_one({"_id": document["_id"]}, {"_id": 1}):
                raise DuplicateKeyError("Document identity already exists")
            await journal.remember(self.raw.name, document["_id"], None)
        return await self.raw.insert_many(documents, **kwargs)

    async def _mutation(self, operation, query, value=None, **kwargs):
        journal = active_journal.get()
        if journal is None and not self._audit_context():
            args = (query,) if value is None else (query, value)
            return await getattr(self.raw, operation)(*args, **kwargs)
        before = await self.raw.find_one(query)
        self._assert_company(before)
        if before is not None or kwargs.get("upsert"):
            await self._assert_site_open([before], value)
        if value:
            self._assert_update(value)
        if before is None and kwargs.get("upsert"): self._assert_company(query)
        effective = dict(query)
        if before is not None:
            if journal: await journal.remember(self.raw.name, before["_id"], before)
            effective = {"$and": [query, {"_id": before["_id"]}]}
        elif kwargs.get("upsert"):
            # Deterministic insert identity makes a crash after an upsert
            # recoverable even if its acknowledgement never reached Python.
            doc_id = query.get("_id")
            if isinstance(doc_id, dict) or doc_id is None:
                doc_id = ObjectId()
            if journal: await journal.remember(self.raw.name, doc_id, None)
            effective = {**query, "_id": doc_id}
        args = (effective,) if value is None else (effective, value)
        result = await getattr(self.raw, operation)(*args, **kwargs)
        inserted = [effective["_id"]] if before is None and kwargs.get("upsert") else []
        await self._audit_after([before] if before else [], inserted)
        return result

    async def update_one(self, query, update, **kwargs):
        return await self._mutation("update_one", query, update, **kwargs)

    async def replace_one(self, query, replacement, **kwargs):
        return await self._mutation("replace_one", query, replacement, **kwargs)

    async def find_one_and_update(self, query, update, **kwargs):
        return await self._mutation("find_one_and_update", query, update, **kwargs)

    async def find_one_and_replace(self, query, replacement, **kwargs):
        return await self._mutation("find_one_and_replace", query, replacement, **kwargs)

    async def find_one_and_delete(self, query, **kwargs):
        return await self._mutation("find_one_and_delete", query, **kwargs)

    async def delete_one(self, query, **kwargs):
        return await self._mutation("delete_one", query, **kwargs)

    async def _remember_many(self, query):
        journal = active_journal.get()
        if journal or self._audit_context():
            rows = await self.raw.find(query).limit(1001).to_list(1001)
            if len(rows) > 1000:
                raise HTTPException(413, "Bulk change exceeds the safe command limit")
            for row in rows:
                self._assert_company(row)
                if journal: await journal.remember(self.raw.name, row["_id"], row)
            return rows
        return []

    async def update_many(self, query, update, **kwargs):
        if active_journal.get() and kwargs.get("upsert"):
            raise HTTPException(409, "Bulk upsert is not a safe business command")
        rows = await self._remember_many(query)
        if rows: await self._assert_site_open(rows, update)
        self._assert_update(update)
        result = await self.raw.update_many(query, update, **kwargs)
        await self._audit_after(rows)
        return result

    async def delete_many(self, query, **kwargs):
        rows = await self._remember_many(query)
        if rows: await self._assert_site_open(rows)
        result = await self.raw.delete_many(query, **kwargs)
        await self._audit_after(rows)
        return result

    async def bulk_write(self, requests, **kwargs):
        if active_journal.get() or self._audit_context():
            from pymongo.results import BulkWriteResult
            result = {"nInserted": 0, "nMatched": 0, "nModified": 0, "nRemoved": 0, "nUpserted": 0, "upserted": [], "writeErrors": [], "writeConcernErrors": []}
            for index, op in enumerate(requests):
                name = type(op).__name__
                if name == "InsertOne":
                    await self.insert_one(op._doc); result["nInserted"] += 1
                elif name in ("DeleteOne", "DeleteMany"):
                    outcome = await (self.delete_one if name == "DeleteOne" else self.delete_many)(op._filter)
                    result["nRemoved"] += outcome.deleted_count
                elif name in ("UpdateOne", "UpdateMany", "ReplaceOne"):
                    method = {"UpdateOne": self.update_one, "UpdateMany": self.update_many, "ReplaceOne": self.replace_one}[name]
                    outcome = await method(op._filter, op._doc, upsert=op._upsert)
                    result["nMatched"] += outcome.matched_count; result["nModified"] += outcome.modified_count
                    if outcome.upserted_id is not None:
                        result["nUpserted"] += 1; result["upserted"].append({"index": index, "_id": outcome.upserted_id})
                else: raise HTTPException(409, "Unsupported audited bulk operation")
            return BulkWriteResult(result, True)
        return await self.raw.bulk_write(requests, **kwargs)


class JournalDatabase:
    def __init__(self, raw):
        self.raw = raw

    def __getattr__(self, name):
        value = getattr(self.raw, name)
        return JournalCollection(value) if isinstance(value, AsyncIOMotorCollection) else value

    def __getitem__(self, name):
        return JournalCollection(self.raw[name])