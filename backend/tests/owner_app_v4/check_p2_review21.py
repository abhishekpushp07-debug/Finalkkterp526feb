"""Review iteration_21 fixes (ST7301 TEST staff and TEST company bank only): a Daily slip whose haazri changed is not paid (hand or bank file)
until made again; haazri waits while its slip is in an open bank file; a file pays the account copied into it; a download carries only the
rows still waiting and a settled file cannot be downloaded again. Nothing is deleted."""
import sys
import time
import uuid

import httpx

import probe

db = probe.db
BAD = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
MONTH = "2026-08"
B = "/api/salary-v2/bank-files"
tag = uuid.uuid4().hex[:5]
key = lambda: "r21-" + uuid.uuid4().hex[:12]
checker = db.users.find_one({"company_id": cid, "name": "Step Checker Two"}, {"_id": 0, "id": 1})["id"]
site = db.sites.find_one({"company_id": cid, "name": "S1 Site"}, {"_id": 0, "id": 1})["id"]


def ok(cond, label, *info):
    print("PASS" if cond else "FAIL", label, *info)
    cond or BAD.append(label)


def post(path, body, who=None):
    return probe.post("ST7301", path, body, who=who, key=key())


def mark(staff_id, day, value):
    return httpx.put(probe.BASE + f"/api/salary-v2/haazri/{staff_id}/{MONTH}/{day}", headers=probe.headers("ST7301"), json={"mark": value}, timeout=60)


number = lambda n: f"{n}{int(uuid.uuid4().int % 10**6):06d}"
axis_no = number("917021")
bank = post("/api/bank-accounts", {"bank_name": "TEST Axis Salary Bank", "account_name": f"TEST Axis R21 {tag}", "account_no": axis_no, "ifsc_code": "UTIB0000121"}).json()
axis_id = (bank.get("account") or bank).get("id")
staff, acct = {}, {}
for k, kind in (("X", "daily"), ("Y", "monthly"), ("Z", "monthly")):
    s = post("/api/salary-v2/staff", {"name": f"TEST R21 {k} {tag}", "designation": "Helper", "salary_type": kind, "base_salary": 700 if kind == "daily" else 9000,
                                      "joining_date": "2026-01-01", "site_allocations": [{"site_id": site, "allocation_pct": 100}]}).json()["staff"]
    staff[k], acct[k] = s, number("6010")
    post(f"/api/parties/{s['masters_party_id']}/bank-accounts", {"banking_name": f"Test R21 {k}", "bank_name": "HDFC", "account_no": acct[k], "ifsc": "HDFC0000121", "is_main": True})
for day in (1, 2, 3):
    mark(staff["X"]["id"], day, "P")
run = post("/api/salary-v2/payroll/run", {"month": MONTH, "staff_ids": [s["id"] for s in staff.values()]}).json()
slip = {k: next(x for x in run["slips"] if x["staff_id"] == s["id"]) for k, s in staff.items()}
ok(slip["X"]["net_salary"] == 2100, "Daily slip X = 3 P x 700", slip["X"]["net_salary"])
for k in slip:
    post(f"/api/checking/salary_slips/{slip[k]['id']}/open", {}, who=checker)
time.sleep(32)
for k in slip:
    post(f"/api/checking/salary_slips/{slip[k]['id']}/verify", {"checked_status": "checked", "checkbox_confirmed": True}, who=checker)

r = post(B, {"month": MONTH, "bank": "axis", "bank_account_id": axis_id, "value_date": "2026-12-12", "slip_ids": [slip["X"]["id"]]})
fx = r.json().get("file") or {}
ok(r.status_code == 200, "file with X made", r.status_code, r.text[:120])
r = mark(staff["X"]["id"], 4, "P")
ok(r.status_code == 409 and "bank file" in r.text, "haazri cannot change while the slip waits in a bank file", r.status_code, r.text[:120])
post(f"{B}/{fx['id']}/cancel", {"reason": "TEST R21 release"})
r = mark(staff["X"]["id"], 4, "P")
ok(r.status_code == 200 and r.json().get("changed"), "after Cancel file the haazri can change", r.status_code)
left = {x["staff_name"]: x for x in probe.get("ST7301", f"{B}/slips?month={MONTH}&bank=axis").json()["left"]}
ok("Haazri badli" in (left.get(staff["X"]["name"]) or {}).get("reason", ""), "bank file: a changed-haazri slip is left out with why", left.get(staff["X"]["name"]))
r = post("/api/salary-v2/payments", {"slip_id": slip["X"]["id"], "amount": 100, "payment_date": "2026-12-12", "payment_mode": "bank", "bank_account_id": axis_id})
ok(r.status_code == 409 and "Make again" in r.text, "hand payment of a changed-haazri slip is refused", r.status_code, r.text[:120])
r = post(B, {"month": MONTH, "bank": "axis", "bank_account_id": axis_id, "value_date": "2026-12-12", "slip_ids": [slip["X"]["id"]]})
ok(r.status_code == 409, "a changed-haazri slip cannot go in a file", r.status_code)

r = post(B, {"month": MONTH, "bank": "axis", "bank_account_id": axis_id, "value_date": "2026-12-12", "slip_ids": [slip["Y"]["id"], slip["Z"]["id"]]})
fy = r.json().get("file") or {}
ok(r.status_code == 200 and fy["count"] == 2, "file with Y and Z made", r.status_code)
pid = staff["Y"]["masters_party_id"]
db.parties.update_one({"company_id": cid, "id": pid, "bank_accounts.account_no": acct["Y"]}, {"$set": {"bank_accounts.$.account_no": "6010999999"}})
post(f"{B}/{fy['id']}/failed", {"slip_ids": [slip["Z"]["id"]], "reason": "TEST R21 failed"})
r = post(f"{B}/{fy['id']}/paid", {"payment_date": "2026-12-12", "bank_ref": "TEST R21 UTR"})
ok(r.status_code == 200 and r.json()["file"]["status"] == "done", "Y paid by the file", r.status_code, r.text[:120])
pa = db.salary_payments.find_one({"company_id": cid, "slip_id": slip["Y"]["id"]}, {"_id": 0, "id": 1, "party_bank": 1})
main = db.payments.find_one({"company_id": cid, "source_salary_payment_id": (pa or {}).get("id")}, {"_id": 0, "party_bank": 1})
ok((main or {}).get("party_bank", {}).get("account_no") == acct["Y"] and (pa or {}).get("party_bank", {}).get("account_no") == acct["Y"],
   "the payment records the account in the file, not the master's later number", (main or {}).get("party_bank"))
d = probe.get("ST7301", f"{B}/{fy['id']}/download?part=xls")
ok(d.status_code == 409, "a settled file cannot be downloaded again (no second upload)", d.status_code)

r = post(B, {"month": MONTH, "bank": "axis", "bank_account_id": axis_id, "value_date": "2026-12-12", "slip_ids": [slip["Z"]["id"]]})
fz = r.json().get("file") or {}
d = probe.get("ST7301", f"{B}/{fz['id']}/download?part=xls")
ok(d.status_code == 200 and d.content[:4] == b"\xd0\xcf\x11\xe0", "an open file still downloads", d.status_code)
post(f"{B}/{fz['id']}/cancel", {"reason": "TEST R21 end"})
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
