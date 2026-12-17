"""The phone's reports: the first 50 (owner 2026-12-14: "Phle 50 report ka pipeline bana lo, baaki ka record rakhna, baad me bhejenge"),
5.2 (owner 2026-12-16) the next 25 in Home's own box "Naye reports" (8 Important first) and, 5.5, 30 more as its second part "Aur kaam ki reports".
The catalog carries these 105 (with their levels, and their other forms under "दिखाओ"); "Aur reports" stays the first 50; the background
Check everything takes all 105.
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

# 5.2 "Naye reports": Home's new box, in this order; Important = its top part and the app's 2nd story
NAYE = (("important", "Important", ("full.projects.site-performance", "quick.company.gross-profit", "quick.company.net-profit", "full.financial.profitability",
                                    "loan-interest", "tax-summary", "fdbg.fd-maturity", "inventory.low-stock")),
        ("paisa", "Paisa / Profit", ("full.financial.receipts-analysis", "quick.company.detailed-analysis", "full.financial.bank-reconciliation")),
        ("site", "Site", ("full.projects.cost-analysis", "full.projects.material-consumption-vs-budget", "quick.sites.cost-split", "wp.S2-upcoming-need")),
        ("loan-fd-tax", "Loan, FD/BG, Tax", ("lender-statements", "fdbg.fd-summary", "fdbg.bg-summary", "salary-tds-pending")),
        ("party", "Party / Supplier", ("quick.people.party-summary", "full.parties.supplier-analysis", "quick.suppliers.rate-compare")),
        ("stock", "Stock", ("transfer.in-transit",)),
        ("salary", "Salary", ("salary.payment-status", "salary.site-cost-summary")))
NEW_25 = tuple(rid for _, _, ids in NAYE for rid in ids)
# 5.5 (owner 2026-12-17, the App Agent's pick of 30 from "Baad me"): "Aur kaam ki reports", the second part of the Naye reports box
AUR = (("aur-paisa", "Party aur paisa", ("quick.people.transactions", "register.roznamcha", "category-kharch", "register.other-expenses", "register.p2-deals",
                                         "register.fd-bg")),
       ("aur-staff", "Staff aur salary", ("salary.staff-ledger-summary", "quick.people.staff-advance", "salary.ctc-site-wise", "pc.site-wise")),
       ("aur-site", "Site aur Checking", ("quick.sites.unchecked-control", "quick.sites.material-summary", "full.operations.checking-status", "audit-trail",
                                          "full.operations.user-activity")),
       ("aur-supplier", "Supplier aur rate", ("quick.suppliers.item-spend", "full.parties.rate-comparison", "market-rates", "full.parties.credit-analysis",
                                              "full.parties.subcontractor-analysis", "full.parties.labour-contractor-analysis")),
       ("aur-stock", "Stock", ("register.inventory-transactions", "inventory.movement", "inventory.by-site", "inventory.rate-history", "inventory.consumption",
                               "inventory.dead-stock", "transfer.delayed-receipts")),
       ("aur-kaam", "Kaam ki pragati", ("full.projects.progress-tracking", "full.projects.daily-progress")))
NEW_30 = tuple(rid for _, _, ids in AUR for rid in ids)
PHONE = FIRST_50 + NEW_25 + NEW_30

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
    "full.projects.site-performance": ("full.projects.overview",),   # 5.2: the forms of the new 25
    "loan-interest": ("register.loans",),
    "fdbg.fd-summary": ("fdbg.fd-ledger", "fdbg.fd-bg-linked"),
    "fdbg.bg-summary": ("fdbg.bg-charges",),
    "salary.payment-status": ("register.salary-payments",),
    "salary.ctc-site-wise": ("salary.ctc-month-wise", "salary.ctc-period-wise"),   # 5.5: the forms of the 30
    "pc.site-wise": ("pc.officer-wise", "pc.summary"),
    "audit-trail": ("full.operations.audit-trail",),
    "inventory.movement": ("full.inventory.movement-summary",),
    "inventory.consumption": ("full.inventory.consumption-analysis",),
    "inventory.dead-stock": ("full.inventory.dead-stock",),
}
FORM_OF = {v: k for k, forms in DIKHAO.items() for v in forms}   # 5.5.1: each दिखाओ form -> its report
FORMS = FORM_OF.keys()


def root(reports: dict, report_id: str) -> str:
    """The top report a level belongs to (a level of a level too)."""
    while (reports.get(report_id) or {}).get("child_of"):
        report_id = reports[report_id]["child_of"]
    return report_id


def sent(reports: dict, report_id: str) -> bool:
    """In the phone's catalog: one of the 105 (50 + Naye 25 + Aur kaam 30), or a level of one of them."""
    return root(reports, report_id) in PHONE


def later(reports: dict) -> list[str]:
    """Built top reports not sent to the phone yet (neither one of the 105 nor one of their forms)."""
    return [k for k, s in reports.items() if s.get("read") and not s.get("child_of") and k not in PHONE and k not in FORMS]


def place(reports: dict, report_id: str) -> str:
    """Where a report stands for the phone (guide words)."""
    if report_id in PHONE:
        n = PHONE.index(report_id) + 1
        return f"pehli 50 (#{n})" if n <= 50 else f"Naye reports (#{n}{', Important' if report_id in NAYE[0][2] else ''})" if n <= 75 else f"Aur kaam ki reports (#{n})"
    if report_id in FORMS:
        return f"दिखाओ: `{FORM_OF[report_id]}`"
    if sent(reports, report_id) and (reports.get(report_id) or {}).get("child_of"):
        return "level"
    return "baad me" if (reports.get(report_id) or {}).get("read") else "abhi baaki"


def record_md(reports: dict, stamp: str) -> str:
    """docs/owner-app/REPORTS-50.md: the record of the 50, the Naye 25, the Aur kaam 30, their forms, and every report kept for later."""
    def row(n: int, k: str, where: str) -> str:
        forms = ", ".join(f"`{v}` ({reports[v]['name']})" for v in DIKHAO.get(k, ()))
        return f"| {n} | {reports[k]['name']} | `{k}` | {where} | {forms or '—'} |"
    held = later(reports)
    head = ["| # | Report | id | Kahan | दिखाओ (doosre roop) |", "|---:|---|---|---|---|"]
    naye = [row(n, k, f"Naye reports · {name}") for n, (k, name) in enumerate(((k, name) for _, name, ids in NAYE for k in ids), 51)]
    aur = [row(n, k, f"Aur kaam ki reports · {name}") for n, (k, name) in enumerate(((k, name) for _, name, ids in AUR for k in ids), 76)]
    return "\n".join([
        "# REPORTS-50 — phone ki reports: pehli 50 + Naye 25 + Aur kaam 30 (aur baaki ka record)", "",
        f"> Yeh file `backend/tools/owner_app_guide.py` se banti hai (`backend/owner_app/first50.py` se). Haath se mat badlo. {stamp}.", "",
        "Owner 14 Dec 2026: \"Phle 50 report ka pipeline bana lo, baaki ka record rakhna, baad me bhejenge.\" Har report ke doosre roop `dikhao` me",
        "(ginti me nahi). Check everything abhi sirf pehli 50 aur unke roop.", "",
        "## Pehli 50", "", *head, *[row(n, k, "Home" if k in HOME_28 else "Aur reports") for n, k in enumerate(FIRST_50, 1)], "",
        "## Naye reports (5.2, 25 reports)", "",
        "Owner 16 Dec 2026: 25 nayi reports, Home ke apne khaane **\"Naye reports\"** me (`GET /catalog` ka `naye`); upar **Important** (8), jo app ki",
        "2nd story bhi hai. Yeh `groups` (All reports) me bhi hain, `more` me nahi. Check everything me background check ke baad judengi.", "",
        *head, *naye, "",
        "## Aur kaam ki reports (5.5, 30 reports)", "",
        "Owner 17 Dec 2026 (App Agent ki pasand, \"Baad me\" se): `naye` ke groups me, har group par `box: \"Aur kaam ki reports\"`; `groups` (All reports) me bhi.", "",
        *head, *aur, "",
        f"## Baad me ({len(held)} reports, pipeline bani hai, phone ko abhi nahi bheji)", "",
        "In ka pata (`GET /reports/{id}`) chalta rahega, par catalog me nahi aati; app inhe na dikhaye. Owner ke kehne par yahin se agla batch.", "",
        "| Report | id | group |", "|---|---|---|", *[f"| {reports[k]['name']} | `{k}` | {reports[k]['group']} |" for k in held], ""])
