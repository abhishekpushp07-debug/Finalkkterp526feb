"""Phase 71 (test-side doc maker): REPORTS-REVIEW.md Bills / Payments / Parties section (group 71), same method as
review70.py (app hero rule unchanged; weak picks → WEBSITE-FINAL "needs hero hint" PRIORITY).
usage: python3 scripts/p71/review71.py → /tmp/p71/review.md, /tmp/p71/weak.json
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

POS = ["quick.people.labour-subcontract", "quick.payments.due-vs-paid", "full.parties.supplier-analysis", "full.parties.subcontractor-analysis", "full.parties.labour-contractor-analysis", "quick.suppliers.due-summary"]
PAGE = {
    **{r: ("no", "first tiles are the population / basis text or the opening figures; payable now / net position come much later") for r in POS},
    "subcontract.report": ("partly", "Subcontract ki kimat first; Payable now / Subcontractor balance are in the 2nd tile block"),
    "subcontract.cards": ("n/a", "a list of works (counts), no money figure"),
    "register.bills": ("partly", "Count first; Total Amount 2nd, Outstanding in the 2nd block"),
    "register.payments": ("partly", "Count first; Total Amount (net paid) 2nd"),
    "register.challans": ("partly", "Count first; To bill in the 2nd block"),
    "full.parties.credit-analysis": ("partly", "They owe us first; We owe (the larger, payable side) 2nd"),
    "full.parties.rate-comparison": ("partly", "items compared (a count) first; paid above best rate 4th"),
    "full.operations.checking-status": ("partly", "Checked % first; the unchecked count / value later"),
    "quick.suppliers.transactions": ("no", "opening figures (0.00) first; the closing liability later"),
    "quick.people.party-summary": ("no", "“missing history count” (0) first; gross payables 2nd"),
    "quick.people.transactions": ("partly", "opening balance (0.00) first; closing balance 4th"),
    "full.operations.user-activity": ("n/a", "counts only (logins, changes)"),
    "audit-trail": ("n/a", "a line count only"),
    "full.operations.audit-trail": ("n/a", "counts only"),
}
B = {}
for r in POS:
    B.update({(r, "TABLE"): "net_position (or payable_now)", (r, "BY SUPPLIER SITE"): "net_position (or payable_now)", (r, "INVOICE POSITIONS"): "outstanding_amount (or payable_now)"})
for r in ["register.payments", "full.financial.payments-analysis", "quick.payments.summary", "quick.payments.by-bank", "quick.payments.by-party-type", "full.parties.payment-history"]:
    for t in ("Bank-wise", "By Payment Type", "By Mode", "By Party", "By Site", "By Bank", "By Party Type"):
        B[(r, t)] = "amount (net paid; paid_amount is before reversals)"
B.update({
    ("subcontract.report", "1 sub"): "payable (or balance)", ("full.operations.mismatch-report", "Mismatched"): "difference_amount",
    ("full.operations.mismatch-report", "Part billed"): "remaining_amount", ("full.operations.mismatch-report", "Not billed"): "remaining_amount",
    ("register.other-income", "Other income entries"): "amount", ("register.other-income", "By income source"): "amount", ("register.other-income", "By site"): "amount",
    ("full.financial.bills-analysis", "Top Bills"): "amount (invoice)", ("full.financial.bills-analysis", "Bills ("): "amount (invoice)",
    ("full.parties.rate-comparison", "Comparisons"): "spread_pct", ("full.parties.rate-comparison", "Supplier Rates"): "paid_above_best", ("full.parties.rate-comparison", "Fees And"): "paid_above_best",
    ("full.operations.checking-status", "By entry type"): "pending_amount", ("full.operations.checking-status", "By site"): "pending_amount", ("full.operations.checking-status", "Month by"): "pending_amount",
    ("quick.suppliers.transactions", "Transactions"): "supplier_liability (or payable_now)", ("quick.people.transactions", "Parties"): "closing_balance",
    ("quick.people.transactions", "Transactions"): "party_balance", ("owner-alerts", "Alerts"): "amount_new (what the entry says now)",
    ("full.operations.kpi-dashboard", "Month by"): "net_profit", ("full.operations.kpi-dashboard", "By site"): "net_profit",
})


def rows(shots, weak):
    review70.BETTER = B
    out = []
    for n, (g, _, rid, name, kind, parent) in enumerate([x for x in screens() if x[0] == 71], 1):
        key, body = variants(rid)[0]
        hero, why = page_hero(body)
        first, reason = PAGE.get(rid, ("yes", "the total / value / due as the website puts it first"))
        tiles = sum(len(b["items"]) for b in body["blocks"] if b["type"] == "tiles")
        out.append(f"| {n} | `{rid}`{' (view)' if kind == 'view' else ''} | {hero} | {why} | {first}: {reason} | {tables(rid, body, weak)} | {fixes(rid, shots, tiles)} |")
    return out


if __name__ == "__main__":
    weak = []
    body = rows(json.load(open("/tmp/p71/shots.json")), weak)
    head = ["## Bills / Payments / Parties (Phase 71)", "",
            "Same method as Finance (Phase 70): recorded answers (ST7301 owner, website asleep), pictures light + dark 360×740 in `reports-check/review71/`. "
            "Hero = first figure on the page (website headline, else first tile); card hero = first money column (the website sends no hint). ✗ = weak → WEBSITE-FINAL “needs hero hint” PRIORITY.", "",
            "| # | Report | Hero shown | Why | Owner reads it first? | Card hero per table | Fixed (shared renderer) |", "|---|---|---|---|---|---|---|"]
    open("/tmp/p71/review.md", "w").write("\n".join(head + body) + "\n")
    json.dump(weak, open("/tmp/p71/weak.json", "w"), indent=1, ensure_ascii=False)
    print(len(body), "rows", len(weak), "weak", len({w[0] for w in weak}), "reports")
