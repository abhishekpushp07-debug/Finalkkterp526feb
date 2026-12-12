"""Plan 12 Dec, pocket A3/A4 checklist (ST7301 only, through the same maker the night and the button use, scoped to TEST staff; the cron door
and run_night are never called). Saved monthly advance recovery on automatic slips (capped at what is pending at month end, later advances
untouched), cancel gives it back, Make again takes it again, no amount = nothing; joining date saved on create / edit; banner count."""
import asyncio
import sys
import uuid

import probe

db = probe.db
bad = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
key = lambda: "a3-" + uuid.uuid4().hex[:12]  # noqa: E731
MONTH = "2026-09"


def expect(label, ok, *info):
    print(("PASS " if ok else "FAIL ") + label, *info)
    if not ok:
        bad.append((label, info))


def post(path, body, method="POST"):
    return probe.post("ST7301", path, body, key=key(), method=method)


site = db.salary_slips.find_one({"company_id": cid, "site_costs.0": {"$exists": True}, "staff_name": {"$regex": "^TEST "}},
                                {"_id": 0, "site_costs": 1}, sort=[("month", -1)])["site_costs"][0]["site_id"]
bank = db.bank_accounts.find_one({"company_id": cid, "status": "active"}, {"id": 1})["id"]


def new_staff(tag, **extra):
    r = post("/api/salary-v2/staff", {"name": f"TEST A3 {tag} " + uuid.uuid4().hex[:5], "salary_type": "monthly", "base_salary": 30000,
                                      "designation": "Helper", "site_allocations": [{"site_id": site, "allocation_pct": 100, "effective_from": "2026-01-01"}],
                                      **extra})
    return r.json()["staff"]


def advance(staff, day, amount):
    r = post("/api/staff-advances", {"advance_date": day, "staff_party_id": staff["masters_party_id"], "site_id": site, "amount": amount,
                                     "is_cash": False, "bank_account_id": bank, "purpose": "TEST A3 advance"})
    expect(f"advance {day} saved", r.status_code == 200, r.status_code, r.text[:160])
    return db.staff_advances.find_one({"company_id": cid, "staff_party_id": staff["masters_party_id"], "advance_date": day}, {"_id": 0})


def rec(slip):
    return sum(r["amount"] for r in slip["deductions"] if r.get("code") == "advance_recovery")


async def make(staff_id):
    import salary_auto
    from business_commands.service import system_save
    from deps import raw_db

    async def one(user, month, sid):
        return await salary_auto.make_missing(user, month, {"id": sid})
    return await system_save(raw_db, {**salary_auto.SYSTEM, "company_id": cid}, "/api/salary-v2/auto/make", key(), one, month=MONTH, sid=staff_id)


async def main():
    staff = new_staff("rec", joining_date="2026-08-01", advance_recovery_monthly=2000)
    saved = db.salary_staff.find_one({"id": staff["id"]}, {"_id": 0, "joining_date": 1, "advance_recovery_monthly": 1})
    expect("joining date + monthly recovery saved", saved == {"joining_date": "2026-08-01", "advance_recovery_monthly": 2000.0}, saved)
    a1, a2 = advance(staff, "2026-09-10", 1500), advance(staff, "2026-10-05", 5000)
    made = await make(staff["id"])
    slip = db.salary_slips.find_one({"company_id": cid, "staff_id": staff["id"], "month": MONTH}, {"_id": 0})
    expect("auto slip cuts only what is pending at month end (1500 of 2000)", made["made"] == 1 and rec(slip) == 1500 and
           slip["advance_recovery_amount"] == 1500 and slip["net_salary"] == 28500, made, rec(slip), slip.get("net_salary"))
    left = {a["id"]: a["remaining_amount"] for a in db.staff_advances.find({"id": {"$in": [a1["id"], a2["id"]]}}, {"_id": 0, "id": 1, "remaining_amount": 1})}
    expect("Sep advance recovered, Oct advance untouched", left == {a1["id"]: 0, a2["id"]: 5000}, left)
    r = post(f"/api/salary-v2/slips/{slip['id']}/cancel", {"reason": "TEST A3 cancel"})
    after = db.salary_slips.find_one({"id": slip["id"]}, {"_id": 0})
    back = db.staff_advances.find_one({"id": a1["id"]}, {"_id": 0, "remaining_amount": 1})["remaining_amount"]
    rev = db.staff_advance_settlements.count_documents({"company_id": cid, "advance_id": a1["id"], "settlement_type": "salary_recovery_reversal"})
    expect("cancel gives the recovery back (dated reversal, slip kept as cancelled)", r.status_code == 200 and after.get("cancelled") and
           back == 1500 and rev == 1 and after["advance_recovery_amount"] == 0, r.status_code, r.text[:160], back, rev)
    r = post(f"/api/salary-v2/slips/{slip['id']}/make-again", {"reason": "TEST A3 make again"})
    again = (r.json() or {}).get("slip") or {}
    expect("Make again recovers it again", r.status_code == 200 and rec(again) == 1500, r.status_code, rec(again))
    rows = list(db.staff_advance_settlements.find({"company_id": cid, "advance_id": a1["id"]}, {"_id": 0, "settlement_type": 1, "settlement_date": 1,
                                                                                               "amount": 1, "salary_slip_id": 1}))
    gave_back = max(x["settlement_date"] for x in rows if x["settlement_type"] == "salary_recovery_reversal")
    new_day = next((x["settlement_date"] for x in rows if x.get("salary_slip_id") == again.get("id") and x["settlement_type"] == "salary_recovery"), None)
    month_end = sum(x["amount"] for x in rows if x["settlement_type"] == "salary_recovery" and x["settlement_date"] <= "2026-09-30")
    expect("R-BUG-355: the new recovery is dated when the old one was given back, so September shows one recovery",
           new_day == gave_back and gave_back > "2026-09-30" and month_end == 1500, new_day, gave_back, month_end, rows)
    plain = new_staff("plain", joining_date="2026-08-01")
    advance(plain, "2026-09-12", 4000)
    await make(plain["id"])
    p = db.salary_slips.find_one({"company_id": cid, "staff_id": plain["id"], "month": MONTH}, {"_id": 0})
    expect("no saved amount = nothing recovered", p and rec(p) == 0 and p["net_salary"] == 30000, p and rec(p))
    r = post(f"/api/salary-v2/staff/{plain['id']}", {"joining_date": "2026-09-01", "advance_recovery_monthly": 750.555}, method="PUT")
    upd = db.salary_staff.find_one({"id": plain["id"]}, {"_id": 0, "joining_date": 1, "advance_recovery_monthly": 1})
    expect("edit saves joining date and paise-rounded recovery", r.status_code == 200 and upd == {"joining_date": "2026-09-01", "advance_recovery_monthly": 750.56}, upd)
    r = post(f"/api/salary-v2/staff/{plain['id']}", {"joining_date": "12/09/2026"}, method="PUT")
    expect("bad joining date refused", r.status_code == 422, r.status_code)
    banner = probe.get("ST7301", "/api/salary-v2/auto/missing").json()
    expect("banner tells staff without joining date", isinstance(banner.get("no_joining"), int) and banner["no_joining"] >= 1, banner.get("no_joining"),
           banner.get("no_joining_names"))


asyncio.run(main())
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
