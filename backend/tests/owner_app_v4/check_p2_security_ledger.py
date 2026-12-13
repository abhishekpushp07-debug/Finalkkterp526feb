"""Roadmap sweep R-BUG-150 (ST7301): a Govt receipt's held money marked Security Deposit goes to 'Security Deposit with Department' in the CA's
Tally file; an unmarked one stays on the old ledger. Two TEST receipts of ₹100 (₹10 held) are made."""
import asyncio
import sys
import uuid

import probe

sys.path.insert(0, "/app/backend")
db = probe.db
cid = db.companies.find_one({"code": "ST7301"})["id"]
BAD = []
DAY = "2026-12-12"


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


bank = next(b for b in db.bank_accounts.find({"company_id": cid}, {"_id": 0, "id": 1, "status": 1}) if (b.get("status") or "active") == "active")
site = db.sites.find_one({"company_id": cid, "status": {"$ne": "inactive"}, "name": "S1 Site"}, {"_id": 0, "id": 1})
made = {}
for kind in ("security", None):
    body = {"receipt_date": DAY, "site_id": site["id"], "ra_bill_no": f"TEST R150 {kind or 'retention'}", "gross_amount": 100, "tds_deduction": 0,
            "gst_deduction": 0, "retention_deduction": 10, "other_deduction": 0, "net_amount": 90, "payment_mode": "neft",
            "cheque_no": "R150" + uuid.uuid4().hex[:8], "bank_account_id": bank["id"], "remarks": "TEST R-BUG-150", "retention_kind": kind}
    r = probe.post("ST7301", "/api/govt-receipts", body, key="r150" + uuid.uuid4().hex)
    print(kind, r.status_code, r.text[:160])
    ok(r.status_code == 200, f"receipt saved ({kind or 'retention'})")
    made[kind] = r.json()["receipt"]["id"]
    ok(db.govt_receipts.find_one({"id": made[kind]}, {"_id": 0, "retention_kind": 1}).get("retention_kind") == kind, f"kind stored ({kind})")
bad = probe.post("ST7301", "/api/govt-receipts", {**body, "retention_kind": "other"}, key="r150" + uuid.uuid4().hex)
ok(bad.status_code == 422, f"an unknown kind is refused ({bad.status_code})")


async def main():
    from ca_book import tally_settings as ts
    from ca_book.tally import Maker
    owner = db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0})
    real = ts.load

    async def every_section(company):   # ST7301 keeps Govt receipts 'by hand'; read with every section on (nothing saved)
        got = await real(company)
        return {**got, "sections": {key: True for key, _ in ts.SECTIONS}}
    ts.load = every_section
    try:
        m = await Maker(owner, DAY, DAY).load()
    finally:
        ts.load = real
    by = {v["entry_id"]: v for v in m.vouchers}
    sec, ret = by.get(made["security"]), by.get(made[None])
    print("security voucher", sec and sec["pairs"]); print("retention voucher", ret and ret["pairs"])
    ok(sec and ("security_receivable", 10) in [(k, v) for k, v in sec["pairs"]], "Security Deposit receipt: ₹10 to its own ledger")
    ok(sec and m.ledgers["security_receivable"]["name"] == "Security Deposit with Department", "ledger name 'Security Deposit with Department'")
    ok(ret and ("retention_receivable", 10) in [(k, v) for k, v in ret["pairs"]], "plain receipt: ₹10 on the old retention ledger")
    print("BAD", len(BAD), BAD)


asyncio.run(main())
sys.exit(1 if BAD else 0)
