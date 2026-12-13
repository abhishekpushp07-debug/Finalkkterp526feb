"""Salary 12 Dec pockets (ST7301 TEST staff only): Make again keeps the old slip's Bonus / Penalty / named lines (a Staff Master option line is
made fresh, never twice); the new slip and every edit wait in Checking; the slip PDF of a haazri slip shows Present / Half / Absent / Not marked /
Paid days; Salary Slips can list only the slips the system made by itself. Nothing is deleted (cancel keeps history)."""
import sys
import io
import time
import uuid

import httpx
import pypdf

import probe

db = probe.db
BAD = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
MONTH = "2026-07"
tag = uuid.uuid4().hex[:5]
key = lambda: "cy-" + uuid.uuid4().hex[:12]
checker = db.users.find_one({"company_id": cid, "name": "Step Checker Two"}, {"_id": 0, "id": 1})["id"]
site = db.sites.find_one({"company_id": cid, "name": "S1 Site"}, {"_id": 0, "id": 1})["id"]


def ok(cond, label, *info):
    print("PASS" if cond else "FAIL", label, *info)
    cond or BAD.append(label)


def post(path, body, who=None):
    return probe.post("ST7301", path, body, who=who, key=key())


def mark(staff_id, day, value):
    return httpx.put(probe.BASE + f"/api/salary-v2/haazri/{staff_id}/{MONTH}/{day}", headers=probe.headers("ST7301"), json={"mark": value}, timeout=60)


def live_slip(staff_id):
    return db.salary_slips.find_one({"company_id": cid, "staff_id": staff_id, "month": MONTH, "cancelled": {"$ne": True}}, {"_id": 0})


def lines(slip):
    return {r["name"]: r["amount"] for r in slip["earnings"] + slip["deductions"]}


def staff(name, **more):
    return post("/api/salary-v2/staff", {"name": f"TEST CY {name} {tag}", "designation": "Helper", "joining_date": "2026-01-01",
                                         "site_allocations": [{"site_id": site, "allocation_pct": 100}], **more}).json()["staff"]


d = staff("Daily", salary_type="daily", base_salary=700)
for day, value in ((1, "P"), (2, "P"), (3, "P"), (4, "H"), (5, "A")):
    mark(d["id"], day, value)
post("/api/salary-v2/payroll/run", {"month": MONTH, "staff_ids": [d["id"]]})
first = live_slip(d["id"])
ok(first and first["net_salary"] == 2450 and first["checked_status"] == "unchecked", "Daily slip (3 P + ½) x 700 = 2450, unchecked (Checking)", first and first["net_salary"])
post(f"/api/checking/salary_slips/{first['id']}/open", {}, who=checker)
time.sleep(32)
r = post(f"/api/checking/salary_slips/{first['id']}/verify", {"checked_status": "checked", "checkbox_confirmed": True}, who=checker)
ok(r.status_code == 200 and live_slip(d["id"])["checked_status"] == "checked", "checker checked it", r.status_code)
r = post(f"/api/salary-v2/slips/{first['id']}/edit", {"bonus": 500, "penalty": 200, "lines": [{"name": "Mobile", "effect": "add", "amount": 300},
                                                                                               {"name": "Canteen", "effect": "cut", "amount": 100}], "reason": "TEST month extras"})
edited = live_slip(d["id"])
ok(r.status_code == 200 and edited["net_salary"] == 2950 and edited["checked_status"] == "unchecked" and not edited.get("checked_by"),
   "edit of a checked slip: 2450 + 500 + 300 - 200 - 100 = 2950 and back in Checking", r.status_code, edited["net_salary"], edited["checked_status"])
hist = db.audit_logs.count_documents({"company_id": cid, "audit_version": 2, "module_name": "salary_slips", "record_id": first["id"]})
ok(hist >= 3, "global history keeps the slip's make, check and edit", hist)

mark(d["id"], 6, "P")
r = post(f"/api/salary-v2/slips/{first['id']}/haazri-again", {})
again = live_slip(d["id"])
got = lines(again) if again else {}
ok(r.status_code == 200 and "saath aaye" in r.json().get("message", ""), "Make again says which lines came along", r.status_code, r.text[:200])
ok(got.get("Bonus / Incentive") == 500 and got.get("Penalty / Fine") == 200 and got.get("Mobile") == 300 and got.get("Canteen") == 100,
   "Make again keeps Bonus, Penalty and the named add / cut lines", got)
ok(again["net_salary"] == 4.5 * 700 + 500 + 300 - 200 - 100 and again["haazri"]["days"] == 4.5, "new Basic from today's haazri (4.5 days) + the kept lines",
   again["net_salary"], again["haazri"])
ok(again["checked_status"] == "unchecked" and again.get("made_again_from") == first["id"], "the new slip waits in Checking; the old one stays in history")
old = db.salary_slips.find_one({"id": first["id"]}, {"_id": 0, "cancelled": 1, "checked_status": 1})
ok(old["cancelled"] and old["checked_status"] == "rejected", "old slip cancelled (kept, counts nowhere)")

m = staff("Option", salary_type="monthly", base_salary=9000, other_enabled=True, other_type="fixed", other_value=400, other_name="Conveyance", other_effect="add")
post("/api/salary-v2/payroll/run", {"month": MONTH, "staff_ids": [m["id"]]})
s1 = live_slip(m["id"])
post(f"/api/salary-v2/slips/{s1['id']}/edit", {"bonus": 250, "reason": "TEST bonus"})
post(f"/api/salary-v2/slips/{s1['id']}/cancel", {"reason": "TEST cancel then make again"})
r = post(f"/api/salary-v2/slips/{s1['id']}/make-again", {"reason": "TEST make again"})
s2 = live_slip(m["id"])
names = [x["name"] for x in s2["earnings"]]
ok(r.status_code == 200 and names.count("Conveyance") == 1 and lines(s2).get("Bonus / Incentive") == 250 and s2["net_salary"] == 9650,
   "cancelled -> Make again: the option line is made fresh once, the bonus comes along (9000 + 400 + 250)", r.status_code, names, s2["net_salary"])

r = post(f"/api/salary-v2/slips/{s2['id']}/edit", {"lines": [{"name": "Conveyance", "effect": "add", "amount": 1500}], "reason": "TEST conveyance this month"})
post(f"/api/salary-v2/slips/{s2['id']}/cancel", {"reason": "TEST cancel again"})
post(f"/api/salary-v2/slips/{s2['id']}/make-again", {"reason": "TEST make again 2"})
s3 = live_slip(m["id"])
ok([x["name"] for x in s3["earnings"]].count("Conveyance") == 1 and lines(s3).get("Conveyance") == 1500 and s3.get("auto_from_month") is None,
   "an option line edited on the slip keeps the slip's amount on Make again (1500, not the master's 400)", lines(s3))
editor = db.salary_slips.find_one({"id": edited["id"]}, {"_id": 0, "updated_by": 1})
owner = db.users.find_one({"company_id": cid, "is_owner": True}, {"_id": 0, "id": 1})["id"]
ok(editor.get("updated_by") == owner, "the editor is kept as the slip's maker (he cannot check his own edit)", editor)
det = probe.get("ST7301", f"/api/checking/salary_slips/{again['id']}/detail", who=checker)
ok(det.status_code == 200 and det.json()["slip"]["net_salary"] == again["net_salary"] and det.json()["slip"]["earnings"],
   "Checking window detail: the slip's own lines and net", det.status_code)
auto_slip = db.salary_slips.find_one({"company_id": cid, "auto_month": {"$type": "string"}, "cancelled": {"$ne": True}, "paid_amount": 0, "is_locked": {"$ne": True},
                                      "staff_name": {"$regex": "^TEST"}}, {"_id": 0, "id": 1, "month": 1, "staff_id": 1})
post(f"/api/salary-v2/slips/{auto_slip['id']}/cancel", {"reason": "TEST auto remake"})
r = post(f"/api/salary-v2/slips/{auto_slip['id']}/make-again", {"reason": "TEST auto remake"})
remade = (r.json() or {}).get("slip") or {}
listed = {x["id"] for x in probe.get("ST7301", f"/api/salary-v2/slips?month={auto_slip['month']}&auto=true&staff_id={auto_slip['staff_id']}").json()["slips"]}
ok(r.status_code == 200 and remade.get("auto_from_month") == auto_slip["month"] and remade["id"] in listed, "a remade auto slip stays in 'Apne aap bani'", r.status_code, r.text[:120])

pdf = probe.get("ST7301", f"/api/salary-v2/slips/{again['id']}/pdf")
text = " ".join(page.extract_text() for page in pypdf.PdfReader(io.BytesIO(pdf.content)).pages)
ok(pdf.status_code == 200 and "ATTENDANCE (HAAZRI)" in text and "PRESENT (P)" in text and "NOT MARKED" in text and "PAID DAYS" in text,
   "slip PDF shows the haazri summary", pdf.status_code)
ok("4.5" in text and "31 din" in text, "PDF numbers: 4.5 paid days of a 31-day month", text[text.find("ATTENDANCE"):][:160])
pdf2 = probe.get("ST7301", f"/api/salary-v2/slips/{s2['id']}/pdf")
ok("ATTENDANCE" not in " ".join(pg.extract_text() for pg in pypdf.PdfReader(io.BytesIO(pdf2.content)).pages), "a monthly slip PDF has no haazri block")

auto = probe.get("ST7301", "/api/salary-v2/slips?month=2026-11&auto=true&limit=200").json()
every = probe.get("ST7301", "/api/salary-v2/slips?month=2026-11&limit=200").json()
ok(auto["total"] and all(s.get("auto_month") or s.get("auto_from_month") for s in auto["slips"]) and every["total"] >= auto["total"],
   "Salary Slips 'Apne aap bani': only the system-made slips", auto["total"], every["total"])
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
