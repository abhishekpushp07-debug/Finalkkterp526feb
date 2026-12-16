"""The phone's first 50 reports (owner 2026-12-14: "Phle 50 report ka pipeline bana lo, baaki ka record rakhna, baad me bhejenge").
The catalog, "Aur reports" and Check everything carry only these 50 (with their levels, and their other forms under "दिखाओ").
Every other built report is LATER: it keeps working at its own address, but is not sent to the phone yet (record: docs/owner-app/REPORTS-50.md)."""

HOME_28 = ("current-status", "company-insights", "total-party-dues",
           "register.bills", "register.payments", "register.govt-receipts", "register.daily-kharch", "register.other-income", "register.challans",
           "register.site-transfers", "register.salary", "register.labour", "register.kiraya", "register.trip", "register.fee", "tds-register", "pc.register",
           "p2.receipts", "real-stock-status", "stock-ledger", "site-cost", "work-programme", "dues-advance-book", "bank-book", "cash-day-book", "ledger",
           "universal-report", "checking")   # the owner's Home (Pipeline v4), with Checking
NEXT_22 = ("quick.company.money-summary", "quick.sites.money-snapshot", "quick.sites.due-snapshot", "outstanding.payables", "audit-book", "wallet-ledger",
           "staff-ledger", "full.financial.payments-analysis", "full.financial.bills-analysis", "quick.suppliers.due-summary", "p2.deal-summary", "p2.pending",
           "p2.party-statement", "p2.commission-cost", "roznamcha.wallet-balances", "roznamcha.site-expenses", "subcontract.report", "quick.company.cashflow",
           "quick.company.where-money-went", "expense.summary", "full.operations.approval-workflow", "owner-alerts")
FIRST_50 = HOME_28 + NEXT_22

# "दिखाओ": the other forms of one report (same money, another view); not counted in the 50, opened at their own report id
DIKHAO = {
    "full.financial.payments-analysis": ("quick.payments.summary", "quick.payments.by-bank", "quick.payments.by-party-type", "quick.payments.due-vs-paid",
                                         "quick.payments.recent", "full.parties.payment-history"),
    "outstanding.payables": ("outstanding.receivables",),
    "expense.summary": ("expense.by-site", "expense.by-category", "expense.monthly-trend", "expense.cash-vs-accrual", "expense.top-expenses", "expense.by-party",
                        "expense.checking-status", "expense.daily"),
    "roznamcha.wallet-balances": ("roznamcha.transfers-summary",),
    "roznamcha.site-expenses": ("roznamcha.staff-expenses", "roznamcha.pending-expenses"),
    "quick.suppliers.due-summary": ("quick.suppliers.unchecked", "quick.suppliers.transactions"),
    "subcontract.report": ("subcontract.cards", "quick.people.labour-subcontract"),
    "quick.company.cashflow": ("full.financial.cash-flow",),
    "full.operations.approval-workflow": ("full.operations.document-aging", "full.operations.exception-report"),
    "owner-alerts": ("full.operations.kpi-dashboard",),
    "register.challans": ("full.operations.mismatch-report",),
    "real-stock-status": ("inventory.valuation",),
}
FORMS = {v for forms in DIKHAO.values() for v in forms}


def root(reports: dict, report_id: str) -> str:
    """The top report a level belongs to (a level of a level too)."""
    while (reports.get(report_id) or {}).get("child_of"):
        report_id = reports[report_id]["child_of"]
    return report_id


def sent(reports: dict, report_id: str) -> bool:
    """In the phone's catalog: one of the 50, or a level of one of them."""
    return root(reports, report_id) in FIRST_50


def later(reports: dict) -> list[str]:
    """Built top reports not sent to the phone yet (neither one of the 50 nor one of their forms)."""
    return [k for k, s in reports.items() if s.get("read") and not s.get("child_of") and k not in FIRST_50 and k not in FORMS]


def place(reports: dict, report_id: str) -> str:
    """Where a report stands for the phone (guide words)."""
    if report_id in FIRST_50:
        return f"pehli 50 (#{FIRST_50.index(report_id) + 1})"
    if report_id in FORMS:
        return "दिखाओ: " + next(f"`{k}`" for k, forms in DIKHAO.items() if report_id in forms)
    if sent(reports, report_id) and (reports.get(report_id) or {}).get("child_of"):
        return "level"
    return "baad me" if (reports.get(report_id) or {}).get("read") else "abhi baaki"


def record_md(reports: dict, stamp: str) -> str:
    """docs/owner-app/REPORTS-50.md: the record of the 50, their forms, and every report kept for later."""
    def row(n: int, k: str) -> str:
        s = reports[k]
        forms = ", ".join(f"`{v}` ({reports[v]['name']})" for v in DIKHAO.get(k, ()))
        return f"| {n} | {s['name']} | `{k}` | {'Home' if k in HOME_28 else 'Aur reports'} | {forms or '—'} |"
    held = later(reports)
    return "\n".join([
        "# REPORTS-50 — phone ki pehli 50 reports (aur baaki ka record)", "",
        f"> Yeh file `backend/tools/owner_app_guide.py` se banti hai (`backend/owner_app/first50.py` se). Haath se mat badlo. {stamp}.", "",
        "Owner 14 Dec 2026: \"Phle 50 report ka pipeline bana lo, baaki ka record rakhna, baad me bhejenge.\" `GET /catalog` me sirf yeh 50 (aur unke levels);",
        "har report ke doosre roop `dikhao` me (50 me nahi gine). Check everything bhi sirf yahi 50 aur unke roop.", "",
        "| # | Report | id | Kahan | दिखाओ (doosre roop) |", "|---:|---|---|---|---|", *[row(n, k) for n, k in enumerate(FIRST_50, 1)], "",
        f"## Baad me ({len(held)} reports, pipeline bani hai, phone ko abhi nahi bheji)", "",
        "In ka pata (`GET /reports/{id}`) chalta rahega, par catalog me nahi aati; app inhe na dikhaye. Owner ke kehne par yahin se agla batch.", "",
        "| Report | id | group |", "|---|---|---|", *[f"| {reports[k]['name']} | `{k}` | {reports[k]['group']} |" for k in held], ""])
