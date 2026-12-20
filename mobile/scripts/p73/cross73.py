"""Phase 73 cross checks (test-side only, read-only): salary due / paid / gross / CTC / advance / TDS, total cost, P2,
govt receipts across reports; per staff (Staff Ledger, Staff Ledger Summary, Staff Salary & Advance, Payment Status) and
per wallet (Wallet Ledger, Wallet Balances), matched by the website's own names.
"""
from cross70 import ASOF, FLOW, same
from cross71 import pair, rec, table_map
import snap70


def same_list():
    t = lambda label: ("tile", label)  # noqa: E731
    exp = [(r, t("Total cost")) for r in ("expense.summary", "expense.by-site", "expense.by-category", "expense.monthly-trend", "expense.top-expenses", "expense.by-party", "expense.checking-status", "expense.daily", "register.other-expenses")]
    return [
        ("Closing salary due", ASOF, [("salary.staff-ledger-summary", t("Closing due")), ("quick.people.staff-advance", t("total salary due")), ("salary.site-cost-summary", t("Due")), ("salary.payment-status", ("total", "Salary Slips", "balance"))]),
        ("Salary paid", ASOF, [("register.salary-payments", t("Total Amount")), ("salary.staff-ledger-summary", t("Salary paid")), ("quick.people.staff-advance", t("total salary")), ("salary.site-cost-summary", t("Paid")), ("salary.payment-status", ("total", "Salary Slips", "paid"))]),
        ("Gross salary", ASOF, [("register.salary", t("Gross")), ("salary.site-cost-summary", t("Gross cost")), ("salary.ctc-site-wise", t("Gross salary")), ("salary.staff-ledger-summary", t("Gross cost (period)")), ("quick.people.staff-advance", t("total salary earned"))]),
        ("CTC", ASOF, [("salary.site-cost-summary", t("CTC")), ("salary.ctc-site-wise", t("Total CTC")), ("salary.ctc-month-wise", t("Total CTC")), ("salary.ctc-period-wise", t("Total CTC")), ("salary.staff-ledger-summary", t("CTC (period)"))]),
        ("Net payable (salary)", ASOF, [("register.salary", t("Net payable")), ("salary.payment-status", ("total", "Salary Slips", "net_salary"))]),
        ("Advance outstanding (staff)", ASOF, [("salary.staff-ledger-summary", t("Advance outstanding")), ("quick.people.staff-advance", t("total advance pending"))]),
        ("Salary TDS to deposit", ASOF, [("register.salary", t("Salary TDS to deposit")), ("salary-tds-pending", t("Salary TDS to deposit"))]),
        ("Salary TDS cut", ASOF, [("register.salary", t("Salary TDS cut")), ("tds-register", ("total", "All", "salary_tds"))]),
        ("Individual TDS (bills)", FLOW, [("tax-summary", t("Individual TDS withheld on bills")), ("tds-register", ("total", "All", "bill_tds"))]),
        ("Total cost (kharcha)", FLOW, exp),
        ("Salary kharcha (earned)", FLOW, [("expense.summary", t("Salary (earned)")), ("register.other-expenses", t("Salary (earned)"))]),
        ("P2 commission", FLOW, [("p2.deal-summary", t("Total Commission")), ("p2.commission-cost", t("Commission Period")), ("register.p2-deals", t("Commission")), ("expense.summary", t("P2 commission"))]),
        ("P2 pending", ASOF, [("p2.deal-summary", t("Pending")), ("p2.pending", t("Total Pending")), ("register.p2-deals", t("Pending"))]),
        ("P2 bill value", FLOW, [("p2.deal-summary", t("Total Bill")), ("register.p2-deals", t("Total Amount"))]),
        ("P2 received", FLOW, [("p2.deal-summary", t("Received")), ("p2.receipts", t("Total Received"))]),
        ("Govt cash received", FLOW, [("register.govt-receipts", t("Cash received (period)")), ("full.financial.receipts-analysis", t("Cash received (period)"))]),
        ("Govt deductions expensed", FLOW, [("register.govt-receipts", t("Deductions expensed")), ("full.financial.receipts-analysis", t("Deductions expensed")), ("expense.summary", t("Govt deductions"))]),
        ("Wallet balances (all)", ASOF, [("roznamcha.wallet-balances", t("total balance")), ("roznamcha.transfers-summary", t("total balance"))]),
        ("Wallet spend (roznamcha)", FLOW, [("roznamcha.site-expenses", t("net spent")), ("register.roznamcha", t("Total Amount")), ("category-kharch", t("Payment (wallet se individual ko; total me nahi)"))]),
    ]


def single(prefix, tile):
    """Recorded one-person / one-wallet ledgers: name (its filter text) → the tile."""
    out = {}
    for k, v in snap70.MANIFEST.items():
        if k.startswith(prefix) and "&" not in k and v["status"] == 200:
            _, b = rec(k)
            tiles = {x["label"]: x["value"] for bl in b["blocks"] if bl["type"] == "tiles" for x in bl["items"]}
            if tile in tiles:
                out[b["applied"]["filters"][0]["text"]] = tiles[tile]
    return out, True


def per_name(note):
    staff = [("staff-ledger", *single("/reports/staff-ledger?staff=", "Salary payable")),
             ("salary.staff-ledger-summary", *table_map("salary.staff-ledger-summary", "Staff", "staff_name", "balance")),
             ("quick.people.staff-advance", *table_map("quick.people.staff-advance", "TABLE", "staff", "salary_due")),
             ("salary.payment-status", *table_map("salary.payment-status", "Salary Slips", "staff_name", "balance"))]
    wallet = [("wallet-ledger", *single("/reports/wallet-ledger?wallet=", "Closing balance")),
              ("roznamcha.wallet-balances", *table_map("roznamcha.wallet-balances", "Breakdown", "wallet_name", "current_balance"))]
    for thing, srcs in (("Staff salary due", staff), ("Wallet closing", wallet)):
        for i in range(len(srcs)):
            for j in range(i + 1, len(srcs)):
                pair(note, thing, srcs[i], srcs[j])


def run(note):
    for thing, how, places in same_list():
        same(thing, how, places, note)
    per_name(note)
