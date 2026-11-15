"""Batch2 · Sites step — Q06 Site Money Snapshot + E02 Site-wise Comparison, FU1750 GET-only tie.

Every site figure is tied for several windows and site scopes against:
  1. raw native Mongo rows (independent sums: bills, slips, wallet, receipts, loans, FD, P2, payments …);
  2. E02 (same cost population) and C5 loan-interest report (interest by loan site);
  3. Q16 company money (site-attributed bank movements) and V41 outstanding positions (cutoff balances).
Paise tolerance (interest ₹0.05: monthly vs period rounding). Every mismatch is listed expected vs got.
"""
import asyncio
import json
import sys
from collections import defaultdict
from datetime import date

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from dbq import db  # noqa: E402

TODAY = date.today().isoformat()
A, B, OFFICE = "784cea58-f95f-4a1a-9ecb-b02c01269803", "773bec4c-ef2f-417a-a70d-353efdfb07d7", "6d725437-a17e-4b13-b815-eecf8ae6efb2"
WINDOWS = [("2000-01-01", TODAY), ("2026-04-01", TODAY), ("2026-01-01", "2026-01-31"), ("2026-03-06", "2026-03-17"),
           ("2026-04-11", "2026-04-17"), ("2026-07-01", "2026-09-30"), ("2026-09-01", "2026-09-07"), ("2025-04-01", "2026-03-31")]
SCOPES = [None, A, B, f"{A},{B}", OFFICE]
PAYABLE_TYPES = {"supplier", "labour_contractor", "subcontractor", "government", "bank"}  # govt/bank settle bills like suppliers (user rule 2026-11-15)
MIRRORS = {"salary", "salary_payout_reversal", "loan", "staff_advance", "staff_advance_refund", "staff_advance_refund_reversal"}
PAYABLE = {"supplier_current": "trade_payable", "supplier_retention": "trade_payable", "supplier_withholding": "tax_withheld_payable",
           "salary_payable": "salary_payable", "loan_principal": "loan_payable", "loan_interest_due": "loan_payable",
           "loan_interest_accrued_not_due": "loan_payable", "p2_excess_refundable": "p2_refundable"}
RECEIVABLE = {"earned_receipt_recoverables": "client_receivable", "staff_advance": "staff_advance_receivable",
              "salary_overpayment": "staff_advance_receivable", "supplier_unapplied_advance": "supplier_advance_receivable",
              "prepaid_loan_interest": "prepaid_interest", "p2_net_receivable": "p2_receivable"}


def inside(day, start, end):
    return bool(day) and start <= day <= end


async def raw(cid):
    names = ("bills", "payments", "expenses", "salary_slips", "salary_payments", "roznamcha_expenses", "govt_receipts",
             "other_income", "p2_deals", "p2_receipts", "p2_expenses", "loan_disbursements_v2", "loans_v2", "fd_master", "fd_cash_movements",
             "bill_withholding_remittances", "bg_charges", "bg_expenses", "loan_payments_v2")
    rows = await asyncio.gather(*[db[n].find({"company_id": cid, "is_deleted": {"$ne": True}}, {"_id": 0}).to_list(None) for n in names])
    return dict(zip(names, rows))


def expected(src, start, end):
    """Independent per-site cost and money from raw rows (positive money = normal direction)."""
    cost, money = defaultdict(lambda: defaultdict(float)), defaultdict(lambda: defaultdict(float))
    for b in src["bills"]:
        if inside(b["bill_date"], start, end) and b.get("bill_type") != "site_transfer_bill":
            cost[b["site_id"]]["bill_cost"] += b.get("grand_total", b.get("total_amount", 0))
    for s in src["salary_slips"]:
        if s.get("financial_contract_version") == 2 and inside(s.get("salary_date"), start, end):
            for share in s.get("site_costs") or []:
                cost[share["site_id"]]["salary_cost"] += share["cost"]
    for w in src["roznamcha_expenses"]:
        if inside(w.get("entry_date") or w.get("expense_date"), start, end):
            cost[w["site_id"]]["other_cost"] += w["amount"]
            money[w["site_id"]]["site_expenses_paid"] += w["amount"]
    for g in src["govt_receipts"]:
        if inside(g["receipt_date"], start, end):
            ded = g.get("deduction_expense")
            cost[g["site_id"]]["other_cost"] += ded if ded is not None else sum(g.get(k, 0) or 0 for k in ("tds_deduction", "gst_deduction", "other_deduction"))
            money[g["site_id"]]["client_received"] += g.get("net_amount", 0)
    for f in src["fd_cash_movements"]:
        if inside(f["movement_date"], start, end):
            cost[f["site_id"]]["other_cost"] += f.get("principal_loss", 0)
            money[f["site_id"]]["fd_returned"] += f.get("amount", 0)
    for p in src["p2_expenses"]:  # dated Office commission postings incl. cancellation contras
        if inside(p.get("expense_date"), start, end):
            cost[p["site_id"]]["other_cost"] += p["amount"]
    for e in src["expenses"]:
        if inside(e["expense_date"], start, end) and e.get("expense_type") != "salary":
            cost[e["site_id"]]["other_cost"] += e["amount"]
        if inside(e["expense_date"], start, end):
            money[e["site_id"]]["site_expenses_paid"] += e["amount"]
    for b in src["bg_expenses"]:
        if inside(b["expense_date"], start, end):
            cost[b["site_id"]]["other_cost"] += b["amount"]
    slip_costs = {s["id"]: s.get("site_costs") or [] for s in src["salary_slips"]}
    salary_ids = set()
    for p in src["payments"]:
        if not inside(p["payment_date"], start, end):
            continue
        module = p.get("source_module")
        if (p.get("party_type") not in PAYABLE_TYPES and module not in MIRRORS and not p.get("source_expense_id")
                and p.get("cost_basis") != "liability_settlement"):
            cost[p["site_id"]]["other_cost"] += p["amount"]
        if p.get("source_salary_payment_id"):
            salary_ids.add(p["source_salary_payment_id"])
            continue
        family = ("salary_paid" if module in ("salary", "salary_payout_reversal") else
                  "staff_advance_paid" if module and module.startswith("staff_advance") else
                  "loan_repaid" if module == "loan" else "trade_paid" if p.get("party_type") in PAYABLE_TYPES else "other_paid")
        money[p["site_id"]][family] += p["amount"]
    for sp in src["salary_payments"]:
        if not inside(sp["payment_date"], start, end):
            continue
        shares = sp.get("site_costs") or slip_costs.get(sp.get("slip_id")) or []
        for x in shares:
            money[x["site_id"]]["salary_paid"] += sp["amount"] * x["allocation_pct"] / 100
    for t in src["bill_withholding_remittances"]:
        if inside(t["remittance_date"], start, end):
            money[t["site_id"]]["tax_remitted"] += t["amount"]
    for f in src["fd_master"]:
        if inside(f["start_date"], start, end) and f.get("funding_basis") not in ("record_only", "opening_balance"):
            money[f["site_id"]]["fd_invested"] += f["principal_amount"]
    loan_site = {loan["id"]: loan.get("site_id") for loan in src["loans_v2"]}
    for d in src["loan_disbursements_v2"]:
        if inside(d["date"], start, end):
            money[loan_site[d["loan_id"]]]["loan_drawn"] += d["amount"]
    for o in src["other_income"]:
        if inside(o["income_date"], start, end) and o.get("auto_source") != "fd_interest":
            money[o["site_id"]]["other_income_received"] += o.get("total_amount", 0)
    deal_site = {d["id"]: d.get("office_site_id") or d.get("site_id") for d in src["p2_deals"]}
    for r in src["p2_receipts"]:
        if inside(r["receipt_date"], start, end):
            money[deal_site.get(r["p2_deal_id"])]["p2_collected"] += r["amount_received"]
    return cost, money


def close(a, b, tol=0.011):
    return abs((a or 0) - (b or 0)) <= tol


def run(s, src, start, end, scope, failures, counters):
    params = {"date_from": start, "date_to": end, **({"site_ids": scope} if scope else {})}
    q06 = s.get(f"{BASE_URL}/api/simple-reports/sites/money-snapshot", params=params, timeout=180)
    e02 = s.get(f"{BASE_URL}/api/expense-reports/by-site", params={"date_from": start, "date_to": end, **({"sites": scope} if scope else {})}, timeout=180)
    tag = f"{start}..{end} scope={scope and ','.join(x[:4] for x in scope.split(','))}"
    if q06.status_code != 200 or e02.status_code != 200:
        failures.append(f"{tag}: HTTP Q06 {q06.status_code} E02 {e02.status_code} {q06.text[:200]}")
        return
    sec = q06.json()["sections"]
    rows = {r["site_id"]: r for r in sec["sites"]}
    allowed = set(scope.split(",")) if scope else {A, B, OFFICE, "043c81f8-38ac-4a8a-b99a-c4312b2f4244"}
    if set(rows) - allowed:
        failures.append(f"{tag}: rows outside scope {set(rows) - allowed}")
    cost, money = expected(src, start, end)
    e02_rows = {r["site_id"]: r for r in e02.json()["by_site"]}
    for sid in allowed:
        got = rows.get(sid, {})
        exp_cost = cost.get(sid, {})
        e = e02_rows.get(sid, {})
        checks = [("E02 total", e.get("total", 0), got.get("total_cost", 0)), ("E02 bills", e.get("supplier_bills", 0), got.get("bill_cost", 0)),
                  ("E02 salary", e.get("salary", 0), got.get("salary_cost", 0)), ("E02 interest", e.get("interest", 0), got.get("interest_cost", 0)),
                  ("raw bills", exp_cost.get("bill_cost", 0), got.get("bill_cost", 0)), ("raw salary", exp_cost.get("salary_cost", 0), got.get("salary_cost", 0)),
                  ("raw other cost", exp_cost.get("other_cost", 0), got.get("other_cost", 0))]
        if e.get("payments", 0) < 0:
            failures.append(f"{tag} {sid[:4]}: E02 negative independent payments {e['payments']} (mirror leak)")
        for family in ("trade_paid", "salary_paid", "staff_advance_paid", "loan_repaid", "tax_remitted", "site_expenses_paid", "fd_invested",
                       "other_paid", "client_received", "other_income_received", "p2_collected", "loan_drawn", "fd_returned"):
            checks.append((f"raw {family}", money.get(sid, {}).get(family, 0), got.get(family, 0)))
        checks.append(("in = Σ families", sum(got.get(k, 0) for k in ("client_received", "other_income_received", "p2_collected", "loan_drawn", "fd_returned")), got.get("money_received", 0)))
        checks.append(("net = in − out", got.get("money_received", 0) - got.get("money_paid", 0), got.get("net_money_movement", 0)))
        for name, want, have in checks:
            counters["checks"] += 1
            if not close(want, have, 0.03 if "salary_paid" in name else 0.011):
                failures.append(f"{tag} {sid[:4]} {name}: expected {round(want, 2)} got {have}")
    summary = sec["summary"]
    for col in ("total_cost", "money_received", "money_paid", "total_payables", "total_receivables"):
        counters["checks"] += 1
        if not close(sum(r[col] for r in sec["sites"]), summary[col]):
            failures.append(f"{tag} summary {col} != Σ rows")
    return sec


def tie_interest(s, src, start, end, failures, counters):
    if start < "2026-01-01":
        start = "2026-01-01"
    c5 = s.get(f"{BASE_URL}/api/source-reports/loan-interest", params={"from_date": start, "to_date": end, "limit": 50}, timeout=120).json()
    q06 = s.get(f"{BASE_URL}/api/simple-reports/sites/money-snapshot", params={"date_from": start, "date_to": end}, timeout=180).json()["sections"]["sites"]
    by = defaultdict(float)
    for r in c5["rows"]:
        by[r["site_id"]] += r["period_interest_cost"]
    for r in q06:
        counters["checks"] += 1
        if not close(by.get(r["site_id"], 0), r["interest_cost"], 0.05):
            failures.append(f"interest {start}..{end} {r['site']}: C5 {round(by.get(r['site_id'], 0), 2)} vs Q06 {r['interest_cost']}")


def tie_bank_positions(s, start, end, failures, counters):
    """Bank-mode money equals Q16 site-attributed bank movements (company and A+B scopes, which hold whole payroll slips)."""
    for scope in (None, f"{A},{B}"):
        params = {"date_from": start, "date_to": end, **({"site_ids": scope} if scope else {})}
        q16 = s.get(f"{BASE_URL}/api/simple-reports/company/money-summary", params=params, timeout=180).json()["sections"]
        q06 = s.get(f"{BASE_URL}/api/simple-reports/sites/money-snapshot", params=params, timeout=180).json()["sections"]["summary"]
        banks = q16["bank_positions"]
        net = sum(b["total_credit"] - b["total_debit"] for b in banks)
        counters["checks"] += 1
        if not close(net, q06["bank_received"] - q06["bank_paid"]):
            failures.append(f"bank {start}..{end} scope={scope and 'A+B'}: Q16 net {round(net, 2)} vs Q06 bank net {round(q06['bank_received'] - q06['bank_paid'], 2)}")


def tie_positions(s, end, failures, counters):
    v41 = s.get(f"{BASE_URL}/api/reports/parties/outstanding-summary", params={"to_date": end}, timeout=180).json()["sections"]
    want = defaultdict(lambda: defaultdict(float))
    for section, families, total in (("payables", PAYABLE, "total_payables"), ("receivables", RECEIVABLE, "total_receivables")):
        for r in v41[section]:
            want[r["site_id"]][families[r["family"]]] += r["amount"]
            want[r["site_id"]][total] += r["amount"]
    for scope in SCOPES:
        q06 = s.get(f"{BASE_URL}/api/simple-reports/sites/money-snapshot", params={"date_to": end, **({"site_ids": scope} if scope else {})}, timeout=180).json()["sections"]["sites"]
        for row in q06:
            for col, value in want.get(row["site_id"], {}).items():
                counters["checks"] += 1
                if not close(value, row[col]):
                    failures.append(f"positions {end} scope={scope and scope[:4]} {row['site']} {col}: V41 {round(value, 2)} vs Q06 {row[col]}")


def main():
    cid = asyncio.get_event_loop().run_until_complete(db.companies.find_one({"code": "FU1750"}, {"_id": 0, "id": 1}))["id"]
    src = asyncio.get_event_loop().run_until_complete(raw(cid))
    s = login_session("FU1750", "9017532522")
    failures, counters = [], {"checks": 0}
    for start, end in WINDOWS:
        for scope in SCOPES:
            run(s, src, start, end, scope, failures, counters)
        tie_interest(s, src, start, end, failures, counters)
        tie_bank_positions(s, start, end, failures, counters)
        print(start, end, "failures so far", len(failures), flush=True)
    for cutoff in ("2026-01-31", "2026-03-31", "2026-04-17", "2026-08-31", TODAY):
        tie_positions(s, cutoff, failures, counters)
    out = {"windows": WINDOWS, "scopes": SCOPES, "checks": counters["checks"], "failures": failures}
    json.dump(out, open('/app/test_reports/batch2/site_tie.json', 'w'), indent=1)
    print("checks", counters["checks"], "failures", len(failures))
    for f in failures[:60]:
        print("  ", f)


if __name__ == "__main__":
    main()
