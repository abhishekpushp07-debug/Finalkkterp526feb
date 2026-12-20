"""Phase 72 cross checks (test-side only, read-only): stock value, inward / purchased / consumed value, total cost and its
parts across reports; and per site (website site names; "OFFICE (Office)" read as "OFFICE") the total expense across
Site Performance, Cost Analysis, Cost Split, Money Snapshot and Current Status, and closing stock per site.
"""
from cross70 import ASOF, FLOW, same
from cross71 import pair, table_map

STOCK = ["real-stock-status", "inventory.valuation", "inventory.movement", "inventory.low-stock", "inventory.by-site", "inventory.rate-history", "inventory.consumption", "inventory.dead-stock"]


def same_list():
    t = lambda label: ("tile", label)  # noqa: E731
    return [
        ("Stock value (closing)", ASOF, [("real-stock-status", t("Stock value"))] + [(r, t("total value")) for r in STOCK[1:]]
         + [("quick.sites.material-summary", t("closing site value")), ("full.inventory.movement-summary", t("closing value")), ("stock-ledger", t("Value")), ("register.inventory-transactions", t("Total Amount"))]),
        ("Stock in (inward value)", FLOW, [("real-stock-status", t("Aaya maal (value)")), ("full.inventory.movement-summary", t("inward value"))]),
        ("Stock out (outward value)", FLOW, [("real-stock-status", t("Gaya maal (value)")), ("full.inventory.movement-summary", t("outward value"))]),
        ("Material purchased value", ASOF, [("quick.sites.material-summary", t("purchased value")), ("inventory.rate-history", t("received stock value"))]),
        ("Material consumed value", FLOW, [("quick.sites.material-summary", t("consumed value")), ("inventory.consumption", t("issued value")), ("full.inventory.consumption-analysis", t("net consumed value"))]),
        ("Total cost", FLOW, [("full.projects.cost-analysis", t("total cost")), ("quick.sites.money-snapshot", t("total cost")), ("quick.sites.cost-split", t("total")),
                              ("full.projects.overview", t("total spent")), ("current-status", t("Total Expense")), ("company-insights", t("Total Expense (Bills"))]),
        ("Salary cost", FLOW, [("full.projects.cost-analysis", t("salary")), ("quick.sites.money-snapshot", t("salary cost")), ("quick.sites.cost-split", t("salary"))]),
        ("Interest cost", FLOW, [("full.projects.cost-analysis", t("interest")), ("quick.sites.money-snapshot", t("interest cost")), ("quick.sites.cost-split", t("interest"))]),
        ("Other cost", FLOW, [("full.projects.cost-analysis", t("other cost")), ("quick.sites.cost-split", t("other")), ("quick.sites.money-snapshot", t("other cost"))]),
        ("Bill cost", FLOW, [("full.projects.cost-analysis", t("total bills")), ("quick.sites.money-snapshot", t("bill cost"))]),
    ]


def clean(src):
    name, data, whole = src
    return name, {k.replace(" (Office)", ""): v for k, v in data.items() if not k.startswith("Grand Total")}, whole


def per_site(note):
    expense = [("full.projects.site-performance", *table_map("full.projects.site-performance", "BY SITE", "name", "total_expense")),
               ("full.projects.cost-analysis", *table_map("full.projects.cost-analysis", "BY SITE", "site", "total")),
               ("quick.sites.cost-split", *table_map("quick.sites.cost-split", "Sites", "site", "total")),
               ("quick.sites.money-snapshot", *table_map("quick.sites.money-snapshot", "Sites", "site", "total_cost")),
               clean(("current-status", *table_map("current-status", "All cards", "card", "total_expense")))]
    stock = [("quick.sites.material-summary", *table_map("quick.sites.material-summary", "Positions", "site", "closing_value")),
             ("real-stock-status", *table_map("real-stock-status", "Site-wise", "site", "value")),
             ("inventory.by-site", *table_map("inventory.by-site", "Breakdown", "site", "value"))]
    for thing, srcs in (("Site total expense", expense), ("Site closing stock value", stock)):
        for i in range(len(srcs)):
            for j in range(i + 1, len(srcs)):
                pair(note, thing, srcs[i], srcs[j])


def run(note):
    for thing, how, places in same_list():
        same(thing, how, places, note)
    per_site(note)
