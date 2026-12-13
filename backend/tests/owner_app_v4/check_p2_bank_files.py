"""Salary Phase 2 B2 (ST7301 TEST staff and TEST company banks only): Bank salary file, Axis and SBI.
Checked unpaid slips only, left-out reasons, last 4 digits on screen, full numbers only in the file, a slip in an open file waits (no second
file, no hand payment, no edit / cancel), Axis .xls layout, SBI SBI-to-SBI and other-bank text files, "Bank ne pay kiya" = normal salary
payments in one save, failed rows free again, cancel file. Nothing is deleted."""
import sys
import io
import json
import time
import uuid

import xlrd

import probe

db = probe.db
BAD = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
MONTH = "2026-09"
B = "/api/salary-v2/bank-files"
tag = uuid.uuid4().hex[:5]
key = lambda: "bf-" + uuid.uuid4().hex[:12]
checker = db.users.find_one({"company_id": cid, "name": "Step Checker Two"}, {"_id": 0, "id": 1})["id"]


def ok(cond, label, *info):
    print("PASS" if cond else "FAIL", label, *info)
    cond or BAD.append(label)


def post(path, body, who=None):
    return probe.post("ST7301", path, body, who=who, key=key())


def number(n):
    return f"{n}{int(uuid.uuid4().int % 10**6):06d}"


site = db.sites.find_one({"company_id": cid, "name": "S1 Site"}, {"_id": 0, "id": 1})["id"]
axis_no, sbi_no = number("917020"), number("300000")
axis_bank = post("/api/bank-accounts", {"bank_name": "TEST Axis Salary Bank", "account_name": f"TEST Axis {tag}", "account_no": axis_no, "ifsc_code": "UTIB0000101"}).json()
sbi_bank = post("/api/bank-accounts", {"bank_name": "TEST SBI Salary Bank", "account_name": f"TEST SBI {tag}", "account_no": sbi_no, "ifsc_code": "SBIN0000691"}).json()
axis_id = (axis_bank.get("account") or axis_bank).get("id")
sbi_id = (sbi_bank.get("account") or sbi_bank).get("id")
ok(axis_id and sbi_id, "TEST company banks (Axis, SBI) made")

PEOPLE = {"A": (20000, "UTIB0000202", "Axis"), "B": (15000, "HDFC0000303", "HDFC"), "C": (12000, "SBIN0000404", "SBI"),
          "D": (11000, None, None), "E": (250000, "HDFC0000505", "HDFC"), "F": (9000, "ICIC0000606", "ICICI"), "G": (8000, "HDFC0000707", "HDFC")}
staff, accounts = {}, {}
for k, (pay, ifsc, bank) in PEOPLE.items():
    s = post("/api/salary-v2/staff", {"name": f"TEST BF {k} {tag}", "designation": "Helper", "salary_type": "monthly", "base_salary": pay,
                                      "joining_date": "2026-01-01", "site_allocations": [{"site_id": site, "allocation_pct": 100}]}).json()["staff"]
    staff[k] = s
    if ifsc:
        accounts[k] = number("5010")
        r = post(f"/api/parties/{s['masters_party_id']}/bank-accounts", {"banking_name": f"Test BF {k}", "bank_name": bank, "account_no": accounts[k], "ifsc": ifsc, "is_main": True})
        ok(r.status_code == 200, f"{k}: staff account added", r.status_code, r.text[:100])
run = post("/api/salary-v2/payroll/run", {"month": MONTH, "staff_ids": [s["id"] for s in staff.values()]}).json()
slip = {k: next(x for x in run["slips"] if x["staff_id"] == s["id"]) for k, s in staff.items()}
ok(len(slip) == 7, "7 TEST slips made")
for k in "ABCDEF":
    post(f"/api/checking/salary_slips/{slip[k]['id']}/open", {}, who=checker)
time.sleep(32)
for k in "ABCDEF":
    r = post(f"/api/checking/salary_slips/{slip[k]['id']}/verify", {"checked_status": "checked", "checkbox_confirmed": True}, who=checker)
    ok(r.status_code == 200, f"{k}: slip checked by the checker", r.status_code, r.text[:120])

full = [axis_no, sbi_no] + list(accounts.values())
leaks = lambda text: [n for n in full if n in text]
cand = probe.get("ST7301", f"{B}/slips?month={MONTH}&bank=axis")
c = cand.json()
mine = {r["staff_name"][8]: r for r in c["ready"] if r["staff_name"].endswith(tag)}
left = {r["staff_name"][8]: r for r in c["left"] if r["staff_name"].endswith(tag)}
ok(set(mine) == set("ABCEF") and set(left) == set("DG"), "ready: checked slips with an account; left: no account (D), not checked (G)", sorted(mine), sorted(left))
ok("bank account nahi" in left["D"]["reason"] and "Checking" in left["G"]["reason"], "left-out reasons shown", left["D"]["reason"], left["G"]["reason"])
ok((mine["A"]["mode"], mine["B"]["mode"], mine["E"]["mode"]) == ("I", "N", "R"), "Axis modes: Axis-to-Axis I, NEFT N, RTGS R (2 lakh+)")
ok(not leaks(cand.text) and mine["A"]["account"] == "••" + accounts["A"][-4:], "screen: last 4 digits only", leaks(cand.text))

r = post(B, {"month": MONTH, "bank": "axis", "bank_account_id": sbi_id, "value_date": "2026-12-12", "slip_ids": [slip["A"]["id"]]})
ok(r.status_code == 400 and "Axis" in r.text, "an SBI company account cannot make an Axis file", r.status_code)
r = post(B, {"month": MONTH, "bank": "axis", "bank_account_id": axis_id, "value_date": "2026-12-12", "slip_ids": [slip["D"]["id"]]})
ok(r.status_code == 409, "a left-out slip cannot go in a file", r.status_code)
r = post(B, {"month": MONTH, "bank": "axis", "bank_account_id": axis_id, "value_date": "2026-12-12", "slip_ids": [slip[k]["id"] for k in "ABE"]})
axis = r.json().get("file") or {}
ok(r.status_code == 200 and axis["count"] == 3 and axis["total"] == 285000 and axis["status"] == "open" and axis["parts"] == ["xls"],
   "Axis file made: 3 slips, total 2,85,000", r.status_code, r.text[:160])
ok(not leaks(r.text), "the made file on screen: last 4 digits only", leaks(r.text))
again = probe.get("ST7301", f"{B}/slips?month={MONTH}&bank=axis").json()
waits = {x["staff_name"][8] for x in again["left"] if x["staff_name"].endswith(tag) and x.get("waiting")}
ok(waits == set("ABE"), "those slips now show 'Bank file me — wait'", sorted(waits))
r = post(B, {"month": MONTH, "bank": "axis", "bank_account_id": axis_id, "value_date": "2026-12-12", "slip_ids": [slip["A"]["id"]]})
ok(r.status_code == 409 and "wait" in r.text, "a waiting slip cannot go in a second file", r.status_code)
r = post("/api/salary-v2/payments", {"slip_id": slip["A"]["id"], "amount": 100, "payment_date": "2026-12-12", "payment_mode": "bank", "bank_account_id": axis_id})
ok(r.status_code == 409 and "bank file" in r.text and "wait" in r.text, "a waiting slip cannot be paid by hand", r.status_code, r.text[:120])
r = post(f"/api/salary-v2/slips/{slip['A']['id']}/edit", {"bonus": 10, "reason": "TEST while waiting"})
ok(r.status_code == 409, "a waiting slip cannot be edited", r.status_code)
r = post(f"/api/salary-v2/slips/{slip['A']['id']}/cancel", {"reason": "TEST while waiting"})
ok(r.status_code == 409, "a waiting slip cannot be cancelled", r.status_code)

d = probe.get("ST7301", f"{B}/{axis['id']}/download?part=xls")
ok(d.status_code == 200 and d.content[:4] == b"\xd0\xcf\x11\xe0" and ".xls" in d.headers.get("content-disposition", ""), "Axis download: an Excel 97-2003 file",
   d.status_code, d.headers.get("content-disposition"))
book = xlrd.open_workbook(file_contents=d.content)
sh = book.sheet_by_index(0)
head = sh.row_values(0)
rows = [sh.row_values(i) for i in range(1, sh.nrows)]
ok(head[:6] == ["Payment Mode", "Debit Account Number", "Beneficiary Account Number", "Beneficiary Name", "IFSC Code", "Amount"], "Axis columns", head)
ok(all(r[1] == axis_no for r in rows) and {r[2] for r in rows} == {accounts[k] for k in "ABE"}, "full numbers only inside the file (text cells)")
ok(sh.cell_type(1, 2) == xlrd.XL_CELL_TEXT and sh.cell_type(1, 5) == xlrd.XL_CELL_NUMBER, "account = text, amount = number")
ok(round(sum(r[5] for r in rows), 2) == 285000 and book.sheet_by_index(1).row_values(3)[1] == 285000, "amount total = the file total (Summary sheet)")
ok(all(r[7] == "SALARY SEP 2026" for r in rows) and all(r[3] == r[3].upper() for r in rows), "narration and clean names")
ok(probe.get("ST7301", f"{B}/{axis['id']}/download?part=sbi").status_code == 404, "an Axis file has no SBI part")

r = post(B, {"month": MONTH, "bank": "sbi", "bank_account_id": axis_id, "value_date": "2026-12-12", "slip_ids": [slip["C"]["id"]]})
ok(r.status_code == 400, "an Axis company account cannot make an SBI file", r.status_code)
r = post(B, {"month": MONTH, "bank": "sbi", "bank_account_id": sbi_id, "value_date": "2026-12-12", "slip_ids": [slip["C"]["id"], slip["F"]["id"]]})
sbi = r.json().get("file") or {}
ok(r.status_code == 200 and sbi["parts"] == ["neft", "sbi"] and sbi["total"] == 21000, "SBI file: SBI-to-SBI and other banks as separate parts", r.status_code, r.text[:160])
t1 = probe.get("ST7301", f"{B}/{sbi['id']}/download?part=sbi")
t2 = probe.get("ST7301", f"{B}/{sbi['id']}/download?part=neft")
l1, l2 = t1.text.strip().split("\r\n"), t2.text.strip().split("\r\n")
ok(len(l1) == 1 and l1[0].split("|")[:2] == [accounts["C"], "12000.00"] and "SBI-to-SBI" in t1.headers["content-disposition"], "SBI-to-SBI file line", l1)
ok(len(l2) == 1 and l2[0].split("|")[:7] == ["NEFT", "ICIC0000606", sbi_no, accounts["F"], "INR", "9000.00", "SALARY SEP 2026"]
   and "Other-banks" in t2.headers["content-disposition"], "other-bank NEFT file line", l2)

listed = probe.get("ST7301", f"{B}?month={MONTH}")
ok(listed.status_code == 200 and {axis["id"], sbi["id"]} <= {f["id"] for f in listed.json()["files"]} and not leaks(listed.text), "file list: kept, last 4 digits only")
viewer = db.users.find_one({"company_id": cid, "phone": "9111107303"}, {"_id": 0, "id": 1})["id"]
seen = probe.get("ST7301", f"{B}?month={MONTH}", who=viewer)
ok(seen.status_code == 200 and not leaks(seen.text) and probe.get("ST7301", f"{B}/{axis['id']}/download?part=xls", who=viewer).status_code == 403
   and post(f"{B}/{axis['id']}/cancel", {"reason": "TEST viewer"}, who=viewer).status_code == 403,
   "Salary view only (checker): sees the list (last 4 digits), cannot download or settle")

pays = lambda k: db.salary_payments.count_documents({"company_id": cid, "slip_id": slip[k]["id"]})
r = post(f"{B}/{axis['id']}/paid", {"payment_date": "2026-09-01", "bank_ref": "TEST UTR EARLY"})
f = db.salary_bank_files.find_one({"id": axis["id"]}, {"_id": 0})
ok(r.status_code == 400 and all(x["status"] == "waiting" for x in f["rows"]) and pays("A") == 0 and pays("B") == 0,
   "a refused row pays nobody: the whole save is undone, rows still wait", r.status_code, r.text[:160])
r = post(f"{B}/{axis['id']}/failed", {"slip_ids": [slip["E"]["id"]], "reason": "TEST account closed"})
ok(r.status_code == 200 and r.json()["file"]["failed"] == 1, "row E marked failed", r.status_code)
free = {x["staff_name"][8] for x in probe.get("ST7301", f"{B}/slips?month={MONTH}&bank=axis").json()["ready"] if x["staff_name"].endswith(tag)}
ok("E" in free and "A" not in free, "a failed row is free for a new file; the others still wait", sorted(free))
r = post(f"{B}/{axis['id']}/paid", {"payment_date": "2026-12-12", "bank_ref": "TEST UTR 778899"})
done = r.json().get("file") or {}
ok(r.status_code == 200 and done["status"] == "done" and done["paid"] == 2, "Bank ne pay kiya: 2 rows paid, file done", r.status_code, r.text[:160])
pa = db.salary_payments.find_one({"company_id": cid, "slip_id": slip["A"]["id"]}, {"_id": 0})
main = db.payments.find_one({"company_id": cid, "source_salary_payment_id": (pa or {}).get("id")}, {"_id": 0, "amount": 1, "bank_account_id": 1, "checked_status": 1, "party_bank": 1})
sa = db.salary_slips.find_one({"id": slip["A"]["id"]}, {"_id": 0, "payment_status": 1, "balance": 1})
ok(pa and pa["amount"] == 20000 and pa["bank_account_id"] == axis_id and "TEST UTR 778899" in pa["remarks"] and axis["file_no"] in pa["remarks"],
   "each row = a normal salary payment from the file's bank, with the bank ref")
ok(main and main["amount"] == 20000 and main["checked_status"] == "unchecked" and (main.get("party_bank") or {}).get("account_no") == accounts["A"],
   "the same payment in the main book (Checking, CA / Tally) to the staff's account")
ok(sa["payment_status"] == "paid" and sa["balance"] == 0, "slip A paid")
r = post(f"{B}/{axis['id']}/paid", {"payment_date": "2026-12-12", "bank_ref": "TEST UTR AGAIN"})
ok(r.status_code == 409 and pays("A") == 1, "a done file is never paid twice", r.status_code)
r = post(f"{B}/{sbi['id']}/cancel", {"reason": "TEST not uploaded"})
ok(r.status_code == 200 and r.json()["file"]["status"] == "cancelled", "SBI file cancelled", r.status_code)
free = {x["staff_name"][8] for x in probe.get("ST7301", f"{B}/slips?month={MONTH}&bank=sbi").json()["ready"] if x["staff_name"].endswith(tag)}
ok({"C", "F", "E"} <= free, "its slips are free again", sorted(free))
hist = db.audit_logs.count_documents({"company_id": cid, "entity_type": "salary_bank_file", "entity_id": {"$in": [axis["id"], sbi["id"]]}})
ok(hist >= 5, "every step of the files is in history", hist)
print("BAD", len(BAD), BAD)
sys.exit(1 if BAD else 0)
