"""Salary pocket 3 checklist (ST7301 only, through the button's door and a direct ST7301-only call of the night's maker; the cron door is
never called). Missing count, make only the missing ones, twice = no double, joined-after-month skipped, night gates, morning-mail line."""
import asyncio
import sys
import uuid
from datetime import date

import probe

db = probe.db
bad = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
key = lambda: "sp3-" + uuid.uuid4().hex[:12]


def expect(label, ok, *info):
    print(("PASS " if ok else "FAIL ") + label, *info)
    if not ok:
        bad.append((label, info))


site = db.salary_slips.find_one({"company_id": cid, "site_costs.0": {"$exists": True}}, {"_id": 0, "site_costs": 1}, sort=[("month", -1)])["site_costs"][0]["site_id"]
for name, joined in (("TEST P3 joined Nov", "2026-11-10"), ("TEST P3 new Dec", None)):
    body = {"name": f"{name} {uuid.uuid4().hex[:5]}", "salary_type": "monthly", "base_salary": 12000, "designation": "Helper",
            "site_allocations": [{"site_id": site, "allocation_pct": 100, "effective_from": "2026-01-01"}], **({"joining_date": joined} if joined else {})}
    probe.post("ST7301", "/api/salary-v2/staff", body, key=key())

from datetime import datetime, timezone
started = datetime.now(timezone.utc).isoformat()   # older auto slips may since be checked or cancelled ("Haazri badli"): judge only this run's
before = probe.get("ST7301", "/api/salary-v2/auto/missing?month=2026-11").json()
names = " ".join(before["names"])
print("missing Nov", before["missing"])
r = probe.post("ST7301", "/api/salary-v2/auto/make", {"month": "2026-11"}, key=key())
made = r.json()
print("make", r.status_code, made.get("message"), made.get("failed")[:3])
expect("button made the missing ones", r.status_code == 200 and made["made"] + len(made["failed"]) == min(before["missing"], 100), made.get("made"), len(made.get("failed", [])))
after = probe.get("ST7301", "/api/salary-v2/auto/missing?month=2026-11").json()
expect("banner count after = only the ones that could not be made", after["missing"] == len(made["failed"]) + made.get("left", 0), after["missing"])
again = probe.post("ST7301", "/api/salary-v2/auto/make", {"month": "2026-11"}, key=key()).json()
expect("pressing twice makes no second slip", again.get("made") == 0, again.get("message"))
dupes = list(db.salary_slips.aggregate([{"$match": {"company_id": cid, "month": "2026-11", "cancelled": {"$ne": True}}},
                                        {"$group": {"_id": "$staff_id", "n": {"$sum": 1}}}, {"$match": {"n": {"$gt": 1}}}]))
expect("no staff has two live Nov slips", not dupes, dupes[:3])
auto = list(db.salary_slips.find({"company_id": cid, "auto_month": "2026-11", "created_at": {"$gte": started}}, {"_id": 0, "checked_status": 1, "staff_name": 1}))
expect("new slips unchecked and marked", len(auto) >= made["made"] and all(s["checked_status"] == "unchecked" for s in auto), len(auto))
joined_nov = db.salary_slips.count_documents({"company_id": cid, "month": "2026-11", "staff_name": {"$regex": "^TEST P3 joined Nov"}})
new_dec = db.salary_slips.count_documents({"company_id": cid, "month": "2026-11", "staff_name": {"$regex": "^TEST P3 new Dec"}})
expect("joined in Nov gets Nov; made in Dec does not", joined_nov >= 1 and new_dec == 0, joined_nov, new_dec)
r = probe.post("ST7301", "/api/salary-v2/auto/make", {"month": "2026-12"}, key=key())
expect("current month refused", r.status_code == 400, r.status_code)
expect("index present", "salary_auto_month_once" in db.salary_slips.index_information())


async def night_checks():
    import salary_auto
    z1 = await salary_auto.run_night("test", date(2026, 12, 2))     # not the 1st: returns before any read or write
    z2 = await salary_auto.run_night("test", date(2027, 1, 1))      # Dec 2026 is before the first night month: same
    expect("night gates (not 1st / before Jan 2027)", z1 == 0 and z2 == 0, z1, z2)
    probe.db.salary_auto_runs.update_one({"_id": f"{cid}:2099-01"}, {"$set": {"company_id": cid, "month": "2099-01", "day": "2099-02-01", "made": 23, "failed": []}}, upsert=True)
    lines = await salary_auto.mail_lines(cid, date(2099, 2, 1))
    expect("morning mail line", lines == [("Jan ki 23 slips bani (Salary Slips me, Checking ke liye unchecked).", False)], lines)
    expect("no line on other days", await salary_auto.mail_lines(cid, date(2099, 2, 2)) == [])
    one = {**salary_auto.SYSTEM, "company_id": cid}
    body = {"name": f"TEST P3 system {uuid.uuid4().hex[:5]}", "joining_date": "2026-10-05"}
    probe.post("ST7301", "/api/salary-v2/staff", {**body, "salary_type": "monthly", "base_salary": 9000,
               "site_allocations": [{"site_id": site, "allocation_pct": 100, "effective_from": "2026-01-01"}]}, key=key())
    res = await salary_auto.make_missing(one, "2026-10", {"name": body["name"]})
    slip = probe.db.salary_slips.find_one({"company_id": cid, "staff_name": body["name"], "month": "2026-10"}, {"_id": 0, "created_by": 1, "net_salary": 1})
    expect("night maker (system) works for one company", res["made"] == 1 and slip and slip["created_by"] == "system" and slip["net_salary"] == 9000, res, slip)

sys.path.insert(0, "/app/backend")
asyncio.run(night_checks())
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
