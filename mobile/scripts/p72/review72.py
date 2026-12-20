"""Phase 72 (test-side doc maker): REPORTS-REVIEW.md Sites / Projects / Stock section (group 72), same method as
review70.py / review71.py (app hero rule unchanged; weak picks → WEBSITE-FINAL "needs hero hint" PRIORITY).
usage: python3 scripts/p72/review72.py → /tmp/p72/review.md, /tmp/p72/weak.json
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

INV = ["inventory.valuation", "inventory.movement", "inventory.low-stock", "inventory.by-site", "inventory.rate-history", "inventory.consumption", "inventory.dead-stock"]
COUNT_FIRST = {"full.inventory.movement-summary": "closing value 8th", "full.inventory.consumption-analysis": "net consumed value 5th", "work-programme": "Gap 7th",
               "register.site-transfers": "In transit 5th", "stock-ledger": "Value 5th", "register.inventory-transactions": "Total Amount 2nd", "transfer.in-transit": "in transit value 5th",
               "transfer.delayed-receipts": "in transit value 5th", "full.projects.overview": "total spent 4th", "quick.sites.money-snapshot": "total cost 2nd",
               "quick.sites.material-summary": "closing site value 4th"}
PAGE = {
    **{r: ("no", "“total positions” (a count) first; the report's own figure (low / dead stock, issued value, received value …) comes 5th or later") for r in INV},
    **{r: ("partly", f"a count first; {w}") for r, w in COUNT_FIRST.items()},
    "site-cost": ("partly", "External bill purchase cost first; the site's whole cost is in its sections"),
    "full.inventory.dead-stock": ("no", "“as of” date text first; dead stock value 6th"),
    "full.projects.site-performance": ("no", "“total sites” and “best site” only; no company profit tile; per-site profit only on the cards"),
    "full.projects.cost-analysis": ("partly", "total bills first; total cost 3rd"),
    "quick.sites.cost-split": ("partly", "material first; total last (8th)"),
    "quick.sites.due-snapshot": ("no", "basis sentences first; total due after the table"),
    "quick.sites.unchecked-control": ("partly", "the table comes before the tiles; the total count is the last tile"),
    "market-rates": ("n/a", "a rate list (search first), no money total"),
    "wp.S2-upcoming-need": ("yes", "a shortage list: Items / Short in 30 days"),
}
B = {(r, "Breakdown"): "net_value (or value)" for r in ("inventory.consumption",)}
B.update({
    ("stock-ledger", "Item-wise"): "closing", ("stock-ledger", "Ledger"): "balance", ("inventory.by-site", "Breakdown"): "value",
    ("full.inventory.movement-summary", "By Item"): "net_value", ("full.inventory.consumption-analysis", "By Site"): "net_value",
    ("full.inventory.consumption-analysis", "By Item"): "net_value", ("full.inventory.consumption-analysis", "Lines"): "net_value",
    ("transfer.in-transit", "Reconciliation"): "closing", ("transfer.delayed-receipts", "Reconciliation"): "closing",
    ("full.projects.site-performance", "BY SITE"): "net_profit", ("full.projects.overview", "PROJECTS"): "spent",
    ("full.projects.cost-analysis", "BY SITE"): "total", ("quick.sites.cost-split", "Sites"): "total",
    ("full.projects.material-consumption-vs-budget", "Site: budget"): "variance_value", ("full.projects.material-consumption-vs-budget", "Item totals"): "var_amt",
    ("quick.sites.money-snapshot", "Sites"): "total_cost", ("quick.sites.material-summary", "Positions"): "closing_value",
    ("quick.sites.due-snapshot", "TABLE"): "total_due", ("quick.sites.due-snapshot", "INVOICE POSITIONS"): "outstanding_amount (or payable_now)",
    ("quick.sites.unchecked-control", "TABLE"): "total", ("work-programme", "Stages"): "gap",
})


def rows(shots, weak):
    review70.BETTER = B
    out = []
    for n, (g, _, rid, name, kind, parent) in enumerate([x for x in screens() if x[0] == 72], 1):
        key, body = variants(rid)[0]
        hero, why = page_hero(body)
        first, reason = PAGE.get(rid, ("yes", "the value / total as the website puts it first"))
        tiles = sum(len(b["items"]) for b in body["blocks"] if b["type"] == "tiles")
        out.append(f"| {n} | `{rid}`{' (view)' if kind == 'view' else ''} | {hero} | {why} | {first}: {reason} | {tables(rid, body, weak)} | {fixes(rid, shots, tiles)} |")
    return out


if __name__ == "__main__":
    weak = []
    body = rows(json.load(open("/tmp/p72/shots.json")), weak)
    head = ["## Sites / Projects / Stock (Phase 72)", "",
            "Same method as Phases 70–71: recorded answers (ST7301 owner, website asleep), pictures light + dark 360×740 in `reports-check/review72/`. "
            "Hero = first figure on the page (website headline, else first tile); card hero = first money column (the website sends no hint). ✗ = weak → WEBSITE-FINAL “needs hero hint” PRIORITY.", "",
            "| # | Report | Hero shown | Why | Owner reads it first? | Card hero per table | Fixed (shared renderer) |", "|---|---|---|---|---|---|---|"]
    open("/tmp/p72/review.md", "w").write("\n".join(head + body) + "\n")
    json.dump(weak, open("/tmp/p72/weak.json", "w"), indent=1, ensure_ascii=False)
    print(len(body), "rows", len(weak), "weak", len({w[0] for w in weak}), "reports")
