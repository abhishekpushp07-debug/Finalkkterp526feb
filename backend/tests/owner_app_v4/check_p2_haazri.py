"""Salary Phase 2 B1 (ST7301): Daily staff haazri grid: P / A / Aadha marks, (P + ½ Aadha) × rate, history lines, no future day, no monthly staff,
view right sees, a person without the slip-making right cannot mark."""
import sys
import httpx

import probe

db = probe.db
BAD = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
H = "/api/salary-v2/haazri"
MONTH = "2026-12"


def ok(cond, label):
    print("PASS" if cond else "FAIL", label)
    cond or BAD.append(label)


def put(staff_id, day, mark, who=None, month=MONTH):
    return httpx.put(probe.BASE + f"{H}/{staff_id}/{month}/{day}", headers=probe.headers("ST7301", who), json={"mark": mark}, timeout=60)


site = db.sites.find_one({"company_id": cid, "name": "S1 Site"}, {"_id": 0, "id": 1})["id"]
name = "TEST Haazri Daily One"
staff = db.salary_staff.find_one({"company_id": cid, "name": name, "record_type": "staff_master"}, {"_id": 0, "id": 1})
if not staff:
    r = probe.post("ST7301", "/api/salary-v2/staff", {"name": name, "designation": "Helper", "salary_type": "daily", "base_salary": 500, "status": "active",
                                                     "joining_date": "2026-11-01", "site_allocations": [{"site_id": site, "allocation_pct": 100}]})
    ok(r.status_code == 200, f"TEST Daily staff made ({r.status_code})")
    staff = r.json()["staff"]
sid = staff["id"]
grid = probe.get("ST7301", f"{H}?month={MONTH}").json()
row = next((s for s in grid["staff"] if s["id"] == sid), None)
ok(row is not None and row["rate"] == 500 and grid["days"] == 31 and grid["today"] == 12, "grid lists the Daily staff with rate, 31 days, today = 12")
for day, mark in ((1, "P"), (2, "P"), (3, "H"), (4, "A"), (5, "P")):
    r = put(sid, day, mark)
    ok(r.status_code == 200 and r.json()["mark"] == mark, f"day {day} = {mark}")
last = put(sid, 5, "H").json()
ok(last["p"] == 2 and last["h"] == 2 and last["a"] == 1 and last["days"] == 3 and last["pay"] == 1500, f"(2 P + ½ × 2 Aadha) × 500 = 1500 ({last.get('pay')})")
same = put(sid, 5, "H").json()
ok(same["changed"] is False, "same mark again: nothing changes, no history line")
cleared = put(sid, 4, "").json()
ok(cleared["a"] == 0 and cleared["pay"] == 1500, "clearing a box")
ok(put(sid, 13, "P").status_code == 400, "a day after today is refused")
ok(put(sid, 32, "P").status_code == 422 and put(sid, 1, "X").status_code == 400, "day 32 / wrong mark refused")
monthly = db.salary_staff.find_one({"company_id": cid, "record_type": "staff_master", "salary_type": {"$ne": "daily"}, "status": "active"}, {"_id": 0, "id": 1})
ok(put(monthly["id"], 1, "P").status_code == 400, "a monthly staff member gets no haazri")
hist = probe.get("ST7301", f"{H}/{sid}/{MONTH}/history").json()["changes"]
print("history", hist[:3])
ok(len(hist) >= 7 and hist[0]["date"] == "2026-12-04" and hist[0]["from"] == "A" and hist[0]["to"] is None and hist[0]["by"], "history: newest first, who / from / to")
viewer = db.users.find_one({"company_id": cid, "phone": "9111107303"}, {"_id": 0, "id": 1})   # Step Checker: no Salary right
ok(put(sid, 6, "P", viewer["id"]).status_code == 403, "a person without the Salary slip right cannot mark")
again = probe.get("ST7301", f"{H}?month={MONTH}").json()
row = next(s for s in again["staff"] if s["id"] == sid)
ok(row["marks"] == {"1": "P", "2": "P", "3": "H", "5": "H"} and row["pay"] == 1500, "the grid reads back what was marked")
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
