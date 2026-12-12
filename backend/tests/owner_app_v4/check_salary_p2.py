"""Salary pocket 2 checklist (ST7301 TEST staff only): Edit slip (leave, bonus, penalty, named lines, reason, limits), Cancel, Make again,
and a daily-rate slip whose days set the amount. Writes only ST7301 test data; nothing is deleted (cancel keeps history)."""
import calendar
import sys
import uuid

import probe

db = probe.db
bad = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
key = lambda: "sp2-" + uuid.uuid4().hex[:12]
money = lambda v: round(float(v) + 1e-9, 2)


def expect(label, ok, *info):
    print(("PASS " if ok else "FAIL ") + label, *info)
    if not ok:
        bad.append((label, info))


def post(path, body):
    return probe.post("ST7301", path, body, key=key())


def slip_of(sid):
    return db.salary_slips.find_one({"id": sid}, {"_id": 0})


base_q = {"company_id": cid, "staff_name": {"$regex": "^TEST "}, "financial_contract_version": 2, "salary_type": "monthly",
          "advance_recovery_amount": 0, "is_locked": False, "cancelled": {"$ne": True}, "checked_status": {"$ne": "rejected"}}
site = db.salary_slips.find_one(base_q, {"_id": 0, "site_costs": 1}, sort=[("month", -1)])["site_costs"][0]["site_id"]


def new_staff(kind, rate):
    r = post("/api/salary-v2/staff", {"name": f"TEST P2 {kind} " + uuid.uuid4().hex[:6], "salary_type": kind, "base_salary": rate, "designation": "Helper",
                                      "site_allocations": [{"site_id": site, "allocation_pct": 100, "effective_from": "2026-01-01"}]})
    staff_id = r.json()["staff"]["id"]
    run = post("/api/salary-v2/payroll/run", {"month": "2026-11", "staff_ids": [staff_id]})
    return staff_id, (run.json().get("slips") or [{}])[0]


monthly_staff, slip = new_staff("monthly", 30000)
sid, days_in = slip["id"], calendar.monthrange(*map(int, slip["month"].split("-")))[1]
month_amount = next(r for r in slip["earnings"] if r["name"] == "Basic")["amount"]
body = {"absent_days": 2, "bonus": 1000, "penalty": 500, "reason": "TEST pocket 2 edit",
        "lines": [{"name": "Mobile allowance", "effect": "add", "amount": 300}, {"name": "Canteen", "effect": "cut", "amount": 200}]}
r = post(f"/api/salary-v2/slips/{sid}/edit", body)
after = slip_of(sid)
cut = money(month_amount / days_in * 2)
basic = next(x for x in after["earnings"] if x.get("code") == "basic")
expect("edit saved", r.status_code == 200, r.status_code, r.text[:160])
expect("leave cut = monthly / days x absent", basic["amount"] == money(month_amount - cut) and basic["leave_cut"] == cut, basic)
expect("working shown", "÷" in basic.get("working", ""), basic.get("working"))
expect("gross/net add up", after["gross"] == money(sum(x["amount"] for x in after["earnings"]))
       and after["net_salary"] == money(after["gross"] - after["total_deductions"]) and after["balance"] == after["net_salary"], after["gross"], after["net_salary"])
expect("back to Checking", after["checked_status"] == "unchecked" and after["revision"] == slip.get("revision", 1) + 1)
expect("site costs follow gross", money(sum(c["cost"] for c in after["site_costs"])) == after["gross"])
expect("history kept", db.audit_logs.count_documents({"entity_id": sid, "action": "update"}) >= 1)
r = post(f"/api/salary-v2/slips/{sid}/edit", {**body})
expect("same edit again -> nothing changed", r.status_code == 400, r.status_code, r.text[:120])
r = post(f"/api/salary-v2/slips/{sid}/edit", {"bonus": 10})
expect("reason required", r.status_code == 422, r.status_code)
r = post(f"/api/salary-v2/slips/{sid}/edit", {"lines": [{"name": "PF", "effect": "add", "amount": 5}], "reason": "TEST reserved"})
expect("reserved line name refused", r.status_code == 400, r.status_code, r.text[:120])
r = post(f"/api/salary-v2/slips/{sid}/edit", {"absent_days": 40, "reason": "TEST too many"})
expect("absent > month refused", r.status_code in (400, 422), r.status_code)

part = db.salary_slips.find_one({**base_q, "paid_amount": {"$gt": 0}, "payment_status": "partial"}, {"_id": 0})
if part:
    r = post(f"/api/salary-v2/slips/{part['id']}/edit", {"penalty": money(part["net_salary"]), "reason": "TEST below paid"})
    expect("partly paid: net below paid refused", r.status_code == 409 and slip_of(part["id"])["net_salary"] == part["net_salary"], r.status_code, r.text[:160])
    r = post(f"/api/salary-v2/slips/{part['id']}/cancel", {"reason": "TEST cancel paid"})
    expect("partly paid: cancel refused", r.status_code == 409, r.status_code, r.text[:120])
full = db.salary_slips.find_one({**base_q, "paid_amount": {"$gt": 0}, "payment_status": "paid", "net_salary": {"$gt": 0}}, {"_id": 0})
if full:
    r = post(f"/api/salary-v2/slips/{full['id']}/edit", {"bonus": 1, "reason": "TEST fully paid"})
    expect("fully paid: edit refused", r.status_code == 409 and "agle mahine" in r.text, r.status_code, r.text[:160])

r = post(f"/api/salary-v2/slips/{sid}/cancel", {"reason": "TEST pocket 2 cancel"})
c = slip_of(sid)
expect("cancel", r.status_code == 200 and c["cancelled"] and c["checked_status"] == "rejected", r.status_code, r.text[:120])
r = post(f"/api/salary-v2/slips/{sid}/edit", {"bonus": 5, "reason": "TEST after cancel"})
expect("cancelled: edit refused", r.status_code == 409, r.status_code)
r = probe.put("ST7301", f"/api/salary-v2/slips/{sid}", {"remarks": "x", "correction_reason": "TEST old door"})
expect("cancelled: old edit door refused", r.status_code == 409 and slip_of(sid)["checked_status"] == "rejected", r.status_code)
bank = next(b for b in probe.get("ST7301", "/api/bank-accounts?limit=100").json()["accounts"] if b.get("status", "active") == "active")
r = post("/api/salary-v2/payments", {"slip_id": sid, "amount": 1, "payment_date": "2026-12-11", "payment_mode": "bank", "bank_account_id": bank["id"]})
expect("cancelled: payment refused", r.status_code == 409, r.status_code, r.text[:100])
r = post("/api/salary-v2/payroll/run", {"month": slip["month"], "staff_ids": [slip["staff_id"]]})
expect("payroll run does not remake it", r.status_code == 200 and r.json().get("created") == 0, r.status_code, r.text[:120])
r = post(f"/api/salary-v2/slips/{sid}/make-again", {"reason": "TEST make again"})
made = (r.json() or {}).get("slip") or {}
expect("make again", r.status_code == 200 and made.get("checked_status") == "unchecked" and made.get("made_again_from") == sid, r.status_code, r.text[:160])
r = post(f"/api/salary-v2/slips/{sid}/make-again", {"reason": "TEST twice"})
expect("make again twice refused", r.status_code == 409, r.status_code)
expect("old slip still in history", slip_of(sid)["cancelled"] is True)

# Plan 12 Dec B1: a Daily slip comes from that month's haazri (no haazri = no slip); its days are changed in the haazri, not typed.
staff_id, daily = new_staff("daily", 800)
expect("daily: no haazri, no slip", not daily.get("id"), daily)
for day in range(1, 31):
    probe.put("ST7301", f"/api/salary-v2/haazri/{staff_id}/2026-11/{day}", {"mark": "P" if day <= 29 else "H"})
run = post("/api/salary-v2/payroll/run", {"month": "2026-11", "staff_ids": [staff_id]}).json()
daily = (run.get("slips") or [{}])[0]
b = (daily.get("earnings") or [{}])[0]
expect("daily slip = rate x haazri days", b.get("days") == 29.5 and b.get("amount") == 23600, run.get("message"), b)
r = post(f"/api/salary-v2/slips/{daily.get('id')}/edit", {"days": 25, "reason": "TEST daily days"})
expect("daily haazri slip: days not typed", r.status_code == 409, r.status_code, r.text[:120])
r = post(f"/api/salary-v2/slips/{daily.get('id')}/edit", {"month_amount": 1000, "reason": "TEST daily rate"})
b2 = next(x for x in slip_of(daily["id"])["earnings"] if x.get("code") == "basic")
expect("daily rate edit: haazri days x new rate", r.status_code == 200 and b2["amount"] == 29500 and slip_of(daily["id"])["net_salary"] == 29500, r.status_code, b2)
for done in (staff_id, monthly_staff):
    probe.put("ST7301", f"/api/salary-v2/staff/{done}", {"status": "inactive"})
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
