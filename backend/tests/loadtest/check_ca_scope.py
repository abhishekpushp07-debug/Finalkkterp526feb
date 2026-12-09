"""Plan 9 Dec pocket 9: CA period / site limits on corrections. One simulated register row on ST7301 (released at the end):
a voucher sent in November whose entry now sits in December, with 'ulta + naya' asked for."""
import asyncio
import os
import sys

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import maker_peek  # noqa: E402
from ca_book import tally_register as tr  # noqa: E402
from fastapi import HTTPException  # noqa: E402


async def view(start, end, lens=None):
    m = await maker_peek.maker(start=start, end=end)
    if lens:
        m.user = {**m.user, "ca_lens": lens}
    return m, await tr.mark(m)


async def decide(m, vid):
    try:
        await tr.correct(m, vid, "undo", {"id": m.user["id"], "name": "test", "company_id": m.cid})
        return "decided"
    except HTTPException as e:
        return e.status_code


async def main():
    out = {}
    m, _ = await view("2026-12-01", "2026-12-31")
    cid = m.cid
    v = next(x for x in m.vouchers if x["tally_state"] == "new" and x.get("site_id") and x["head"] == "govt")
    other_site = db.sites.find_one({"company_id": cid, "id": {"$ne": v["site_id"]}}, {"id": 1})["id"]
    row = tr.entry_row(m, {**v, "guid": f"{v['id']}-p9sim", "rev": 1}, {"id": "p9-sim", "number": 0}, tr.now())
    row.update(state="in_tally", date="2026-11-15", resolution="reverse", resolution_by="test")
    db.ca_tally_register.update_one({"company_id": cid, "voucher_id": row["voucher_id"]}, {"$set": row}, upsert=True)
    sim = row["voucher_id"]
    try:
        dec, page = await view("2026-12-01", "2026-12-31")
        state = next(x["tally_state"] for x in dec.vouchers if x["id"] == v["id"])
        out["1 Dec view: new voucher waits, no Nov ulta in the Dec batch, Nov item not listed"] = (
            state, sim in {d["voucher_id"] for d in await tr.queued_docs(dec)}, sim in {f["voucher_id"] for f in page["corrections"]}, page["waiting"])
        nov, page = await view("2026-11-01", "2026-11-30")
        out["2 Nov view: the ulta goes in the Nov batch and is listed"] = (sim in {d["voucher_id"] for d in await tr.queued_docs(nov)},
                                                                          next((f["why"] for f in page["corrections"] if f["voucher_id"] == sim), None))
        dec_ca, page = await view("2026-12-01", "2026-12-31", {"date_from": "2026-12-01", "date_to": "2026-12-31", "site_ids": None})
        out["3 CA shared only Dec: cannot see or decide the Nov voucher"] = (sim in {f["voucher_id"] for f in page["corrections"]}, await decide(dec_ca, sim))
        nov_ca, page = await view("2026-11-01", "2026-11-30", {"date_from": "2026-11-01", "date_to": "2026-12-31", "site_ids": [other_site]})
        out["4 CA of another site: cannot see or decide it, not in its batch"] = (sim in {f["voucher_id"] for f in page["corrections"]}, await decide(nov_ca, sim),
                                                                                  sim in {d["voucher_id"] for d in await tr.queued_docs(nov_ca)})
        nov_ok, page = await view("2026-11-01", "2026-11-30", {"date_from": "2026-11-01", "date_to": "2026-12-31", "site_ids": [v["site_id"]]})
        out["5 CA of that site + period: sees it and may decide"] = (sim in {f["voucher_id"] for f in page["corrections"]}, await decide(nov_ok, sim))
    finally:
        db.ca_tally_register.update_one({"company_id": cid, "voucher_id": sim}, {"$set": {"state": "released", "resolution": None, "note": "pocket 9 test row"}})
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
