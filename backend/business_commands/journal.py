"""Persist preimages BEFORE writes. Never auto-steal a held company lock.

On standalone Mongo this compensates ordinary errors. A killed worker or failed
rollback leaves a durable lock and requires an operator-led recovery. Nothing
here asserts native ACID or high-contention throughput.
"""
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
        self.commands = raw_db.business_commands.with_options(
            write_concern=WriteConcern(w="majority", j=True))

    async def remember(self, collection, doc_id, before):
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

    async def insert_one(self, document, **kwargs):
        journal = active_journal.get()
        if journal is None:
            return await self.raw.insert_one(document, **kwargs)
        document.setdefault("_id", ObjectId())
        if await self.raw.find_one({"_id": document["_id"]}, {"_id": 1}):
            raise DuplicateKeyError("Document identity already exists")
        await journal.remember(self.raw.name, document["_id"], None)
        return await self.raw.insert_one(document, **kwargs)

    async def insert_many(self, documents, **kwargs):
        documents = list(documents)
        journal = active_journal.get()
        if journal is None:
            return await self.raw.insert_many(documents, **kwargs)
        for document in documents:
            document.setdefault("_id", ObjectId())
            if await self.raw.find_one({"_id": document["_id"]}, {"_id": 1}):
                raise DuplicateKeyError("Document identity already exists")
            await journal.remember(self.raw.name, document["_id"], None)
        return await self.raw.insert_many(documents, **kwargs)

    async def _mutation(self, operation, query, value=None, **kwargs):
        journal = active_journal.get()
        if journal is None:
            args = (query,) if value is None else (query, value)
            return await getattr(self.raw, operation)(*args, **kwargs)
        before = await self.raw.find_one(query)
        effective = dict(query)
        if before is not None:
            await journal.remember(self.raw.name, before["_id"], before)
            effective = {"$and": [query, {"_id": before["_id"]}]}
        elif kwargs.get("upsert"):
            # Deterministic insert identity makes a crash after an upsert
            # recoverable even if its acknowledgement never reached Python.
            doc_id = query.get("_id")
            if isinstance(doc_id, dict) or doc_id is None:
                doc_id = ObjectId()
            await journal.remember(self.raw.name, doc_id, None)
            effective = {**query, "_id": doc_id}
        args = (effective,) if value is None else (effective, value)
        return await getattr(self.raw, operation)(*args, **kwargs)

    async def update_one(self, query, update, **kwargs):
        return await self._mutation("update_one", query, update, **kwargs)

    async def replace_one(self, query, replacement, **kwargs):
        return await self._mutation("replace_one", query, replacement, **kwargs)

    async def find_one_and_update(self, query, update, **kwargs):
        return await self._mutation("find_one_and_update", query, update, **kwargs)

    async def delete_one(self, query, **kwargs):
        return await self._mutation("delete_one", query, **kwargs)

    async def _remember_many(self, query):
        journal = active_journal.get()
        if journal:
            rows = await self.raw.find(query).limit(1001).to_list(1001)
            if len(rows) > 1000:
                raise HTTPException(413, "Bulk change exceeds the safe command limit")
            for row in rows:
                await journal.remember(self.raw.name, row["_id"], row)

    async def update_many(self, query, update, **kwargs):
        if active_journal.get() and kwargs.get("upsert"):
            raise HTTPException(409, "Bulk upsert is not a safe business command")
        await self._remember_many(query)
        return await self.raw.update_many(query, update, **kwargs)

    async def delete_many(self, query, **kwargs):
        await self._remember_many(query)
        return await self.raw.delete_many(query, **kwargs)

    async def bulk_write(self, requests, **kwargs):
        if active_journal.get():
            raise HTTPException(409, "Bulk write requires a dedicated recovery-safe operation")
        return await self.raw.bulk_write(requests, **kwargs)


class JournalDatabase:
    def __init__(self, raw):
        self.raw = raw

    def __getattr__(self, name):
        value = getattr(self.raw, name)
        return JournalCollection(value) if isinstance(value, AsyncIOMotorCollection) else value

    def __getitem__(self, name):
        return JournalCollection(self.raw[name])