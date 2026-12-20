"""Phase 70 sense check 3 (test-side only): the same thing shows the same figure in two reports. Read-only.
Balances / positions are compared when both answers end on the same date; period figures only when start and end match.
"""
import re

from snap70 import answer
import snap70

ASOF, FLOW = "as of the end date", "for the period"
# thing, how it is compared, [(report, where)] — where: ("tile", label prefix) | ("rupee", tile label) | ("headline", label)
#   | ("row", table title prefix, match column, match text, column) | ("total", table title prefix, column)
SAME = [
    ("All banks · closing balance", ASOF, [("full.financial.bank-reconciliation", ("tile", "Closing balance (all banks)")), ("quick.company.money-summary", ("tile", "Bank"))]),
    ("Bank + cash · closing", ASOF, [("quick.company.money-summary", ("tile", "Bank + cash")), ("quick.company.cashflow", ("tile", "Closing (bank + cash)")), ("full.financial.cash-flow", ("tile", "Closing (bank + cash)"))]),
    ("Cash in wallets · closing", ASOF, [("quick.company.money-summary", ("tile", "Cash in wallets")), ("cash-day-book", ("tile", "Closing (wallets)")), ("roznamcha.wallet-balances", ("tile", "total balance"))]),
    ("Party dues (all parties)", ASOF, [("total-party-dues", ("tile", "Total Dues")), ("dues-advance-book", ("tile", "Kul Dues")), ("quick.people.party-summary", ("tile", "verified gross payables")), ("quick.company.money-summary", ("tile", "You owe"))]),
    ("Advance with parties", ASOF, [("total-party-dues", ("tile", "Advance with them")), ("dues-advance-book", ("tile", "Kul Advance"))]),
    ("Supplier dues", ASOF, [("total-party-dues", ("row", "Party types", "type", "Supplier", "dues")), ("company-insights", ("tile", "Dues — Supplier"))]),
    ("Owed to you", ASOF, [("quick.company.money-summary", ("tile", "Owed to you")), ("quick.people.party-summary", ("tile", "verified gross receivables"))]),
    ("Loan principal outstanding", ASOF, [("register.loans", ("tile", "Principal outstanding")), ("total-party-dues", ("tile", "Loan principal due")), ("loan-interest", ("tile", "Closing principal")), ("company-insights.loans", ("tile", "Outstanding"))]),
    ("FD principal (active FDs)", ASOF, [("register.fd-bg", ("tile", "FD principal (funded)")), ("fdbg.fd-summary", ("tile", "FD principal (funded)")), ("quick.company.money-summary", ("tile", "FD principal")), ("current-status", ("rupee", "Chalu FD")), ("company-insights", ("tile", "Active Fixed Deposits"))]),
    ("BG exposure (active BGs)", ASOF, [("register.fd-bg", ("tile", "Active BG exposure")), ("fdbg.bg-summary", ("tile", "Active BG exposure")), ("current-status", ("rupee", "Chalu BG")), ("company-insights", ("tile", "Active Bank Guarantees"))]),
    ("Net profit", FLOW, [("full.financial.profitability", ("tile", "Net profit")), ("quick.company.net-profit", ("tile", "Net profit")), ("company-insights", ("tile", "Net Profit (All Income")), ("quick.company.detailed-analysis", ("tile", "Insights net profit"))]),
    ("Gross profit", FLOW, [("full.financial.profitability", ("tile", "Gross profit")), ("quick.company.gross-profit", ("tile", "Gross profit"))]),
    ("Total expense", FLOW, [("current-status", ("tile", "Total Expense")), ("company-insights", ("tile", "Total Expense (Bills")), ("full.financial.profitability", ("tile", "Total cost")), ("expense.summary", ("tile", "Total cost")), ("company-insights.expenses", ("headline", "1. Total Expense"))]),
    ("Loan interest paid", FLOW, [("register.loans", ("tile", "Interest paid (byaaj")), ("company-insights", ("tile", "Interest Expense (Byaaj")), ("loan-interest", ("tile", "Interest cash paid"))]),
]
RUPEE = re.compile(r"₹([\d,]+\.\d\d)")


def tiles(body):
    return [t for bl in body["blocks"] if bl.get("type") == "tiles" for t in bl["items"]]


def find(body, where):
    kind = where[0]
    if kind in ("tile", "rupee"):
        t = next((t for t in tiles(body) if t["label"] == where[1]), None) or next((t for t in tiles(body) if t["label"].startswith(where[1])), None)
        if not t:
            return None
        if kind == "tile":
            return t["value"] if isinstance(t["value"], (int, float)) else None
        m = RUPEE.search(str(t["value"]))
        return float(m.group(1).replace(",", "")) if m else None
    if kind == "headline":
        h = next((b for b in body["blocks"] if b.get("type") == "headline" and b["label"].startswith(where[1])), None)
        return h and h["value"]
    tb = next((b for b in body["blocks"] if b.get("type") == "table" and b["title"].startswith(where[1])), None)
    if not tb:
        return None
    if kind == "total":
        return (tb.get("total") or {}).get(where[2])
    row = next((r for r in tb["rows"] if str(r.get(where[2], "")).lower() == where[3].lower()), None)
    return row and row.get(where[4])


def period(body):
    p = (body.get("applied") or {}).get("period") or {}
    return (p.get("from") if p.get("kind") == "range" else None, p.get("to"))


def same(thing, how, places, note, extra=""):
    got = []
    for rid, where in places:
        key, body = answer(rid) if isinstance(rid, str) else rid
        v = find(body, where) if body else None
        got.append((key[len("/reports/"):] if key else rid, v, period(body) if body else (None, None)))
    shown = [g for g in got if g[1] is not None]
    figs = " · ".join(f"`{r}` {v:,.2f} ({p[0] or 'start'}→{p[1]})" for r, v, p in shown)
    missing = [r for r, v, _ in got if v is None]
    span = (lambda p: p[1]) if how == ASOF else (lambda p: p)
    for i, (r, v, p) in enumerate(shown):
        # compared with the first earlier answer of the same period end (start too for period figures), else with the first one
        base = next((g for g in shown[:i] if span(g[2]) == span(p)), shown[0])
        if i == 0:
            continue
        comparable = span(base[2]) == span(p)
        ok = "pass" if abs(v - base[1]) <= 0.011 else ("fail" if comparable else "info")
        note(f"{base[0]} ↔ {r}", thing + extra, f"same figure ({how})", ok, figs if ok != "pass" else f"{base[1]:,.2f} both",
             None if ok == "pass" else round(v - base[1], 2))
    if missing:
        note(", ".join(missing), thing + extra, f"same figure ({how})", "n/a", "the website sends no such figure in: " + ", ".join(missing))


def banks(note):
    """Each recorded bank: Bank Book closing vs the Bank Reconciliation line vs the Money Summary wallet line; Current Status sends no bank figure."""
    for k, v in snap70.MANIFEST.items():
        if not k.startswith("/reports/bank-book?bank=") or "&" in k or v["status"] != 200:
            continue
        body = snap70.json.load(open(snap70.os.path.join(snap70.SNAP, v["file"])))["body"]
        name = body["applied"]["filters"][0]["text"]
        places = [((k, body), ("tile", "Closing balance")),
                  ("full.financial.bank-reconciliation", ("row", "Bank-wise", "bank_name", name, "balance")),
                  ("quick.company.money-summary", ("row", "Every bank", "account", name, "closing")),
                  ("current-status", ("tile", "Bank"))]
        same("Bank balance", ASOF, places, note, f" · {name}")


def run(note):
    banks(note)
    for thing, how, places in SAME:
        same(thing, how, places, note)
