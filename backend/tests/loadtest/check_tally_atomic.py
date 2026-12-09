"""Review fix R-BUG-130 + CA period limit (ST7301, Preview test company). Every Tally register / batch / ledger row of ST7301 is
copied first and put back exactly at the end. In-process app, so a stop half way can be forced.
A: register write fails half way -> batch undone at once, entries free again
B/C/D: server stopped while a batch was being made / confirmed / cancelled -> the next look finishes or undoes it
E: normal batch + exact confirm -> imported, entries in Tally
F: queued reversals for a shared CA: only its own period and sites"""
import asyncio
import os
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

sync = fixture.mongo()
import httpx  # noqa: E402
from auth import create_access_token  # noqa: E402
from ca_book import tally_register as tr  # noqa: E402
from server import app  # noqa: E402

COLLS = ["ca_tally_register", "ca_tally_batches", "ca_tally_ledgers", "ca_tally_lists", "ca_tally_dup_ok"]
Q = {"date_from": "2026-07-01", "date_to": "2026-12-09"}


class FailingRegister:
    def __init__(self, real, after):
        self.real, self.left = real, after

    def __getattr__(self, name):
        return getattr(self.real, name)

    async def update_one(self, *a, **k):
        self.left -= 1
        if self.left < 0:
            raise RuntimeError("forced stop half way")
        return await self.real.update_one(*a, **k)


class DbWith:
    def __init__(self, real, register):
        self.real, self.register = real, register

    def __getattr__(self, name):
        return self.register if name == "ca_tally_register" else getattr(self.real, name)


def state(cid, batch_id=None):
    rows = list(sync.ca_tally_register.find({"company_id": cid, **({"batch_id": batch_id} if batch_id else {})}, {"state": 1}))
    count = {s: sum(r["state"] == s for r in rows) for s in sorted({r["state"] for r in rows})}
    open_b = sync.ca_tally_batches.count_documents({"company_id": cid, "state": {"$in": ["open", *tr.HALF]}})
    return count, open_b


async def main():
    company = sync.companies.find_one({"code": "ST7301"})
    cid = company["id"]
    owner = sync.users.find_one({"company_id": cid, "is_owner": True})
    head = {"Authorization": "Bearer " + create_access_token({"user_id": owner["id"], "company_id": cid, "pv": owner.get("pin_version", 0)})}
    saved = {c: list(sync[c].find({"company_id": cid})) for c in COLLS}
    print("copied", {c: len(v) for c, v in saved.items()})
    out = {}
    try:
        sync.ca_tally_register.update_many({"company_id": cid, "kind": "entry"}, {"$set": {"state": "released"}})   # every entry 'Nahi bheji' again
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url="http://t", timeout=120) as client:
            view = lambda: client.get("/api/ca-book/tally", params=Q, headers=head)  # noqa: E731
            new = lambda: client.post("/api/ca-book/tally/batches", json={**Q, "backup_ok": True}, headers=head)  # noqa: E731
            r0 = (await view()).json()["register"]
            out["start"] = (r0["new"], r0["open_batch"])
            # A
            real = tr.db
            tr.db = DbWith(real, FailingRegister(real.ca_tally_register, 3))
            try:
                ra = await new()
            finally:
                tr.db = real
            last = sync.ca_tally_batches.find_one({"company_id": cid}, sort=[("number", -1)])
            out["A"] = (ra.status_code, last["state"], state(cid, last["id"]), (await view()).json()["register"]["new"])
            # B: made fully, then pretend the server stopped while it was still 'preparing' (2 minutes ago)
            b = (await new()).json()
            old = (datetime.now(timezone.utc) - timedelta(minutes=5)).isoformat()
            sync.ca_tally_batches.update_one({"id": b["id"]}, {"$set": {"state": "preparing", "created_at": old}})
            hidden = (await client.get(f"/api/ca-book/tally/batches/{b['id']}/file", params={"backup_ok": "true"}, headers=head)).status_code
            await view()
            out["B"] = (b["vouchers"], hidden, sync.ca_tally_batches.find_one({"id": b["id"]})["state"], state(cid, b["id"]))
            # C: confirm decided, server stopped before the entries were marked
            c = (await new()).json()
            sync.ca_tally_batches.update_one({"id": c["id"]}, {"$set": {"state": "confirming", "imported_at": tr.now(), "tally_created": c["vouchers"], "tally_errors": 0}})
            await view()
            out["C"] = (sync.ca_tally_batches.find_one({"id": c["id"]})["state"], state(cid, c["id"]))
            # D: cancel decided, server stopped before the entries were freed (uses a new batch: C's entries are in Tally now)
            sync.ca_tally_register.update_many({"company_id": cid, "batch_id": c["id"]}, {"$set": {"state": "released"}})
            d = (await new()).json()
            sync.ca_tally_batches.update_one({"id": d["id"]}, {"$set": {"state": "cancelling", "cancelled_by": "test"}})
            await view()
            out["D"] = (sync.ca_tally_batches.find_one({"id": d["id"]})["state"], state(cid, d["id"]))
            # E: normal
            e = (await new()).json()
            conf = (await client.post(f"/api/ca-book/tally/batches/{e['id']}/imported", json={"created": e["vouchers"], "errors": 0}, headers=head)).json()
            out["E"] = (e["vouchers"], conf["ok"], sync.ca_tally_batches.find_one({"id": e["id"]})["state"], state(cid, e["id"]))
        # F: two corrections asked (ulta + naya): one inside the CA's shared October / site, one outside
        rows = list(sync.ca_tally_register.find({"company_id": cid, "batch_id": e["id"], "kind": "entry"}).sort("date", 1))
        inside = next((r for r in rows if r.get("site_id")), rows[0])
        outside = next(r for r in rows if r["date"] != inside["date"])
        for r in (inside, outside):
            sync.ca_tally_register.update_one({"_id": r["_id"]}, {"$set": {"resolution": "reverse", "reversal_batch": None}})
        lens = {"date_from": inside["date"], "date_to": inside["date"], "site_ids": [inside["site_id"]] if inside.get("site_id") else []}
        ca = SimpleNamespace(cid=cid, user={"company_id": cid, "ca_lens": lens}, book=SimpleNamespace(sites=lens["site_ids"] or None),
                             start=lens["date_from"], end=lens["date_to"])   # the view's own period (pocket 9)
        owner_view = SimpleNamespace(cid=cid, user={"company_id": cid, "is_owner": True, "id": owner["id"]}, book=SimpleNamespace(sites=None),
                                     start="2000-01-01", end="2099-12-31")
        got_ca = {d["voucher_id"] for d in await tr.queued_docs(ca)}
        got_owner = {d["voucher_id"] for d in await tr.queued_docs(owner_view)}
        out["F"] = (inside["voucher_id"] in got_ca, outside["voucher_id"] in got_ca, len(got_owner))
    finally:
        restored = {}
        for c, docs in saved.items():
            ids = [d["_id"] for d in docs]
            gone = sync[c].delete_many({"company_id": cid, "_id": {"$nin": ids}}).deleted_count   # only rows this test made
            for d in docs:
                sync[c].replace_one({"_id": d["_id"]}, d, upsert=True)
            restored[c] = (len(docs), sync[c].count_documents({"company_id": cid}), gone)
        out["restored (copied, now, test rows removed)"] = restored
    for k, v in out.items():
        print(k, v)


asyncio.run(main())
