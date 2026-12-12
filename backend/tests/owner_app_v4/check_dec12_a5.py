"""Plan 12 Dec, pocket A5/A6 checklist (ST7301 only). Employer PF / ESI come back after a zero-Basic edit; an older salary payout without
staff_party_id shows the staff's main account with the fallback label; the account picker follows the form's right and shows the last 4 only."""
import asyncio
import sys
import uuid

import probe

db = probe.db
bad = []
cid = db.companies.find_one({"code": "ST7301"})["id"]
key = lambda: "a5-" + uuid.uuid4().hex[:12]  # noqa: E731


def expect(label, ok, *info):
    print(("PASS " if ok else "FAIL ") + label, *info)
    if not ok:
        bad.append((label, info))


def post(path, body):
    return probe.post("ST7301", path, body, key=key())


site = db.salary_slips.find_one({"company_id": cid, "site_costs.0": {"$exists": True}, "staff_name": {"$regex": "^TEST "}},
                                {"_id": 0, "site_costs": 1}, sort=[("month", -1)])["site_costs"][0]["site_id"]
staff = post("/api/salary-v2/staff", {"name": "TEST A5 pf " + uuid.uuid4().hex[:5], "salary_type": "monthly", "base_salary": 31000, "designation": "Helper",
                                      "pf_enabled": True, "esi_enabled": True, "joining_date": "2026-01-01",
                                      "site_allocations": [{"site_id": site, "allocation_pct": 100, "effective_from": "2026-01-01"}]}).json()["staff"]
slip = post("/api/salary-v2/payroll/run", {"month": "2026-08", "staff_ids": [staff["id"]]}).json()["slips"][0]
emp = lambda: db.salary_slips.find_one({"id": slip["id"]}, {"_id": 0, "employer_contributions": 1})["employer_contributions"]  # noqa: E731
post(f"/api/salary-v2/slips/{slip['id']}/edit", {"absent_days": 31, "reason": "TEST A5 poora mahina chhutti"})
zero = emp()
post(f"/api/salary-v2/slips/{slip['id']}/edit", {"absent_days": 0, "reason": "TEST A5 galti theek"})
back = emp()
expect("zero Basic: employer PF / ESI 0", zero["pf"] == 0 and zero["esi"] == 0, zero)
expect("Basic back: employer PF / ESI back (12% / 3.25%)", back["pf"] == 3720 and back["esi"] == 1007.5 and back["pf_on"] and back["esi_on"], back)

old = db.salary_payments.find_one({"company_id": cid, "party_bank": {"$exists": False}, "staff_party_id": {"$exists": False},
                                   "payment_mode": {"$ne": "cash"}, "slip_id": {"$nin": [None, ""]}}, {"_id": 0, "id": 1, "slip_id": 1})
if old:
    party = db.salary_slips.find_one({"id": old["slip_id"]}, {"_id": 0, "party_id": 1}).get("party_id")
    has_main = bool(db.parties.find_one({"id": party, "$or": [{"bank_accounts.is_main": True}, {"bank_account_no": {"$nin": [None, ""]}}]}, {"_id": 1}))
    rows = {f["label"]: f["value"] for f in probe.get("ST7301", f"/api/checking/salary_payments/{old['id']}/detail").json().get("fields") or []}
    expect("older payout: staff main account + fallback label (when the staff has one)",
           (rows.get("Account kaunsa") == "Party Master ka main account (payment me chuna nahi gaya tha)") == has_main, has_main, rows.get("Kis account me gaya (staff)"))
else:
    print("SKIP no older payout without staff_party_id in ST7301")

party_id = db.parties.find_one({"company_id": cid, "bank_accounts.0": {"$exists": True}}, {"_id": 0, "id": 1})["id"]
r = probe.get("ST7301", f"/api/parties/{party_id}/pay-accounts")
nums = [a["account_no"] for a in r.json().get("accounts", [])]
expect("picker: last 4 digits only", r.status_code == 200 and nums and all(n.startswith("••") and len(n) == 6 for n in nums), r.status_code, nums[:3])


async def rights():
    from fastapi import HTTPException
    from routers.party_banks import party_pay_accounts
    base = {"id": "t", "company_id": cid, "legacy_access": False, "is_owner": False}
    out = {}
    for label, keys in (("payment create", ["finance.payment.create"]), ("salary edit", ["finance.salary.edit"]), ("none", ["finance.bill.view"])):
        try:
            out[label] = len((await party_pay_accounts(party_id, {**base, "permission_keys": keys}))["accounts"])
        except HTTPException as error:
            out[label] = error.status_code
    expect("picker follows Payment / Salary right, refused without one", out["payment create"] > 0 and out["salary edit"] > 0 and out["none"] == 403, out)


asyncio.run(rights())
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
