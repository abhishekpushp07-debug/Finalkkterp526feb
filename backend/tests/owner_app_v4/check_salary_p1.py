"""Salary pocket 1 (ST7301 TEST staff only): the staff's own account is added in Parties Master, a ₹1 salary payment chooses it,
and both the salary payment and its Payment keep the same copy (banking name, bank, account, IFSC); a wrong account is refused."""
import sys
import uuid

import probe

db = probe.db
bad = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
slip = db.salary_slips.find_one({"company_id": cid, "staff_name": {"$regex": "^TEST P19 Staff"}, "balance": {"$gt": 1}, "financial_contract_version": 2,
                                 "checked_status": {"$ne": "rejected"}}, {"_id": 0, "id": 1, "party_id": 1, "staff_name": 1, "balance": 1, "salary_date": 1})
pid = slip["party_id"]
got = probe.get("ST7301", f"/api/parties/{pid}/bank-accounts").json()["accounts"]
if not got:
    r = probe.post("ST7301", f"/api/parties/{pid}/bank-accounts", {"banking_name": slip["staff_name"], "bank_name": "TEST Bank",
                                                                    "account_no": "50100" + uuid.uuid4().hex[:6].upper(), "ifsc": "HDFC0001234", "is_main": True},
                   key="sp1-" + uuid.uuid4().hex[:10])
    print("added account", r.status_code, r.text[:120])
    got = probe.get("ST7301", f"/api/parties/{pid}/bank-accounts").json()["accounts"]
main = next(a for a in got if a["is_main"])
bank = next(b for b in probe.get("ST7301", "/api/bank-accounts?limit=100").json()["accounts"] if b.get("status", "active") == "active")
body = {"slip_id": slip["id"], "amount": 1, "payment_date": "2026-12-11", "payment_mode": "bank", "bank_account_id": bank["id"],
        "remarks": "TEST salary pocket 1", "party_bank_account_id": "not-an-account"}
r = probe.post("ST7301", "/api/salary-v2/payments", body, key="sp1-" + uuid.uuid4().hex[:10])
print("wrong account", r.status_code, r.text[:140])
if r.status_code != 400:
    bad.append(("wrong account not refused", r.status_code))
r = probe.post("ST7301", "/api/salary-v2/payments", {**body, "party_bank_account_id": main["id"]}, key="sp1-" + uuid.uuid4().hex[:10])
print("pay", r.status_code, r.text[:160])
pay = r.json().get("payment") or {}
main_pay = db.payments.find_one({"id": pay.get("source_payment_id"), "company_id": cid}, {"_id": 0, "party_bank": 1, "checked_status": 1})
want = {k: main.get(k) for k in ("id", "banking_name", "bank_name", "account_no", "ifsc")}
print("salary payment copy", pay.get("party_bank"), "| payment copy", (main_pay or {}).get("party_bank"))
if pay.get("party_bank") != want or (main_pay or {}).get("party_bank") != want:
    bad.append(("copy differs", pay.get("party_bank"), (main_pay or {}).get("party_bank"), want))
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
