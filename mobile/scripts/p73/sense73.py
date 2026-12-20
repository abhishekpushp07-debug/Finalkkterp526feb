"""Phase 73 sense checks (test-side only, read-only, never shipped; REQ-1122/1123) on group 73
(Labour / Salary / Wallet / Kharch / P2 / Govt). Phase 70 checks (total = sum of lines; opening + in − out = closing) +
the Phase 71 row / tile machinery with this group's specs (salary and advance formulas as the Staff Salary & Advance
note states them, wallet flows, TDS cut − deposited = to deposit, kharcha splits, P2 receivable / pending, PC, CTC).
usage: python3 scripts/p73/sense73.py → /tmp/p73/sense.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("p70", "p71"):
    sys.path.insert(0, os.path.join(HERE, "..", p))
sys.path.insert(0, HERE)
import sense71  # noqa: E402
from sense70 import OUT, flows, note, totals, variants  # noqa: E402
from snap70 import screens  # noqa: E402

P, M = 1, -1
COST = ["supplier_bills", "payments", "daily_kharch", "salary", "wallet", "commission", "bg_charges", "government", "fd_loss", "interest"]
ROWS = [
    ("opening salary due + entitlement − recovered − paid = closing salary due", [("opening_salary_net", P), ("period_entitlement", P), ("period_recovered", M), ("period_paid", M)], "salary_due"),
    ("opening advance + given − settled = advance outstanding", [("opening_advance", P), ("period_advance_given", P), ("period_advance_settled", M)], "advance_pending"),
    ("salary due − advance pending = combined net", [("salary_due", P), ("advance_pending", M)], "combined_net"),
    ("opening + arrears + entitlement − paid = closing salary", [("opening_salary_balance", P), ("opening_arrears_introduced", P), ("period_salary_entitlement_change", P), ("period_salary_paid", M)], "balance"),
    ("salary balance − advance outstanding = combined", [("balance", P), ("advance_outstanding", M)], "combined_balance"),
    ("net salary − paid = balance", [("net_salary", P), ("paid", M)], "balance"),
    ("gross − employee deductions − advance recovered = net payable", [("gross", P), ("employee_deductions", M), ("advance_recovered", M)], "net_payable"),
    ("net payable − paid through cutoff = residual due", [("net_payable", P), ("paid_through_cutoff", M)], "residual_due"),
    ("entitlement − advance recovered − paid = salary due", [("entitlement", P), ("advance_recovered", M), ("paid_through_cutoff", M)], "salary_due"),
    ("gross + employer PF + employer ESI = CTC", [("gross", P), ("employer_pf", P), ("employer_esi", P)], "ctc"),
    ("gross salary cost + employer PF + employer ESI = CTC", [("gross_salary_cost", P), ("employer_pf", P), ("employer_esi", P)], "ctc"),
    ("bill TDS + payment TDS + salary TDS = TDS", [("bill_tds", P), ("payment_tds", P), ("salary_tds", P)], "tds"),
    ("opening + TDS − deposited = to deposit", [("opening", P), ("tds", P), ("deposited", M)], "to_deposit"),
    ("gross spent + reversed = net spent", [("gross_spent", P), ("reversed", P)], "net_spent"),
    ("bill − commission = net receivable", [("bill_amount", P), ("commission", M)], "net_receivable"),
    ("net receivable − received = pending", [("net_receivable", P), ("received", M)], "pending"),
    ("cost kinds add up to total", [(k, P) for k in COST], "total"),
    ("daily kharch + wallet spend = total", [("daily_kharch", P), ("wallet_spend", P)], "total"),
    ("fees + GST = amount", [("fees", P), ("gst", P)], "amount"),
    ("cost − cash = difference", [("cost", P), ("cash", M)], "difference"),
]
TILES = [
    ("Opening + Aaya − Gaya = Closing balance", [("Opening", P), ("Aaya (credit)", P), ("Gaya (debit)", M)], "Closing balance"),
    ("Salary entitled − Paid (net) = Salary payable", [("Salary entitled", P), ("Paid (net)", M)], "Salary payable"),
    ("Salary payable − Advance outstanding = Closing balance", [("Salary payable", P), ("Advance outstanding", M)], "Closing balance"),
    ("Gross − Employee deductions − Advance recovered = Net payable", [("Gross", P), ("Employee deductions", M), ("Advance recovered", M)], "Net payable"),
    ("Salary TDS cut − deposited = to deposit", [("Salary TDS cut", P), ("Salary TDS deposited", M)], "Salary TDS to deposit"),
    ("Payouts + Reversals = Total Amount", [("Payouts", P), ("Reversals", P)], "Total Amount"),
    ("Salary due (cumulative) − Salary paid = Closing due", [("Salary due (cumulative)", P), ("Salary paid", M)], "Closing due"),
    ("total salary due − total advance pending = combined net", [("total salary due", P), ("total advance pending", M)], "combined net"),
    ("Gross salary + Employer PF + Employer ESI = Total CTC", [("Gross salary", P), ("Employer PF", P), ("Employer ESI", P)], "Total CTC"),
    ("Individual TDS cut − deposited = to deposit", [("Individual TDS cut", P), ("Individual TDS deposited", M)], "Individual TDS to deposit"),
    ("opening + withheld − deposited = still to deposit (bills)", [("Opening Individual TDS due", P), ("Individual TDS withheld on bills", P), ("Individual TDS deposited", M)], "Individual TDS still to deposit"),
    ("Net Receivable − Received = Pending", [("Net Receivable", P), ("Received", M)], "Pending"),
    ("Opening + New Entitlement + Adjustments − Collections = Closing", [("Opening Signed Position", P), ("New Entitlement", P), ("Entitlement Adjustments", P), ("Actual Collections", M)], "Closing Signed Position"),
    ("gross spent + reversed = net spent", [("gross spent", P), ("reversed", P)], "net spent"),
    ("checked + unchecked amount = net spent", [("checked amount", P), ("unchecked amount", P)], "net spent"),
    ("Daily Kharch + Wallet Spend = Kharch total", [("Daily Kharch", P), ("Wallet Spend", P)], "Kharch total"),
    ("Fees + GST = Kul (dena hai)", [("Fees", P), ("GST", P)], "Kul (dena hai)"),
    ("Rakam − Bill bana = Bill baaki", [("Rakam", P), ("Bill bana", M)], "Bill baaki"),
    ("Kul kaam ki rakam − Bill bana = Bill baaki", [("Kul kaam ki rakam", P), ("Bill bana", M)], "Bill baaki"),
    ("Cash + Cash nahi = PC total", [("Cash", P), ("Cash nahi", P)], "PC total"),
    ("Total cost − Money out for costs = Cost − cash", [("Total cost (accrual)", P), ("Money out for costs", M)], "Cost − cash"),
    ("Money out for costs + not cost = Total money out", [("Money out for costs", P), ("Money out that is not cost", P)], "Total money out"),
    ("Largest + All other = Total cost", [("Largest entries (by size)", P), ("All other entries (incl. minus rows)", P)], "Total cost"),
    ("Checked + Not yet checked + Rejected = Total cost", [("Checked", P), ("Not yet checked", P), ("Rejected (still cost)", P)], "Total cost"),
    ("cost kinds add up to Total cost", [(k, P) for k in ("Bills", "Independent payments", "Salary (earned)", "P2 commission", "BG charges", "Govt deductions", "Loan interest")], "Total cost"),
]


def group73():
    sense71.ROW_DUES, sense71.TILE_DUES = ROWS, TILES
    for g, _, rid, *_ in screens():
        if g != 73:
            continue
        for key, body in variants(rid)[:1]:
            who = key[len("/reports/"):]
            totals(who, key, body)
            flows(who, body)
            sense71.row_dues(who, body)
            sense71.tile_dues(who, body)


if __name__ == "__main__":
    group73()
    import cross73  # noqa: E402

    cross73.run(note)
    os.makedirs("/tmp/p73", exist_ok=True)
    json.dump(OUT, open("/tmp/p73/sense.json", "w"), indent=1, ensure_ascii=False)
    from collections import Counter

    print(Counter(o["result"] for o in OUT), "reports", len({o["report"] for o in OUT}))
    for o in OUT:
        if o["result"] in ("fail", "info"):
            print(o["result"].upper(), o["report"][:50], "|", o["block"][:30], "|", o["check"][:46], "|", o["figures"][:330])
