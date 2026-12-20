"""Phase 72 sense checks (test-side only, read-only, never shipped; REQ-1102…1104) on group 72 (Sites / Projects / Stock).
Phase 70 checks (total = sum of lines; opening + in − out = closing) + the website's own sums on rows / total lines / tiles
(revenue − expense = profit, stock value flows, cost splits) + margin = profit / revenue as the website states it, and
implausible margins as info. The Phase 71 row / tile machinery is reused with this group's specs. Nothing on screen changes.
usage: python3 scripts/p72/sense72.py → /tmp/p72/sense.json
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("p70", "p71"):
    sys.path.insert(0, os.path.join(HERE, "..", p))
sys.path.insert(0, HERE)
import sense71  # noqa: E402
from sense70 import OUT, flows, note, totals, variants  # noqa: E402
from snap70 import screens  # noqa: E402

P, M = 1, -1
MAT = ["opening_value", "opening_introduced_value", "purchased_value", "transfer_received_value", "transit_returned_value", "consumption_returned_value", "adjusted_up_value"]
OUTS = ["consumed_value", "transfer_dispatched_value", "adjusted_down_value", "returned_to_supplier_value"]
ROWS = [
    ("total revenue − total expense = net profit", [("total_revenue", P), ("total_expense", M)], "net_profit"),
    ("recognised revenue + other income = total revenue", [("recognized_revenue", P), ("other_income", P)], "total_revenue"),
    ("opening + in (7 kinds) − out (4 kinds) = closing value", [(k, P) for k in MAT] + [(k, M) for k in OUTS], "closing_value"),
    ("opening + opening introduced + increases − decreases = closing", [("opening", P), ("opening_introduced", P), ("increases", P), ("decreases", M)], "closing"),
    ("calculated closing = closing", [("calculated_closing", P)], "closing"),
    ("opening + in − out = closing (item-wise)", [("opening", P), ("in", P), ("out", M)], "closing"),
    ("inward − outward = net (qty)", [("inward_qty", P), ("outward_qty", M)], "net_qty"),
    ("inward − outward = net (value)", [("inward_value", P), ("outward_value", M)], "net_value"),
    ("issued − returned = net", [("issued_value", P), ("returned_value", M)], "net_value"),
    ("cost kinds add up to total", [(k, P) for k in ("material", "labour", "subcontract", "other_bills", "salary", "interest", "other")], "total"),
    ("bill + salary + interest + other cost = total cost", [(k, P) for k in ("bill_cost", "salary_cost", "interest_cost", "other_cost")], "total_cost"),
    ("money received − money paid = net movement", [("money_received", P), ("money_paid", M)], "net_money_movement"),
    ("dispatched − received − returned = in transit", [("period_dispatched", P), ("period_received", M), ("period_returned", M)], "in_transit_value"),
    ("supplier + labour + subcontract + other due = total due", [(k, P) for k in ("suppliers_due", "labour_due", "subcontract_due", "other_due")], "total_due"),
    ("payable now + held retention + withholding due = total due", [(k, P) for k in ("payable_now", "held_retention", "withholding_due")], "total_due"),
    ("challans + bills + payments + inventory = total (unchecked)", [(k, P) for k in ("challans", "bills", "payments", "inventory")], "total"),
]
TILES = [
    ("Aaya maal − Gaya maal = Stock value", [("Aaya maal (value)", P), ("Gaya maal (value)", M)], "Stock value"),
    ("opening + opening introduced + increases − decreases = closing", [("opening", P), ("opening introduced", P), ("increases", P), ("decreases", M)], "closing"),
    ("inward value − outward value = net value change", [("inward value", P), ("outward value", M)], "net value change"),
    ("opening value + net value change = closing value", [("opening value", P), ("net value change", P)], "closing value"),
    ("issued value − returned value = net consumed value", [("issued value", P), ("returned value", M)], "net consumed value"),
    ("total bills + total expenses = total cost", [("total bills", P), ("total expenses", P)], "total cost"),
    ("salary + interest + other cost = total expenses", [("salary", P), ("interest", P), ("other cost", P)], "total expenses"),
    ("bill + salary + interest + other cost = total cost", [("bill cost", P), ("salary cost", P), ("interest cost", P), ("other cost", P)], "total cost"),
    ("cost kinds add up to total", [(k, P) for k in ("material", "labour", "subcontract", "other bills", "salary", "interest", "other")], "total"),
    ("Dispatched − Received − Returned = In transit", [("Dispatched (period)", P), ("Received (period)", M), ("Returned (period)", M)], "In transit"),
    ("Income − Kharcha = Profit effect", [("Income", P), ("Kharcha", M)], "Profit effect (income − kharcha)"),
    ("WP executed − Target = Executed − target", [("WP executed value", P), ("Target value", M)], "Executed − target (value)"),
    ("unchecked counts add up", [(f"unchecked {k} count", P) for k in ("challans", "bills", "payments", "inventory")], "unchecked total count"),
]
PCT = re.compile(r"^(-?[\d,]+(?:\.\d+)?)%$")


def margins(rid, body):
    """margin (text, as sent) = net profit / total revenue; |margin| over 100 % or a 0 % on no revenue → info (REQ-1104)."""
    for bl in body["blocks"]:
        if bl.get("type") != "table" or not {"margin", "net_profit", "total_revenue"} <= {c["key"] for c in bl["columns"]}:
            continue
        bad, odd = [], []
        for r in bl["rows"]:
            m = PCT.match(str(r.get("margin", "")).strip())
            rev, net = r.get("total_revenue") or 0, r.get("net_profit") or 0
            if not m:
                continue
            shown = float(m.group(1).replace(",", ""))
            if not rev:
                odd.append(f"{r['name']}: {r['margin']} with revenue 0.00 and profit {net:,.2f} (margin has no meaning)")
                continue
            calc = round(net / rev * 100, 1)
            if abs(calc - shown) > 0.051:
                bad.append(f"{r['name']}: shown {r['margin']} vs {calc}%")
            if abs(shown) > 100:
                odd.append(f"{r['name']}: {r['margin']} (profit {net:,.2f} on revenue {rev:,.2f})")
        note(rid, bl["title"], "margin = net profit / total revenue", "fail" if bad else "pass", "; ".join(bad) or f"{len(bl['rows'])} lines", None)
        if odd:
            note(rid, bl["title"], "implausible margin (shown as sent)", "info", "; ".join(odd), None)


def group72():
    sense71.ROW_DUES, sense71.TILE_DUES = ROWS, TILES
    for g, _, rid, *_ in screens():
        if g != 72:
            continue
        for key, body in variants(rid)[:1]:
            who = key[len("/reports/"):]
            totals(who, key, body)
            flows(who, body)
            sense71.row_dues(who, body)
            sense71.tile_dues(who, body)
            margins(who, body)


if __name__ == "__main__":
    group72()
    import cross72  # noqa: E402

    cross72.run(note)
    os.makedirs("/tmp/p72", exist_ok=True)
    json.dump(OUT, open("/tmp/p72/sense.json", "w"), indent=1, ensure_ascii=False)
    from collections import Counter

    print(Counter(o["result"] for o in OUT), "reports", len({o["report"] for o in OUT}))
    for o in OUT:
        if o["result"] in ("fail", "info"):
            print(o["result"].upper(), o["report"][:50], "|", o["block"][:34], "|", o["check"][:50], "|", o["figures"][:300])
