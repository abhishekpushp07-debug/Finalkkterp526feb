"""Phase 73 (test-side doc maker): REPORTS-REVIEW.md Labour / Salary / Wallet / Kharch / P2 / Govt section (group 73),
same method as review70.py … review72.py (app hero rule unchanged; weak picks → WEBSITE-FINAL "needs hero hint" PRIORITY).
usage: python3 scripts/p73/review73.py → /tmp/p73/review.md, /tmp/p73/weak.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "p70"))
import review70  # noqa: E402
from review70 import fixes, page_hero, tables  # noqa: E402
from sense70 import variants  # noqa: E402
from snap70 import screens  # noqa: E402

CNT = {"p2.deal-summary": "Pending 6th", "p2.pending": "Total Pending 2nd", "tds-register": "to deposit 3rd", "register.salary": "Net payable 9th",
       "register.fee": "Kul (dena hai) 4th", "register.kiraya": "Bill baaki 3rd", "register.trip": "Bill baaki 3rd", "register.roznamcha": "Total Amount 2nd",
       "register.p2-deals": "Total Amount 2nd", "roznamcha.wallet-balances": "total balance 2nd", "roznamcha.transfers-summary": "total balance 2nd",
       "roznamcha.site-expenses": "net spent 4th", "roznamcha.staff-expenses": "net spent 4th", "roznamcha.pending-expenses": "unchecked amount 8th",
       "salary.site-cost-summary": "Due 6th", "salary.staff-ledger-summary": "Closing due 4th", "salary.payment-status": "Arrears due 6th (no money tile before it)",
       "register.salary-payments": "Total Amount 2nd"}
PAGE = {**{r: ("partly", f"a count first; {w}") for r, w in CNT.items()},
        "p2.party-statement": ("n/a", "choice-first (a party); no recorded answer with a party"),
        "quick.people.staff-advance": ("no", "the 481-line table comes before the tiles; total salary due is a late tile"),
        "wallet-ledger": ("partly", "Opening first; Closing balance 5th"), "staff-ledger": ("partly", "Salary entitled first; Closing balance 5th (Status DUE 6th)")}
B = {(r, t): "total" for r in ("register.other-expenses", "expense.summary", "expense.by-site", "expense.monthly-trend", "expense.by-party", "expense.daily")
     for t in ("By site", "By month", "By party", "By day")}
B.update({(r, "By cost type"): "amount" for r in ("register.other-expenses", "expense.summary", "expense.by-site", "expense.by-category", "expense.monthly-trend", "expense.top-expenses", "expense.by-party")})
B.update({(r, "Reconciliation"): "closing" for r in ("roznamcha.wallet-balances", "roznamcha.transfers-summary")})
B.update({(r, "Sites"): "net_spent" for r in ("roznamcha.site-expenses", "roznamcha.pending-expenses")})
B.update({
    ("p2.deal-summary", "80 records"): "pending", ("p2.pending", "50 records"): "pending", ("tds-register", "All individuals"): "to_deposit",
    ("tax-summary", "GST on purchase"): "document_tax", ("register.salary", "Every payslip"): "residual_due (or net_payable)",
    ("register.kiraya", "Kiraya"): "amount", ("register.trip", "Trip"): "amount", ("register.fee", "Fee"): "amount",
    ("roznamcha.wallet-balances", "Breakdown"): "current_balance", ("salary.site-cost-summary", "Sites"): "salary_due",
    ("salary.staff-ledger-summary", "Staff"): "balance", ("salary.payment-status", "Salary Slips"): "balance", ("salary.payment-status", "Opening Arrears"): "balance",
    ("quick.people.staff-advance", "TABLE"): "salary_due (or combined_net)", ("category-kharch", "Categories"): "total",
    ("wallet-ledger", "Entries"): "balance", ("staff-ledger", "Entries"): "balance",
    ("register.govt-receipts", "Receipt positions"): "recorded_net", ("full.financial.receipts-analysis", "Receipt positions"): "recorded_net",
})


def rows(shots, weak):
    review70.BETTER = B
    out = []
    for n, (g, _, rid, name, kind, parent) in enumerate([x for x in screens() if x[0] == 73], 1):
        key, body = variants(rid)[0]
        hero, why = page_hero(body)
        first, reason = PAGE.get(rid, ("yes", "the total / due / balance as the website puts it first"))
        tiles = sum(len(b["items"]) for b in body["blocks"] if b["type"] == "tiles")
        out.append(f"| {n} | `{rid}`{' (view)' if kind == 'view' else ''} | {hero} | {why} | {first}: {reason} | {tables(rid, body, weak)} | {fixes(rid, shots, tiles)} |")
    return out


if __name__ == "__main__":
    weak = []
    body = rows(json.load(open("/tmp/p73/shots.json")), weak)
    head = ["## Labour / Salary / Wallet / Kharch / P2 / Govt (Phase 73)", "",
            "Same method as Phases 70–72: recorded answers (ST7301 owner, website asleep), pictures light + dark 360×740 in `reports-check/review73/`. "
            "Hero = first figure on the page (website headline, else first tile); card hero = first money column (the website sends no hint). ✗ = weak → WEBSITE-FINAL “needs hero hint” PRIORITY.", "",
            "| # | Report | Hero shown | Why | Owner reads it first? | Card hero per table | Fixed (shared renderer) |", "|---|---|---|---|---|---|---|"]
    open("/tmp/p73/review.md", "w").write("\n".join(head + body) + "\n")
    json.dump(weak, open("/tmp/p73/weak.json", "w"), indent=1, ensure_ascii=False)
    print(len(body), "rows", len(weak), "weak", len({w[0] for w in weak}), "reports")
