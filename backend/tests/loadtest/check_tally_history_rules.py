"""Plan 10 Dec, CA / Tally history: 1 an old batch without its own send details says so (never today's figures), 2 a new send keeps its
section, 3 a voucher whose date moved outside the batch's period is 'changed', not 'cancelled', 4 a voucher truly gone stays 'cancel'.
ST7301 test data: one simulated released register row (fake entry key, never matches a voucher; nothing deleted)."""
import asyncio
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import maker_peek  # noqa: E402

db = maker_peek.sync
from ca_book import tally_register as tr  # noqa: E402


async def main():
    out = {}
    m = await maker_peek.maker(start="2026-11-01", end="2026-12-09")
    cid, user = m.cid, m.user
    batches = list(db.ca_tally_batches.find({"company_id": cid, "number": {"$type": "number"}, "state": {"$nin": ["preparing", "failed"]}}, {"_id": 0, "id": 1, "number": 1}).sort("number", 1))
    old, new = batches[0], batches[-1]
    fake = {"company_id": cid, "voucher_id": "sitepe-p10legacy-sim", "entry_key": "sitepe-p10legacy-none", "kind": "entry", "rev": 1, "head": "bills", "title": "Bills",
            "entry_id": "p10legacy", "date": "2026-12-09", "site_id": None, "type": "Purchase", "amount": 4321.0, "fingerprint": "", "section": "party",
            "state": "released", "batch_id": new["id"], "batch_no": new["number"], "batches": [old["id"], new["id"]], "resolution": None, "reversal_batch": None,
            "sent": {"type": "Purchase", "number": "TODAY-NO", "party": "Today Party", "entries": []}, "updated_at": tr.now()}
    db.ca_tally_register.update_one({"company_id": cid, "voucher_id": fake["voucher_id"]}, {"$set": fake}, upsert=True)
    page = await tr.entries_of(user, old["id"])
    row = next(r for r in page["rows"] if r["voucher_id"] == fake["voucher_id"])
    out["1 old batch without its send details: label, no today's figures"] = (row.get("legacy"), row["amount"] == "" and row["number"] == "" and row["party"] == "",
                                                                             row["today"].startswith(tr.LEGACY))
    v = m.vouchers[0]
    out["2 a new send keeps its section (and title)"] = {k: tr.send_of({**tr.entry_row(m, {**v, "guid": "x", "rev": 1}, {"id": "b", "number": 1}, tr.now())})[k] is not None
                                                       for k in ("section", "title")}
    sent = [r for r in db.ca_tally_register.find({"company_id": cid, "kind": "entry", "state": "in_tally"}, {"_id": 0})]
    live = {x["id"] for x in m.vouchers}
    r = next((x for x in sent if x["entry_key"] in live), None)
    if r:
        d = date.fromisoformat(r["date"])
        elsewhere = {"date_from": (d + timedelta(days=1)).isoformat(), "date_to": (d + timedelta(days=1)).isoformat(), "site_ids": None}
        whys, _ = await tr.today_of(user, elsewhere, [r])
        out["3 voucher outside the batch's period (date moved): not 'cancel'"] = (whys[r["voucher_id"]] in (None, "badli"), whys[r["voucher_id"]])
        ghost = {**r, "voucher_id": "sitepe-p10ghost", "entry_key": "sitepe-p10ghost-none"}
        whys, _ = await tr.today_of(user, elsewhere, [ghost])
        out["4 a voucher truly gone stays 'cancel'"] = whys["sitepe-p10ghost"]
        far = (d - timedelta(days=800)).isoformat()
        whys, _ = await tr.today_of(user, {"date_from": far, "date_to": far, "site_ids": None}, [r])
        out["5 R-BUG-147 moved more than a year: not 'cancel'"] = (whys[r["voucher_id"]] in (None, "badli"), whys[r["voucher_id"]])
    else:
        out["3 voucher outside the batch's period"] = "no in-Tally voucher in ST7301 to try"
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
