"""Phase 2 owner rule (plan 12 Dec): a bill's Individual TDS deposit is never dated after today, and is cancelled with a reason (never deleted):
then it counts nowhere, leaves Checking, cannot be edited, and is not a Tally voucher any more. ST7301 only, one TEST deposit of Rs 1."""
import asyncio
import sys
import uuid

import probe

sys.path.insert(0, "/app/backend/tests/loadtest")
db = probe.db
bad = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
BILL = "807d2c29-b5c3-41a4-83bd-fa9e59dba4c0"   # BILL00126/2026-27, checked, Individual TDS 16 still to deposit
ROOT = f"/api/supplier-settlements/bills/{BILL}"
TODAY = "2026-12-12"


def expect(label, ok, *info):
    print(("PASS " if ok else "FAIL ") + label, *info)
    if not ok:
        bad.append((label, info))


def position():
    return probe.get("ST7301", f"{ROOT}/position").json()["position"]


bank = db.bank_accounts.find_one({"company_id": cid, "status": "active"}, {"id": 1})["id"]
body = lambda day, ref: {"effective_date": day, "amount": 1, "bank_account_id": bank, "reference": ref, "reason": "TEST phase2 TDS deposit"}  # noqa: E731
count0 = db.bill_withholding_remittances.count_documents({"company_id": cid, "bill_id": BILL})
ahead = probe.post("ST7301", f"{ROOT}/withholding-remittances", body("2026-12-13", "TEST-P2-AHEAD"))
expect("tomorrow refused, nothing written", ahead.status_code == 400 and "aaj ke baad" in ahead.text
       and db.bill_withholding_remittances.count_documents({"company_id": cid, "bill_id": BILL}) == count0, ahead.status_code, ahead.text[:160])
before = position()
ref = "TEST-P2-" + uuid.uuid4().hex[:8]
made = probe.post("ST7301", f"{ROOT}/withholding-remittances", body(TODAY, ref))
rid = (made.json().get("remittance") or {}).get("id")
expect("today's deposit saved, goes to Checking", made.status_code == 200 and position()["withholding_remitted"] == round(before["withholding_remitted"] + 1, 2),
       made.status_code, made.text[:160])
moved = probe.post("ST7301", f"{ROOT}/withholding-remittances/{rid}", body("2027-01-05", ref), method="PUT")
expect("edit to a later date refused", moved.status_code == 400, moved.status_code, moved.text[:160])
waiting = lambda: [e["id"] for e in probe.get("ST7301", "/api/checking/pending?module=bill_withholding_remittances&limit=200").json().get("entries") or []]  # noqa: E731
expect("waiting in Checking before cancel", rid in waiting())
short = probe.post("ST7301", f"{ROOT}/withholding-remittances/{rid}/cancel", {"reason": "abc"})
expect("cancel needs a reason", short.status_code == 422, short.status_code)
gone = probe.post("ST7301", f"{ROOT}/withholding-remittances/{rid}/cancel", {"reason": "TEST phase2 galat deposit"})
doc = db.bill_withholding_remittances.find_one({"id": rid}, {"_id": 0, "status": 1, "checked_status": 1, "cancel_reason": 1, "amount": 1})
expect("cancelled with reason, kept (not deleted), counts nowhere", gone.status_code == 200 and doc == {"status": "cancelled", "checked_status": "rejected",
       "cancel_reason": "TEST phase2 galat deposit", "amount": 1.0} and position()["withholding_remitted"] == before["withholding_remitted"], gone.text[:200], doc)
expect("left Checking", rid not in waiting())
expect("cancel again = 409", probe.post("ST7301", f"{ROOT}/withholding-remittances/{rid}/cancel", {"reason": "TEST phase2 again"}).status_code == 409)
expect("edit of a cancelled deposit = 409", probe.post("ST7301", f"{ROOT}/withholding-remittances/{rid}", body(TODAY, ref), method="PUT").status_code == 409)
history = db.audit_logs.count_documents({"company_id": cid, "entity_id": rid, "action": "cancel"})
expect("history line for the cancel", history == 1, history)


async def tally():
    import maker_peek
    m = await maker_peek.maker(start=TODAY, end=TODAY)
    return [v["id"] for v in m.vouchers if v["entry_id"] == rid]
expect("no Tally voucher for the cancelled deposit", asyncio.run(tally()) == [])
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
