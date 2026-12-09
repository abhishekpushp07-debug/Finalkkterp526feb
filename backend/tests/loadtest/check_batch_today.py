"""Plan 10 Dec pocket 3: batch history shows what each batch carried ('Bheja gaya tab') and today's state worked out from today's
data ('Aaj ki haalat'). A resent edited entry never changes an old batch's details (R-BUG-161); a change shows without opening its
period first (R-BUG-147). ST7301 test data: one synthetic voucher sent in two batches, both cancelled (nothing deleted)."""
import asyncio
import copy
import os
import sys
import uuid

import requests

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import maker_peek  # noqa: E402
from ca_book import tally, tally_register as tr  # noqa: E402

START, END = "2026-11-01", "2026-12-09"
API = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].strip()


async def own_maker(user, extra=None):
    m = await tally.Maker(user, START, END).load()   # the company's own settings (Purchase on)
    if extra:
        m.vouchers.append(extra)
    return m


async def main():
    out = {}
    peek = await maker_peek.maker(start=START, end=END)
    user = peek.user
    actor = {"id": user["id"], "name": "p3 test", "company_id": user["company_id"]}
    base = next(v for v in peek.vouchers if v["head"] == "bills")
    fake = copy.deepcopy(base)
    tag = uuid.uuid4().hex[:8]
    fake.update(id=f"{base['id']}-p3test-{tag}", entry_id=f"p3test-{tag}", number=f"P3-{tag}", narration="SitePe pocket 3 test voucher")
    first = await tr.create(await own_maker(user, copy.deepcopy(fake)), actor, backup_ok=True)
    await tr.cancel(actor, first["id"])
    edited = copy.deepcopy(fake)
    edited.update(date="2026-12-05", amount=fake["amount"] * 2, pairs=[(k, x * 2) for k, x in fake["pairs"]])
    second = await tr.create(await own_maker(user, edited), actor, backup_ok=True)
    a = next(r for r in (await tr.entries_of(user, first["id"]))["rows"] if r["number"] == fake["number"])
    b = next(r for r in (await tr.entries_of(user, second["id"]))["rows"] if r["number"] == fake["number"])
    out["1 old batch keeps what it carried; new batch has the new details"] = ((a["date"], a["amount"]) == (fake["date"], round(fake["amount"], 2)),
                                                                             (b["date"], b["amount"]) == ("2026-12-05", round(fake["amount"] * 2, 2)))
    await tr.cancel(actor, second["id"])
    out["2 both sends kept on the register row"] = len(db.ca_tally_register.find_one({"company_id": user["company_id"], "entry_key": fake["id"]})["sends"])

    imported = db.ca_tally_batches.find_one({"company_id": user["company_id"], "state": "imported"}, sort=[("number", -1)])
    page = await tr.entries_of(user, imported["id"])
    out["3 today's state from today's data: unchanged = Tally me hai"] = (imported["number"], {r["today"][:12] for r in page["rows"]})
    target = next(r for r in page["rows"] if r["state"] == "in_tally")
    stored = db.ca_tally_register.find_one({"company_id": user["company_id"], "voucher_id": target["voucher_id"]}).get("drift")
    real_load = tally.Maker.load

    async def changed_load(self):   # as if the bill was edited today, without anyone opening its period
        m = await real_load(self)
        for v in m.vouchers:
            if v["id"] == next(d["entry_key"] for d in db.ca_tally_register.find({"voucher_id": target["voucher_id"]})):
                v["amount"], v["pairs"] = v["amount"] + 1, [(k, x + (1 if x > 0 else 0)) for k, x in v["pairs"][:-1]] + [(v["pairs"][-1][0], v["pairs"][-1][1] - 1)]
        return m
    tally.Maker.load = changed_load
    try:
        row = next(r for r in (await tr.entries_of(user, imported["id"]))["rows"] if r["voucher_id"] == target["voucher_id"])
    finally:
        tally.Maker.load = real_load
    out["4 an edit shows at once (stored flag not needed)"] = (stored, row["today_why"], row["today"][:70])

    from auth import create_access_token
    c = db.companies.find_one({"id": user["company_id"]})
    tok = create_access_token({"user_id": user["id"], "company_id": c["id"], "pv": db.users.find_one({"id": user["id"]}).get("pin_version", 0)})
    r = requests.get(f"{API}/api/ca-book/tally/batches/{imported['id']}/entries", headers={"Authorization": f"Bearer {tok}"}, timeout=120)
    out["5 app route: columns say 'bheja tab'"] = (r.status_code, [x["label"] for x in r.json()["columns"]][:5])
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
