"""Plan 9 Dec pocket 8: CA correction rules. No old-rule exemption; a sent voucher is compared by its Tally ledger names and amounts;
a cancelled receipt comes in Sudhaar (never as a second voucher); 'Khud theek kiya' replaces the sent snapshot. ST7301 test data:
one test receipt (made, checked, cancelled) and two simulated register rows (released at the end, nothing deleted)."""
import asyncio
import os
import sys
import time
import uuid

sys.path.insert(0, "/app/backend/tests/loadtest")
sys.path.insert(0, "/app/backend")
os.chdir("/app/backend")
import fixture  # noqa: E402

db = fixture.mongo()
import httpx  # noqa: E402
import maker_peek  # noqa: E402
from auth import create_access_token  # noqa: E402
from ca_book import tally_register as tr  # noqa: E402
from server import app  # noqa: E402

DAY, START, END = "2026-12-09", "2026-12-01", "2026-12-31"


def token(phone):
    cid = db.companies.find_one({"code": "ST7301"})["id"]
    u = db.users.find_one({"company_id": cid, "phone": phone})
    return cid, u, {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": cid, "pv": u.get("pin_version", 0)})}


def key():
    return {"Idempotency-Key": str(uuid.uuid4())}


def simulate(m, v, cid, sent=None):
    """As if this voucher was imported in Tally (a test register row)."""
    row = tr.entry_row(m, {**v, "guid": v["id"], "rev": 1}, {"id": "p8-sim", "number": 0}, tr.now())
    row.update(state="in_tally", **({"sent": {**row["sent"], "entries": sent}} if sent else {}))
    db.ca_tally_register.update_one({"company_id": cid, "voucher_id": row["voucher_id"]}, {"$set": row}, upsert=True)
    return row["voucher_id"]


def reg(cid, vid):
    return db.ca_tally_register.find_one({"company_id": cid, "voucher_id": vid}, {"_id": 0})


async def view():
    m = await maker_peek.maker(start=START, end=END)
    return m, await tr.mark(m)


async def main():
    out = {}
    cid, owner_doc, owner = token("9111107301")
    _, _, checker = token("9111107303")
    site = db.sites.find_one({"company_id": cid, "status": {"$ne": "inactive"}}, {"id": 1})["id"]
    bank = db.bank_accounts.find_one({"company_id": cid, "status": "active"}, {"id": 1})["id"]
    ref = f"P8-{uuid.uuid4().hex[:6]}"
    body = {"receipt_date": DAY, "site_id": site, "gross_amount": 20000, "tds_deduction": 400, "gst_deduction": 0, "retention_deduction": 1000,
            "other_deduction": 500, "seigniorage_fee": 500, "net_amount": 18100, "payment_mode": "neft", "cheque_no": ref, "bank_account_id": bank,
            "remarks": "Pocket 8 Sudhaar test"}
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t", timeout=60) as c:
        r = await c.post("/api/govt-receipts", json=body, headers={**owner, **key()})
        rec = r.json()["receipt"]
        await c.post(f"/api/checking/govt_receipts/{rec['id']}/open", json={"page_session_id": "p8"}, headers=checker)
        time.sleep(31)
        await c.post(f"/api/checking/govt_receipts/{rec['id']}/verify", json={"checked_status": "checked", "checkbox_confirmed": True}, headers={**checker, **key()})
        m, _ = await view()
        out["1 no old-rule exemption in vouchers"] = not any("legacy_fp" in v for v in m.vouchers)
        vid = f"sitepe-{cid}-govt-{rec['id']}"
        v = next(x for x in m.vouchers if x["id"] == vid)
        sim1 = simulate(m, v, cid)
        held = next(x for x in m.vouchers if x["head"] == "govt" and any(m.ledgers[k]["name"] == "Security Deposit / Retention with Department" for k, _ in x["pairs"]) and x["id"] != vid)
        stale = [["Retention with Department" if n == "Security Deposit / Retention with Department" else n, x] for n, x in tr.sent_of(m, held)["entries"]]
        sim2 = simulate(m, held, cid, stale)
        m, page = await view()
        st = {x["id"]: x["tally_state"] for x in m.vouchers}
        out["2 sent + unchanged = in Tally; ledger renamed since = Sudhaar"] = (st.get(vid), st.get(held["id"]), next((f["why"] for f in page["corrections"] if f["voucher_id"] == sim2), None))
        rk = next(k for k, _ in v["pairs"] if m.ledgers[k]["name"].startswith("Royalty"))
        m.ledgers[rk]["name"] = "Royalty (CA ne naya naam diya)"
        out["3 a mapping change in memory = not same"] = tr.same(m, reg(cid, sim1), next(x for x in m.vouchers if x["id"] == vid))
        z = await c.post(f"/api/govt-receipts/{rec['id']}/reverse", json={"date": DAY, "reason": "P8 test cancel", "reference": ref + "-c"}, headers={**owner, **key()})
        m, page = await view()
        fix = next((f for f in page["corrections"] if f["voucher_id"] == sim1), None)
        mirror = db.govt_receipts.find_one({"company_id": cid, "source_receipt_id": rec["id"], "record_type": "receipt_reversal"}, {"id": 1})
        out["4 cancelled after sent: Sudhaar 'cancel', no voucher for it or its mirror, history says so"] = (
            z.status_code, fix and fix["why"], any(x["entry_id"] in (rec["id"], mirror["id"]) for x in m.vouchers), tr.standing(reg(cid, sim1), None))
        actor = {"id": owner_doc["id"], "name": owner_doc.get("name") or "Owner", "company_id": cid}
        await tr.correct(m, sim1, "reverse", actor)
        m, page = await view()
        _, kind, entries, _ = tr.reversal_of(m, reg(cid, sim1))
        sent = reg(cid, sim1)["sent"]["entries"]
        out["5 ulta = exact opposite of what was sent"] = (kind, sorted(map(tuple, entries)) == sorted((n, -x) for n, x in sent), page["queued"] >= 1)
        await tr.correct(m, sim1, "undo", actor)
        m, _ = await view()
        await tr.correct(m, sim1, "manual", actor)
        await tr.correct(m, sim2, "manual", actor)
        m, page = await view()
        _, _, entries2, _ = tr.reversal_of(m, reg(cid, sim2))
        now2 = tr.sent_of(m, next(x for x in m.vouchers if x["id"] == held["id"]))["entries"]
        listed = {f["voucher_id"] for f in page["corrections"]}
        out["6 khud theek kiya: off the list; the next ulta uses the new snapshot"] = (sim1 in listed, sim2 in listed, sorted(map(tuple, entries2)) == sorted((n, -x) for n, x in now2),
                                                                                       reg(cid, sim2)["manual_sent_before"]["entries"] == stale)
        db.ca_tally_register.update_many({"company_id": cid, "voucher_id": {"$in": [sim1, sim2]}}, {"$set": {"state": "released", "updated_at": tr.now(), "note": "pocket 8 test row"}})
    return out


if __name__ == "__main__":
    for k, v in asyncio.run(main()).items():
        print(k, v)
