"""Plan 9 Dec pocket 10: batch history. Pages + search; a CA sees only batches of its share; a failed batch gives its number back;
an ulta voucher carries its number and party; a cancelled batch keeps its entry list; tax entries held back by the switch are listed
by name; a tax voucher shows under 'TDS / Tax jama aur refund'. ST7301 test data: one batch made and cancelled, one simulated register
row and one simulated half-made batch (both left in a released / failed state, nothing deleted)."""
import asyncio
import os
import sys
import uuid
from datetime import datetime, timedelta, timezone

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import maker_peek  # noqa: E402
from ca_book import tally, tally_register as tr, tally_settings as ts  # noqa: E402

real_load = ts.load
START, END = "2026-11-01", "2026-12-09"


async def real_maker():
    m = await maker_peek.maker(start=START, end=END)   # all sections on: used only to find a voucher
    await tr.mark(m)
    return m


async def main():
    out = {}
    m = await real_maker()
    cid, user = m.cid, m.user
    total = db.ca_tally_batches.count_documents({"company_id": cid, "state": {"$nin": ["preparing", "failed"]}})
    p1, p3 = await tr.history(user, 1, "", per=3), await tr.history(user, 3, "", per=3)
    one = await tr.history(user, 1, str(p1["rows"][-1]["number"]))
    out["1 pages + search: total, pages, newest first, number search"] = (p1["total"] == total, p1["pages"], [b["number"] for b in p1["rows"]] == sorted([b["number"] for b in p1["rows"]], reverse=True),
                                                                         len(p3["rows"]), [b["number"] for b in one["rows"]])
    lensed = {**user, "ca_lens": {"date_from": "2026-12-01", "date_to": "2026-12-31", "site_ids": None}}
    out["2 CA shared Dec: only batches inside Dec"] = all(b["date_from"] >= "2026-12-01" for b in (await tr.history(lensed, 1, ""))["rows"])
    last = db.ca_tally_batches.find_one({"company_id": cid, "number": {"$type": "number"}}, sort=[("number", -1)])["number"]
    half = {"id": str(uuid.uuid4()), "company_id": cid, "number": last + 1, "state": "preparing", "by": "p10 test", "date_from": START, "date_to": END, "site_ids": [],
            "created_at": (datetime.now(timezone.utc) - timedelta(minutes=10)).isoformat(), "vouchers": 0}
    db.ca_tally_batches.insert_one(dict(half))
    await tr.heal(cid)
    gone = db.ca_tally_batches.find_one({"company_id": cid, "id": half["id"]})
    nxt = db.ca_tally_batches.find_one({"company_id": cid, "number": {"$type": "number"}}, sort=[("number", -1)])["number"] + 1
    out["3 half-made batch: failed, number free again, not in history"] = (gone["state"], nxt == last + 1, half["id"] not in {b["id"] for b in (await tr.history(user, 1, "", per=50))["rows"]})
    v = next(x for x in m.vouchers if x["head"] == "bills")   # the company's own settings send only Purchase
    rev = max([d["rev"] for d in db.ca_tally_register.find({"company_id": cid, "entry_key": v["id"]}, {"rev": 1})] or [0]) + 1
    sim = f"{v['id']}-p10sim"
    row = tr.entry_row(m, {**v, "guid": sim, "rev": rev}, {"id": "p10-sim", "number": 0}, tr.now())
    row.update(state="in_tally", resolution="reverse", sent={**row["sent"], "number": "P10-SIM"})
    db.ca_tally_register.update_one({"company_id": cid, "voucher_id": sim}, {"$set": row}, upsert=True)
    try:
        maker = await tally.Maker(user, START, END).load()   # the company's own saved settings
        held = [s for s in maker.skipped if s["tally_section"] == "tax_paid"]
        out["4 tax entries held back by the switch are listed by name"] = (len(held), maker.by_hand.get("tax_paid", [0])[0], held[0]["reason"][:60] if held else None)
        try:
            b = await tr.create(maker, {"id": user["id"], "name": user.get("name") or "Owner"}, backup_ok=True)
        except Exception as e:   # noqa: BLE001
            out["5 batch"] = f"not made: {getattr(e, 'detail', e)}"
            return out
        flip = db.ca_tally_register.find_one({"company_id": cid, "kind": "reversal", "batch_id": b["id"]}, {"_id": 0})
        out["5 ulta row: number + party in history"] = (flip["sent"].get("number"), bool(flip["sent"].get("party")),
                                                       next(r for r in (await tr.entries_of(user, b["id"]))["rows"] if r["kind"] == "reversal")["number"])
        await tr.cancel({"id": user["id"], "name": "p10 test", "company_id": cid}, b["id"])
        page = await tr.entries_of(user, b["id"])
        out["6 cancelled batch keeps its entry list"] = (b["vouchers"], len(page["rows"]), page["rows"][0]["today"][:40])
        out["7 tax label"] = tr.section_label({"section": "tax_paid", "title": "Supplier payments", "head": "supplier"})
    finally:
        db.ca_tally_register.update_one({"company_id": cid, "voucher_id": sim}, {"$set": {"state": "released", "resolution": None, "reversal_batch": None, "note": "pocket 10 test row"}})
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
