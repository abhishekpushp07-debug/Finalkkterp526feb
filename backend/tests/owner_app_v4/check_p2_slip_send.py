"""Salary Phase 2 B3 (ST7301 TEST staff only): "Slips bhejiye". The list (phone / no phone, sent or not), one tap = a fresh private link + the
WhatsApp message, the link opens the one slip PDF without login, a new link stops the old one, a cancelled slip's link stops, rights."""
import sys
import uuid

import httpx

import probe

db = probe.db
BAD = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
MONTH = "2026-08"
tag = uuid.uuid4().hex[:5]
key = lambda: "ss-" + uuid.uuid4().hex[:12]


def ok(cond, label, *info):
    print("PASS" if cond else "FAIL", label, *info)
    cond or BAD.append(label)


def post(path, body=None, who=None):
    return probe.post("ST7301", path, body or {}, who=who, key=key())


site = db.sites.find_one({"company_id": cid, "name": "S1 Site"}, {"_id": 0, "id": 1})["id"]
made = {}
for k, phone in (("Phone", "098765 43210"), ("Nophone", "")):
    s = post("/api/salary-v2/staff", {"name": f"TEST SS {k} {tag}", "phone": phone, "designation": "Helper", "salary_type": "monthly", "base_salary": 18000,
                                      "joining_date": "2026-01-01", "site_allocations": [{"site_id": site, "allocation_pct": 100}]}).json()["staff"]
    made[k] = s
run = post("/api/salary-v2/payroll/run", {"month": MONTH, "staff_ids": [s["id"] for s in made.values()]}).json()
slip = {k: next(x for x in run["slips"] if x["staff_id"] == s["id"]) for k, s in made.items()}
lst = probe.get("ST7301", f"/api/salary-v2/slip-send?month={MONTH}").json()
row = next((r for r in lst["rows"] if r["slip_id"] == slip["Phone"]["id"]), None)
ok(row and row["phone"] == "919876543210" and not row["sent_at"], "with a phone: listed, number with 91, not sent yet", row)
ok(any(r["slip_id"] == slip["Nophone"]["id"] for r in lst["no_phone"]), "without a phone: listed apart")
r = post(f"/api/salary-v2/slip-send/{slip['Phone']['id']}/link")
one = r.json()
ok(r.status_code == 200 and one["path"].startswith("/api/salary-slip-link/") and "Net pay: ₹18,000.00" in one["text"] and "Aug 2026" in one["text"],
   "tap: a private link and the ready message (name, month, net pay)", r.status_code, one.get("text"))
pdf = httpx.get(probe.BASE + one["path"], timeout=60)
ok(pdf.status_code == 200 and pdf.content[:4] == b"%PDF" and pdf.headers["content-disposition"].startswith("inline") and "no-store" in pdf.headers["cache-control"],
   "the link opens that slip's PDF without login", pdf.status_code)
stored = db.salary_slip_links.find_one({"slip_id": slip["Phone"]["id"], "revoked_at": None}, {"_id": 0})
ok(stored and one["path"].split("/")[-1] not in str(stored) and stored["opens"] == 1, "only a hash of the link is kept; opens counted")
ok(29 <= (probe_until := (__import__("datetime").datetime.fromisoformat(stored["until"]) - __import__("datetime").datetime.now(__import__("datetime").UTC)).days) <= 30,
   "link works 30 days", probe_until)
lst = probe.get("ST7301", f"/api/salary-v2/slip-send?month={MONTH}").json()
row = next(r for r in lst["rows"] if r["slip_id"] == slip["Phone"]["id"])
ok(row["sent_at"] and row["link_live"] and row["sent_by"], "the row turns 'Bheja' (who, when)")
two = post(f"/api/salary-v2/slip-send/{slip['Phone']['id']}/link").json()
ok(httpx.get(probe.BASE + one["path"], timeout=60).status_code == 404 and httpx.get(probe.BASE + two["path"], timeout=60).status_code == 200,
   "a new link replaces the old one")
ok(httpx.get(probe.BASE + "/api/salary-slip-link/not-a-real-link", timeout=60).status_code == 404, "a wrong link opens nothing")
viewer = db.users.find_one({"company_id": cid, "phone": "9111107303"}, {"_id": 0, "id": 1})["id"]
ok(probe.get("ST7301", f"/api/salary-v2/slip-send?month={MONTH}", who=viewer).status_code == 403
   and post(f"/api/salary-v2/slip-send/{slip['Phone']['id']}/link", who=viewer).status_code == 403, "Salary view only: cannot list phones or make links")
r = post(f"/api/salary-v2/slips/{slip['Phone']['id']}/cancel", {"reason": "TEST link stops"})
ok(r.status_code == 200 and httpx.get(probe.BASE + two["path"], timeout=60).status_code == 404, "a cancelled slip's link stops")
ok(post(f"/api/salary-v2/slip-send/{slip['Phone']['id']}/link").status_code == 409, "a cancelled slip is not sent")
hist = db.audit_logs.count_documents({"company_id": cid, "entity_type": "salary_slip", "entity_id": slip["Phone"]["id"], "action": "share_link"})
ok(hist == 2, "each send is in the slip's history", hist)
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
