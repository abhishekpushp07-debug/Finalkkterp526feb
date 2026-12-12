"""Plan 12 Dec, pocket A1/A2 checklist (ST7301 only; the cron door and run_night are never called). A1: the night's company-save door,
two Payroll Run clicks and the same door replayed, all at once for one TEST staff member = one slip, a bumped revision, a journalled command.
A2: a TDS slip paid by bank, reversed, then cancelled keeps both Salary TDS Journals in the CA / Tally list only when they went to the CA
(Phase 2, R-BUG-353: never sent = both gone, they net to nothing)."""
import asyncio
import hashlib
import sys
import uuid

import probe

sys.path.insert(0, "/app/backend/tests/loadtest")
db = probe.db
bad = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
key = lambda: "a1-" + uuid.uuid4().hex[:12]  # noqa: E731
MONTH = "2026-10"


def expect(label, ok, *info):
    print(("PASS " if ok else "FAIL ") + label, *info)
    if not ok:
        bad.append((label, info))


def post(path, body):
    return probe.post("ST7301", path, body, key=key())


site = db.salary_slips.find_one({"company_id": cid, "site_costs.0": {"$exists": True}, "staff_name": {"$regex": "^TEST "}},
                                {"_id": 0, "site_costs": 1}, sort=[("month", -1)])["site_costs"][0]["site_id"]
staff = post("/api/salary-v2/staff", {"name": "TEST A1 " + uuid.uuid4().hex[:6], "salary_type": "monthly", "base_salary": 30000,
                                      "designation": "Helper", "joining_date": "2026-10-01",
                                      "site_allocations": [{"site_id": site, "allocation_pct": 100, "effective_from": "2026-01-01"}]}).json()["staff"]
sid = staff["id"]


async def make_one(user, month, staff_id):
    import salary_auto
    return await salary_auto.make_missing(user, month, {"id": staff_id})


async def a1():
    import salary_auto
    from business_commands.service import system_save
    from deps import raw_db
    user, night_key = {**salary_auto.SYSTEM, "company_id": cid}, key()
    rev0 = (db.business_read_versions.find_one({"_id": cid}) or {}).get("revision", 0)
    loop = asyncio.get_running_loop()
    clicks = [loop.run_in_executor(None, post, "/api/salary-v2/payroll/run", {"month": MONTH, "staff_ids": [sid]}) for _ in range(2)]
    night = system_save(raw_db, user, "/api/salary-v2/auto/make", night_key, make_one, month=MONTH, staff_id=sid)
    out = await asyncio.gather(night, *clicks, return_exceptions=True)
    codes = [o.status_code if hasattr(o, "status_code") else type(o).__name__ for o in out[1:]]
    print("night", out[0] if isinstance(out[0], dict) else repr(out[0])[:200], "clicks", codes)
    live = db.salary_slips.count_documents({"company_id": cid, "staff_id": sid, "month": MONTH})
    expect("night door + 2 Payroll Run clicks at once = exactly one slip", live == 1, live)
    again = await system_save(raw_db, user, "/api/salary-v2/auto/make", night_key, make_one, month=MONTH, staff_id=sid)
    expect("same night key again = same answer, no new slip", again == out[0] and db.salary_slips.count_documents(
        {"company_id": cid, "staff_id": sid, "month": MONTH}) == 1, again)
    command = db.business_commands.find_one({"_id": hashlib.sha256(f"{cid}:system:POST:/api/salary-v2/auto/make:{night_key}".encode()).hexdigest()},
                                            {"_id": 0, "state": 1})
    expect("night door saved as a journalled company command", (command or {}).get("state") == "succeeded", command)
    rev1 = (db.business_read_versions.find_one({"_id": cid}) or {}).get("revision", 0)
    expect("dashboard revision moved", rev1 > rev0, rev0, rev1)
    expect("company lock released", not db.business_locks.find_one({"_id": cid}))


def cuts(m, slip_id):
    return sorted((v["date"], v["amount"]) for v in m.vouchers if v["entry_id"].startswith(f"tdscut-{slip_id}"))


async def a2():
    import maker_peek
    slip = db.salary_slips.find_one({"company_id": cid, "staff_id": sid, "month": MONTH}, {"_id": 0, "id": 1})
    r = post(f"/api/salary-v2/slips/{slip['id']}/edit", {"salary_tds": 700, "reason": "TEST A2 TDS"})
    expect("TDS put on the slip", r.status_code == 200, r.status_code, r.text[:160])
    bank = db.bank_accounts.find_one({"company_id": cid, "status": "active"}, {"id": 1})["id"]
    p = post("/api/salary-v2/payments", {"slip_id": slip["id"], "amount": 1000, "payment_date": "2026-11-05", "payment_mode": "bank",
                                         "bank_account_id": bank, "remarks": "TEST A2 pay"})
    pay = db.salary_payments.find_one({"company_id": cid, "slip_id": slip["id"], "payment_date": "2026-11-05"}, {"_id": 0, "id": 1})
    rv = post(f"/api/salary-v2/payments/{pay['id']}/reverse", {"reversal_date": "2026-11-06", "reason": "TEST A2 galat"})
    expect("paid and reversed", p.status_code == 200 and rv.status_code == 200, p.status_code, rv.status_code, rv.text[:160])
    before = cuts(await maker_peek.maker(), slip["id"])
    c = post(f"/api/salary-v2/slips/{slip['id']}/cancel", {"reason": "TEST A2 cancel"})
    after = cuts(await maker_peek.maker(), slip["id"])
    expect("before cancel: Journal + its reversal", len(before) == 2 and {d for d, _ in before} == {"2026-11-05", "2026-11-06"}, before)
    expect("after cancel, never sent to the CA: no Journal for it (R-BUG-353)", c.status_code == 200 and after == [], c.status_code, after)
    from ca_book.tally import sent_pairs
    out = [("2026-11-05", 1, 0, 700.0), ("2026-11-06", -1, 1, 700.0), ("2026-11-07", 1, 2, 700.0)]
    kept = sent_pairs(out, slip["id"], "", {f"tdscut-{slip['id']}": "2026-11-05T10:00"})
    expect("after cancel, sent to the CA: the sent Journal and its opposite stay, an unsent later one goes", kept == out[:2], kept)
    expect("nothing sent: nothing kept", sent_pairs(out, slip["id"], "", {}) == [])


async def main():
    await a1()
    await a2()


asyncio.run(main())
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
