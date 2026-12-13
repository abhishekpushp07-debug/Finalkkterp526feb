"""Salary Phase 2 B1 (ST7301 TEST staff only): Daily slips from haazri. Payroll Run / Missing slips make the slip from (P + ½ Aadha) x rate,
no haazri = no slip ("haazri missing"), changed haazri shows "haazri badli" and one tap makes it again, days are not typed on a haazri slip,
and once the slip has a payment that month's haazri is closed. Nothing is deleted (cancel keeps history)."""
import sys
import uuid

import httpx

import probe

db = probe.db
BAD = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
MONTH = "2026-10"
key = lambda: "hz-" + uuid.uuid4().hex[:12]


def ok(cond, label, *info):
    print("PASS" if cond else "FAIL", label, *info)
    cond or BAD.append(label)


def post(path, body):
    return probe.post("ST7301", path, body, key=key())


def mark(staff_id, day, value):
    return httpx.put(probe.BASE + f"/api/salary-v2/haazri/{staff_id}/{MONTH}/{day}", headers=probe.headers("ST7301"), json={"mark": value}, timeout=60)


def slips_of(staff_id):
    return probe.get("ST7301", f"/api/salary-v2/slips?staff_id={staff_id}&month={MONTH}").json()["slips"]


site = db.sites.find_one({"company_id": cid, "name": "S1 Site"}, {"_id": 0, "id": 1})["id"]
tag = uuid.uuid4().hex[:5]


def new_daily(name, rate):
    r = post("/api/salary-v2/staff", {"name": f"TEST HZ {name} {tag}", "designation": "Helper", "salary_type": "daily", "base_salary": rate,
                                      "joining_date": "2026-01-01", "site_allocations": [{"site_id": site, "allocation_pct": 100}]})
    return r.json()["staff"]


d1, d2 = new_daily("Marked", 600), new_daily("Nomark", 400)
for day, value in ((1, "P"), (2, "P"), (3, "P"), (4, "H"), (5, "A")):
    mark(d1["id"], day, value)
miss = probe.get("ST7301", f"/api/salary-v2/auto/missing?month={MONTH}").json()
ok(d2["name"] in miss.get("no_haazri_names", []) and d1["name"] not in miss.get("no_haazri_names", []), "banner: haazri missing names only the unmarked Daily staff",
   miss.get("no_haazri"))
r = post("/api/salary-v2/payroll/run", {"month": MONTH, "staff_ids": [d1["id"], d2["id"]]})
run = r.json()
ok(r.status_code == 200 and run.get("created") == 1 and run.get("haazri_missing") == [d2["name"]] and "haazri missing" in run["message"],
   "Payroll Run: 1 slip, the unmarked one is told 'haazri missing'", r.status_code, run.get("message"))
ok(not slips_of(d2["id"]), "no haazri = no slip")
slip = slips_of(d1["id"])[0]
basic = slip["earnings"][0]
ok(basic["days"] == 3.5 and basic["amount"] == 2100 and slip["net_salary"] == 2100 and slip["haazri"] == {"p": 3, "a": 1, "h": 1, "days": 3.5},
   "slip = (3 P + ½ × 1 Aadha) × 600 = 2100", basic)
ok(basic["working"].startswith("Haazri 3 P + 1 Aadha"), "working on the slip names the haazri", basic["working"])
ok("haazri_changed" not in slip, "same haazri: no 'haazri badli'")
r = post(f"/api/salary-v2/slips/{slip['id']}/haazri-again", {})
ok(r.status_code == 409, "haazri not changed: Make again from haazri refused", r.status_code)
mark(d1["id"], 6, "P")
now = slips_of(d1["id"])[0]
ok(now.get("haazri_changed", {}).get("days") == 4.5 and now["net_salary"] == 2100, "haazri changed: slip shows 'haazri badli', amount not changed by itself",
   now.get("haazri_changed"))
r = post(f"/api/salary-v2/slips/{slip['id']}/edit", {"days": 4.5, "reason": "TEST typed days"})
ok(r.status_code == 409 and "Haazri" in r.text, "days are not typed on a haazri slip", r.status_code)
r = post(f"/api/salary-v2/slips/{slip['id']}/haazri-again", {})
made = r.json().get("slip") or {}
old = db.salary_slips.find_one({"id": slip["id"]}, {"_id": 0, "cancelled": 1, "cancel_reason": 1})
ok(r.status_code == 200 and made["earnings"][0]["amount"] == 2700 and made["haazri"]["days"] == 4.5 and made.get("made_again_from") == slip["id"]
   and made["checked_status"] == "unchecked", "one tap: made again from today's haazri (4.5 × 600 = 2700), to Checking", r.status_code, r.text[:160])
ok(old.get("cancelled") is True and old.get("cancel_reason") == "Haazri badli", "the old slip stays in history as cancelled")
live = [s for s in slips_of(d1["id"]) if not s.get("cancelled")]
ok(len(live) == 1 and "haazri_changed" not in live[0], "one live slip, no 'haazri badli' on it")
bank = next(b for b in probe.get("ST7301", "/api/bank-accounts?limit=100").json()["accounts"] if b.get("status", "active") == "active")
r = post("/api/salary-v2/payments", {"slip_id": made["id"], "amount": 100, "payment_date": "2026-12-12", "payment_mode": "bank", "bank_account_id": bank["id"]})
ok(r.status_code == 200, "TEST payment of 100 on the new slip", r.status_code, r.text[:160])
r = mark(d1["id"], 7, "P")
ok(r.status_code == 409 and "band" in r.text, "paid slip: that month's haazri is closed", r.status_code)
grid = probe.get("ST7301", f"/api/salary-v2/haazri?month={MONTH}").json()
row = next(s for s in grid["staff"] if s["id"] == d1["id"])
ok(row["locked"] is True and row["slip"]["id"] == made["id"], "grid shows the month locked")
other = probe.get("ST7301", f"/api/salary-v2/haazri?month=2026-09").json()
ok(not next(s for s in other["staff"] if s["id"] == d1["id"])["locked"], "another month of the same staff stays open")
r = post("/api/salary-v2/payroll/run", {"month": "2026-09", "staff_ids": [d1["id"]]})
ok(r.status_code == 200 and r.json()["created"] == 0 and r.json()["haazri_missing"] == [d1["name"]], "a month with no haazri: no slip for him")

# "Abhi banaiye" (Missing slips) of the month before: the Daily staff with haazri gets his slip from it, the unmarked ones none.
httpx.put(probe.BASE + f"/api/salary-v2/haazri/{d1['id']}/2026-11/2", headers=probe.headers("ST7301"), json={"mark": "P"}, timeout=60)
r = post("/api/salary-v2/auto/make", {"month": "2026-11"})
res = r.json()
got = probe.get("ST7301", f"/api/salary-v2/slips?staff_id={d1['id']}&month=2026-11").json()["slips"]
ok(r.status_code == 200 and d2["name"] in res.get("no_haazri", []) and "haazri missing" in res.get("message", ""), "Missing slips: tells who has haazri missing",
   r.status_code, res.get("message"))
ok(len(got) == 1 and got[0]["earnings"][0]["days"] == 1 and got[0]["net_salary"] == 600 and got[0].get("auto_month") == "2026-11",
   "Missing slips: the Daily slip is made from haazri (1 din × 600)", got[:1] and got[0]["earnings"][0])
ok(not probe.get("ST7301", f"/api/salary-v2/slips?staff_id={d2['id']}&month=2026-11").json()["slips"], "Missing slips: no haazri, no slip")
after = probe.get("ST7301", "/api/salary-v2/auto/missing?month=2026-11").json()
ok(after["missing"] == 0 and d2["name"] in after["no_haazri_names"], "banner after: nothing left to make, haazri missing still named", after["missing"], after["no_haazri"])
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
