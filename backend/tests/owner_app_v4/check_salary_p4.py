"""Salary pocket 4 checklist (ST7301 only): payee account in Checking (website and the phone's facts made from the same website reply),
a payment's kept copy, the 'main account' fallback for an older payment that chose none, a salary payout's company bank + staff account."""
import sys

import probe

sys.path.insert(0, "/app/backend")
from owner_app import checking  # noqa: E402

db = probe.db
bad = []
cid = db.companies.find_one({"code": "ST7301"})["id"]


def expect(label, ok, *info):
    print(("PASS " if ok else "FAIL ") + label, *info)
    if not ok:
        bad.append((label, info))


kept = db.payments.find_one({"company_id": cid, "party_bank.account_no": {"$exists": True}, "is_cash": {"$ne": True}}, {"_id": 0, "id": 1, "party_bank": 1})
web = probe.get("ST7301", f"/api/checking/payments/{kept['id']}/detail").json()["payment"]
expect("website: kept copy shown in full", web.get("payee_bank") == kept["party_bank"] and not web["payee_bank"].get("fallback"), web.get("payee_bank"))
facts = {f["label"]: f["value"] for f in checking.facts("payments", web, [])}
expect("phone: payee row with full account", kept["party_bank"]["account_no"] in (facts.get("Kis account me gaya (party)") or ""), facts.get("Kis account me gaya (party)"))
expect("phone: company bank row stays", "Kis bank se" in facts, facts.get("Kis bank se"))

with_main = set(db.parties.distinct("id", {"company_id": cid, "bank_accounts": {"$elemMatch": {"is_main": True, "active": {"$ne": False}}}}))
old = db.payments.find_one({"company_id": cid, "party_bank": None, "is_cash": {"$ne": True}, "payment_kind": {"$ne": "tds_only"}, "party_id": {"$in": list(with_main)}},
                           {"_id": 0, "id": 1, "party_id": 1})
if old:
    web = probe.get("ST7301", f"/api/checking/payments/{old['id']}/detail").json()["payment"]
    expect("website: older payment shows party main account, marked", (web.get("payee_bank") or {}).get("fallback") == "Party Master ka main account (payment me chuna nahi gaya tha)", web.get("payee_bank"))
    facts = {f["label"]: f["value"] for f in checking.facts("payments", web, [])}
    expect("phone: fallback note row", facts.get("Account kaunsa") == "Party Master ka main account (payment me chuna nahi gaya tha)", facts.get("Account kaunsa"))
else:
    print("SKIP no older payment to a party with a main account")
cash = db.payments.find_one({"company_id": cid, "is_cash": True}, {"_id": 0, "id": 1})
if cash:
    web = probe.get("ST7301", f"/api/checking/payments/{cash['id']}/detail").json()["payment"]
    expect("cash payment: no payee account", web.get("payee_bank") is None)

payout = db.salary_payments.find_one({"company_id": cid, "party_bank.account_no": {"$exists": True}}, {"_id": 0, "id": 1, "party_bank": 1})
data = probe.get("ST7301", f"/api/checking/salary_payments/{payout['id']}/detail").json()
rows = {f["label"]: f["value"] for f in data.get("fields") or []}
expect("salary payout: staff account in full", payout["party_bank"]["account_no"] in (rows.get("Kis account me gaya (staff)") or ""), rows.get("Kis account me gaya (staff)"))
expect("salary payout: company bank beside it", "Kis bank se (company)" in rows, rows.get("Kis bank se (company)"))
listing = probe.get("ST7301", "/api/payments?limit=5").json()
expect("payments list unchanged (no payee field added)", all("payee_bank" not in p for p in listing.get("payments", listing if isinstance(listing, list) else [])))
print("BAD", len(bad), bad)
sys.exit(1 if bad else 0)
