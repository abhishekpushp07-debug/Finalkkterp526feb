"""Pipeline v4 Pocket 1: the app's Home = the owner's 35 big reports in 4 groups and his order (5.2: + the "Naye reports" box, naye.py); the rest of the first 50 under "Aur reports". Each line opens a report of the registry (with a starting filter for some); a line whose report is not built yet, or not in this person's rights, says so."""
from . import first50, registry


def line(report, name, query=None, also=None):
    return {"report": report, "name": name, "query": query or {}, "also": also or []}


# Checking on Home opens the app's own Checking flow (list -> open -> Check / Flag / Reject); counts by type = GET /checking `types`; rights = the website Checking list's.
CHECKING = {"report": None, "flow": "checking", "open": "/checking", "counts": "/checking", "name": "Checking", "query": {}, "also": [], "rights_of": "checking"}


HOME = [
    ("company", "Company Report aur Current Insights", [
        line("current-status", "Company Report (Current Status)"),
        line("company-insights", "Company Insights"),
        line("company-insights.drill", "Profit (Gross aur Net)", {"type": "profit_net"}, [{"name": "Gross Profit", "query": {"type": "profit_gross"}}]),
        line("total-party-dues", "Total Party Dues"),
        line("company-insights.suppliers", "Concurrent Supplier Report"),
        line("company-insights.parties", "Concurrent Party (Except Suppliers)"),
        line("company-insights.site-suppliers", "Concurrent Site Report"),
        line("company-insights.site-parties", "Concurrent Party Report (Site-wise)"),
        line("company-insights.loans", "Loan Aggregate Report"),
        line("company-insights.expenses", "Aggregate All Expense"),
    ]),
    ("registers", "Saare Register", [
        line("register.bills", "Bills Register"),
        line("register.payments", "Payments Register"),
        line("register.govt-receipts", "Govt Receipts (RA) Register"),
        line("register.daily-kharch", "Daily Kharch Register"),
        line("register.other-income", "Other Income Register"),
        line("register.challans", "Supplier Challan Register"),
        line("register.site-transfers", "Site Transfer Register"),
        line("register.salary", "Salary Register"),
        line("register.labour", "Labour Register"),
        line("register.kiraya", "Kiraya Register"),
        line("register.trip", "Trip Register"),
        line("register.fee", "Fee Register"),
        line("tds-register", "TDS Register"),
        line("pc.register", "PC Register"),
        line("p2.receipts", "P2 Receipts Register"),
    ]),
    ("stock", "Stock aur kaam", [
        line("real-stock-status", "Real Stock Status"),
        line("stock-ledger", "Stock Ledger"),
        line("site-cost", "Site Cost"),
        line("work-programme", "Work Programme"),
    ]),
    ("books", "Books aur hisaab", [
        line("dues-advance-book", "Dues & Advance Book"),
        line("bank-book", "Bank Book"),
        line("cash-day-book", "Cash Day Book"),
        line("ledger", "Individual Ledger"),
        line("universal-report", "Universal Report"),
        CHECKING,
    ]),
]
ON_HOME = {x["report"] for _, _, rows in HOME for x in rows if x["report"]}


def state(user, report_id):
    spec = registry.REPORTS.get(report_id)
    built = bool(spec and spec.get("read"))
    return built, built and registry.allowed(user, spec)


def home(user):
    """The 35 lines with their place (1-35); `available` = built and in this person's rights (the app shows only these)."""
    out, n = [], 0
    for key, name, rows in HOME:
        lines = []
        for x in rows:
            n += 1
            built, available = state(user, x["report"] or x["rights_of"])
            lines.append({"n": n, **x, "built": built, "available": available})
        out.append({"key": key, "name": name, "reports": lines})
    return out


def more(user):
    """The rest of the first 50 this person may open, by group ('Aur reports'), each with its `dikhao` (R-BUG-507); a form alone if its report is closed (R-BUG-505)."""
    lone = registry.alone(user, first50.FIRST_50)
    rows = [{**registry.public(spec, user), "dikhao": registry.forms(spec["id"], user)} for spec in registry.REPORTS.values()
            if (spec["id"] not in ON_HOME and spec["id"] in first50.FIRST_50) or spec["id"] in lone]
    return [{"key": key, "name": name, "reports": found} for key, name in registry.GROUPS
            if (found := [r for r in rows if r["group"] == key and r["built"] and r["available"]])]
