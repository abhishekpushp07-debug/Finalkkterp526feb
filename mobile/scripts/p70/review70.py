"""Phase 70 (test-side doc maker): REPORTS-REVIEW.md Finance section from the recorded answers, the picture probe
(/tmp/p70/shots.json) and the review notes below. The app's hero rule is unchanged (anatomy.ts); the notes only say
what an owner reads first and which website column would serve as hero (→ WEBSITE-FINAL "needs hero hint", PRIORITY).
usage: python3 scripts/p70/review70.py
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sense70 import variants  # noqa: E402
from snap70 import ROOT, screens  # noqa: E402

MONEY, FIG = {"money", "money2"}, {"money", "money2", "count", "qty", "number", "pct"}
# report → (owner reads first? yes / partly / no / n/a, why) about the page's first figure
PAGE = {
    "current-status": ("partly", "first tile is Recognised Income; the website's own headline Net Status comes after the Grand Total heading"),
    "company-insights": ("partly", "a 67-card dashboard in the website's section order; Net Profit / Total Expense sit in later sections"),
    "universal-report": ("n/a", "book maker: counts only, no money figure"),
    "cash-day-book": ("partly", "a day book: Cash aaya first; Closing (wallets) is the 7th tile"),
    "lender-statements": ("no", "the statement-status fact and the Loans count come before Closing owed"),
    "loan-interest": ("yes", "the report is about interest: Interest earned first; Closing principal 3rd"),
    "audit-book": ("yes", "CA view: Money paid / received in Audit"),
}
# (report, table title prefix) → the column an owner reads first, when the rule's pick is weak
BETTER = {
    ("total-party-dues", "Party types"): "dues", ("dues-advance-book", "Type-wise"): "dues",
    ("bank-book", "Bank book"): "balance (or the amount moved: credit / debit)", ("bank-book", "By bank"): "closing",
    ("loan-interest", "Loans on this page"): "closing_due", ("register.loans", "Loans as of"): "principal_outstanding",
    ("register.loans", "Repayments"): "amount_total", ("cash-day-book", "Wallet-wise"): "closing",
    ("ledger", "Transactions"): "balance (or the amount moved: debit / credit)", ("lender-statements", "Loans"): "closing",
    ("register.fd-bg", "Fixed deposits"): "funded_principal_remaining", ("register.fd-bg", "Bank guarantees"): "active_exposure",
    ("fdbg.fd-summary", "Positions"): "funded_principal_remaining", ("fdbg.fd-ledger", "Positions"): "funded_principal_remaining",
    ("fdbg.fd-maturity", "Open FDs"): "funded_principal_remaining", ("fdbg.fd-bg-linked", "Which FD"): "active_exposure",
    ("fdbg.bg-summary", "Positions"): "active_exposure", ("fdbg.bg-charges", "Positions"): "active_exposure",
    ("full.financial.profitability", "By original site"): "net_profit", ("full.financial.profitability", "By month"): "net_profit",
    ("full.financial.bank-reconciliation", "Bank-wise"): "balance", ("quick.company.money-summary", "Every bank"): "closing",
    ("quick.company.gross-profit", "By original site"): "gross_profit", ("quick.company.net-profit", "By original site"): "net_profit",
    ("quick.company.where-money-went", "Money out by purpose"): "amount", ("quick.company.where-money-went", "Every bank"): "closing",
    ("quick.company.cashflow", "Every bank"): "closing", ("quick.company.cashflow", "Money in by purpose"): "amount",
    ("quick.company.cashflow", "Money out by purpose"): "amount", ("full.financial.cash-flow", "Cash flow by group"): "net",
    ("full.financial.cash-flow", "By month"): "net", ("full.financial.cash-flow", "Every bank"): "closing",
    ("quick.company.detailed-analysis", "Insights site summary"): "status_value", ("outstanding.payables", "Parties"): "pending",
    ("outstanding.receivables", "Receivables"): "pending", ("outstanding.receivables", "Govt bills"): "pending",
}
FIXES = {"titleTwo": "long title on 2 lines (was cut)", "subFit": "period line fits (was cut)", "label3": "tile labels up to 3 lines (were cut)",
         "stacked": "long fact under its label (was squeezed right)", "countAlone": "“N cards open aage” left (was centred)"}


def card_hero(cols):
    under = {c.get("above") for c in cols if c.get("above")}
    shown = [c for c in cols if c["key"] not in under]
    main = next((c for c in shown if c["kind"] == "text"), shown[0] if shown else None)
    return next((c for c in shown if c["kind"] in MONEY and c is not main), None) or next((c for c in shown if c["kind"] in FIG and c is not main), None)


def page_hero(body):
    for b in body["blocks"]:
        if b["type"] == "headline":
            return f"headline “{b['label']}”", "website headline"
        if b["type"] == "tiles" and b["items"]:
            return f"tile “{b['items'][0]['label']}”", "first tile in website order"
    return "—", "no tiles / headline"


def tables(rid, body, weak):
    out = []
    for b in body["blocks"]:
        if b["type"] != "table":
            continue
        h = card_hero(b["columns"])
        better = next((v for (r, t), v in BETTER.items() if r == rid and b["title"].startswith(t)), None)
        if better:
            weak.append((rid, b["title"], h["key"] if h else None, better))
        out.append(f"{b['title'][:38]} → `{h['key'] if h else '—'}`" + (f" ✗ wants `{better}`" if better else " ✓"))
    return "<br>".join(out) or "—"


def fixes(rid, shots, tiles):
    f = (shots.get(rid) or {}).get("light", {}).get("fix") or {}
    out = [FIXES[k] for k in FIXES if f.get(k)] + (["tile row figures one size"] if tiles > 1 else [])
    return "; ".join(out) or "none needed"


def rows(shots, weak):
    out = []
    for n, (g, _, rid, name, kind, parent) in enumerate([x for x in screens() if x[0] == 70], 1):
        key, body = variants(rid)[-1]
        hero, why = page_hero(body)
        first, reason = PAGE.get(rid, ("yes", "balance / closing / due / profit / total, as the website puts it first"))
        tiles = sum(len(b["items"]) for b in body["blocks"] if b["type"] == "tiles")
        out.append(f"| {n} | `{rid}`{' (view)' if kind == 'view' else ''} | {hero} | {why} | {first}: {reason} | {tables(rid, body, weak)} | {fixes(rid, shots, tiles)} |")
    return out


if __name__ == "__main__":
    shots = json.load(open("/tmp/p70/shots.json"))
    weak = []
    lines = ["## Finance (Phase 70)", "",
             "Recorded answers (ST7301 owner, guide 5.6.0, website asleep), pictures light + dark 360×740 in `reports-check/review70/`. "
             "**Hero** = the first figure on the page (website headline, else the first tile, website order). **Card hero** = the figure each table line shows (rule: first money column, website order; the website sends no hero hint for columns). "
             "✗ = the rule's pick is not what an owner reads first → listed in WEBSITE-FINAL “needs hero hint”, PRIORITY; the app keeps its rule (no business choice).", "",
             "| # | Report | Hero shown | Why | Owner reads it first? | Card hero per table | Fixed (shared renderer) |", "|---|---|---|---|---|---|---|"]
    lines += rows(shots, weak)
    open("/tmp/p70/review.md", "w").write("\n".join(lines) + "\n")
    json.dump(weak, open("/tmp/p70/weak.json", "w"), indent=1, ensure_ascii=False)
    print(len(lines) - 6, "rows", len(weak), "weak card heroes")
