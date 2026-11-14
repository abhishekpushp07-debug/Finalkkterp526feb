"""Batch2 · Current Status comparisons vs RAW native collections (independent sums, read-only).

Owner view, window 2000-01-01 → today, all sites. For every party in Concurrent Party (all types):
  Bills = Σ external bills.grand_total; TDS = Σ bills.withholding_amount + Σ supplier_tax openings;
  Cash  = Σ payments.amount (trade) / non-advance payments (staff) / loan repayments + other payments (lender);
  Opening (net) = Σ posted openings + party master opening; Salary = Σ slip entitlement; Loan = Σ principal received;
  Advance (staff) = Σ advance payments + carried advances − recoveries; Recovery = Σ salary recoveries.
"""
import asyncio
import json
import sys
from collections import defaultdict
from datetime import date

sys.path.insert(0, '/app/backend')
sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402
from staff_ledger import entitlement  # noqa: E402

OWNERS = {"FU1750": "9017532522", "JO2026": "9000000201"}  # GC0001/XX0000 deleted 2026-11-14 (user-approved cleanup)
TRADE = {"supplier", "labour", "labour_contractor", "subcontractor"}
TODAY = date.today().isoformat()


def r2(v):
    return round(v or 0, 2)


async def raw_positions(cid):
    parties = {p["id"]: p for p in await db.parties.find({"company_id": cid}, {"_id": 0}).to_list(None)}
    raw = defaultdict(lambda: defaultdict(float))
    async for b in db.bills.find({"company_id": cid, "bill_type": {"$ne": "site_transfer_bill"}, "document_type": {"$ne": "site_to_site"},
                                  "status": {"$ne": "cancelled"}, "bill_date": {"$lte": TODAY}}, {"_id": 0}):
        raw[b["party_id"]]["bills"] += b.get("grand_total", b.get("total_amount", 0)) or 0
        raw[b["party_id"]]["tds"] += b.get("withholding_amount") or 0
    async for o in db.opening_balances.find({"company_id": cid, "status": "posted", "effective_date": {"$lte": TODAY}}, {"_id": 0}):
        if o["kind"] in ("supplier_retention", "supplier_tax"):
            raw[o["entity_id"]]["opening_net"] += o["amount"]
            if o["kind"] == "supplier_tax":
                raw[o["entity_id"]]["tds"] += o["amount"]
        elif o["kind"] == "salary_arrears":
            raw[o["staff_party_id"]]["opening_net"] += o["amount"]
    for pid, p in parties.items():
        events = p.get("opening_events")
        if events is not None:
            raw[pid]["opening_net"] += sum(e["amount"] for e in events if e["effective_date"] <= TODAY)
        elif p.get("opening_balance") and p.get("opening_balance_date"):
            raw[pid]["opening_net"] += -p["opening_balance"] if p.get("opening_balance_type") == "dr" else p["opening_balance"]
    staff = {s["id"]: s.get("masters_party_id") for s in await db.salary_staff.find({"company_id": cid}, {"_id": 0}).to_list(None)}
    async for slip in db.salary_slips.find({"company_id": cid}, {"_id": 0}):
        raw[staff.get(slip["staff_id"])]["salary"] += entitlement(slip)
    async for pay in db.payments.find({"company_id": cid, "payment_date": {"$lte": TODAY}}, {"_id": 0}):
        ptype = (parties.get(pay["party_id"]) or {}).get("party_type")
        if ptype == "lender" and pay.get("source_loan_payment_id"):
            continue
        key = "advance" if ptype == "staff" and pay.get("payment_type") == "staff_advance" else "cash"
        raw[pay["party_id"]][key] += pay["amount"]
    async for adv in db.staff_advances.find({"company_id": cid, "source_opening_balance_id": {"$exists": True, "$nin": [None, ""]}}, {"_id": 0}):
        if not adv.get("source_payment_id") and adv["advance_date"] <= TODAY:
            raw[adv["staff_party_id"]]["advance"] += adv["amount"]
    async for st in db.staff_advance_settlements.find({"company_id": cid, "settlement_type": {"$in": ["salary_recovery", "salary_recovery_reversal"]}}, {"_id": 0}):
        raw[st["staff_party_id"]]["recovery"] += st["amount"]
        raw[st["staff_party_id"]]["advance"] -= st["amount"]
    loans = await db.loans_v2.find({"company_id": cid}, {"_id": 0}).to_list(None)
    for loan in loans:
        pid = loan.get("lender_party_id")
        draws = await db.loan_disbursements_v2.find({"company_id": cid, "loan_id": loan["id"], "date": {"$lte": TODAY}}, {"_id": 0}).to_list(None)
        if loan.get("principal_basis") == "opening_balance":
            events = loan.get("opening_events") or [{"amount": loan["principal_amount"], "effective_date": loan["start_date"]}]
            raw[pid]["loan"] += sum(e["amount"] for e in events if e["effective_date"] <= TODAY)
        elif loan.get("interest_contract_version") != 2 and not draws and loan["start_date"] <= TODAY:
            raw[pid]["loan"] += loan["principal_amount"]
        raw[pid]["loan"] += sum(d["amount"] for d in draws)
        for e in loan.get("interest_openings", []):
            if e["effective_date"] <= TODAY:
                raw[pid]["opening_interest" if e["kind"] == "loan_interest_due" else "opening_net"] += e["amount"] if e["kind"] == "loan_interest_due" else -e["amount"]
        async for lp in db.loan_payments_v2.find({"company_id": cid, "loan_id": loan["id"], "date": {"$lte": TODAY}}, {"_id": 0}):
            raw[pid]["cash"] += lp["amount_total"]
    return parties, raw


def report_parts(p):
    b, q = p["bill_parts"], p["pay_parts"]
    return {"bills": b.get("bills", 0), "tds": q.get("tds", 0), "cash": q.get("cash", 0), "salary": b.get("salary", 0),
            "loan": b.get("loan", 0), "advance": q.get("advance", 0), "recovery": q.get("recovery", 0),
            "opening_net": b.get("opening", 0) - q.get("opening_advance", 0), "interest": b.get("interest", 0)}


def check(code):
    s = login_session(code, OWNERS[code])
    body = s.get(f"{BASE_URL}/api/simple-reports/company/concurrent-parties",
                 params={"date_from": "2000-01-01", "date_to": TODAY, "site_ids": "all"}, timeout=180).json()
    parties, raw = asyncio.get_event_loop().run_until_complete(raw_positions(s.company_id if hasattr(s, "company_id") else body_company(code)))
    failures, checked = [], 0
    for row in body["parties"]:
        if row.get("ledger_error"):
            continue
        got, want = report_parts(row), dict(raw.get(row["party_id"], {}))
        if row["party_type"] == "lender":
            led = s.get(f"{BASE_URL}/api/ledgers/{row['party_id']}", params={"to_date": TODAY}, timeout=120).json()["summary"]
            want["interest"] = led["interest_accrued"] + want.get("opening_interest", 0)
        for key, value in got.items():
            checked += 1
            if round(value - want.get(key, 0)) != 0:
                failures.append(f"{row['party_name']} ({row['party_type']}) {key}: report {r2(value)} vs raw {r2(want.get(key, 0))}")
    return {"company": code, "checked": checked, "failures": failures, "grand_total": body["grand_total"],
            "incomplete": body.get("incomplete_parties")}


def body_company(code):
    return asyncio.get_event_loop().run_until_complete(db.companies.find_one({"code": code}, {"_id": 0, "id": 1}))["id"]


if __name__ == "__main__":
    out = []
    for code in (sys.argv[1:] or OWNERS):
        res = check(code)
        out.append(res)
        print(code, "checked", res["checked"], "fail", len(res["failures"]), "incomplete", [i["party_name"] for i in res["incomplete"] or []])
        for f in res["failures"][:20]:
            print("   ", f)
    json.dump(out, open('/app/test_reports/batch2/cs_source_tie.json', 'w'), indent=1)
