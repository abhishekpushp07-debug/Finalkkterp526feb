"""Phase 71 sense checks (test-side only, read-only, never shipped; REQ-1082/1083) on group 71 (Bills / Payments / Parties).
Reuses the Phase 70 checks (total = sum of lines; opening + in − out = closing) and adds "bill − paid − TDS / retention =
due" in the website's own columns / tiles, on rows, total lines and tiles. A failure that equals another shown figure
(e.g. the Advance column, the Individual TDS tile) is marked as possibly by design. Nothing on screen changes.
usage: python3 scripts/p71/sense71.py → /tmp/p71/sense.json
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "p70"))
sys.path.insert(0, HERE)
import sense70  # noqa: E402
from sense70 import OUT, flows, note, num, tile_map, totals, variants  # noqa: E402
from snap70 import screens  # noqa: E402

TOL = 0.011
sense70.FLOWS.append(("opening_balance", "total_debit", "total_credit", "closing_balance", [], []))
# name, [(column, sign)], result column — the website's own columns
ROW_DUES = [
    ("bill − TDS − paid = dues", [("bill", 1), ("tds", -1), ("paid", -1)], "dues"),
    ("paid + TDS − bill = status (minus = due)", [("paid", 1), ("tds", 1), ("bill", -1)], "status"),
    ("bills − paid = balance", [("billed", 1), ("paid", -1)], "balance"),
    ("bills − paid − retention = payable now", [("billed", 1), ("paid", -1), ("held", -1)], "payable"),
    ("kimat − bills (net) = baaki", [("kimat", 1), ("net", -1)], "baaki"),
    ("invoice − paid = outstanding", [("amount", 1), ("paid_amount", -1)], "outstanding_amount"),
    ("invoice − withholding − allocated = outstanding", [("invoice_amount", 1), ("withholding_amount", -1), ("allocated_amount", -1)], "outstanding_amount"),
    ("outstanding − retention held = payable now", [("outstanding_amount", 1), ("retention_held", -1)], "payable_now"),
    ("billed − paid = pending", [("total_billed", 1), ("total_paid", -1)], "pending"),
    ("they owe − we owe = net", [("they_owe", 1), ("we_owe", -1)], "net"),
    ("paid + reversed = net", [("paid_amount", 1), ("reversed_amount", 1)], "amount"),
]
TILE_DUES = [
    ("Invoice value − Paid − Individual TDS = Outstanding", [("Invoice value", 1), ("Paid", -1), ("Individual TDS", -1)], "Outstanding"),
    ("Outstanding − Retention held = Payable now", [("Outstanding", 1), ("Retention held", -1)], "Payable now"),
    ("Paid + Reversed + Refunds = Net paid", [("Paid", 1), ("Reversed", 1), ("Refunds", 1)], "Net paid"),
    ("Cash + Bank = Net paid", [("Cash", 1), ("Bank", 1)], "Net paid"),
    ("Subcontract ki kimat − Bill (net) = Baaki", [("Subcontract ki kimat", 1), ("Bill (net)", -1)], "Baaki (kimat − ab tak bill)"),
    ("Challan value − Billed = To bill", [("Challan value", 1), ("Billed", -1)], "To bill"),
    ("They owe us − We owe = Net", [("They owe us", 1), ("We owe", -1)], "Net (they owe − we owe)"),
    ("opening balance + total debit − total credit = closing balance", [("opening balance", 1), ("total debit", 1), ("total credit", -1)], "closing balance"),
]


def calc(get, terms, result):
    vals = [get(k) for k, _ in terms] + [get(result)]
    if any(v is None for v in vals):
        return None
    return round(sum(v * s for v, (_, s) in zip(vals, terms)), 2), vals[-1]


def design(diff, shown):
    """A difference that equals another figure the website shows next to it (possibly by design)."""
    return next((k for k, v in shown.items() if num(v) not in (None, 0) and abs(abs(num(v)) - abs(diff)) <= TOL), None)


def row_dues(rid, body):
    for bl in body["blocks"]:
        if bl.get("type") != "table":
            continue
        keys = {c["key"] for c in bl["columns"]}
        for name, terms, result in ROW_DUES:
            if not {k for k, _ in terms} | {result} <= keys:
                continue
            lines = list(bl["rows"]) + ([bl["total"]] if isinstance(bl.get("total"), dict) else [])
            bad = [(r, g) for r in lines if (g := calc(lambda k, r=r: num(r.get(k)), terms, result)) and abs(g[0] - g[1]) > TOL]
            why = sorted({design(a - b, r) or "?" for r, (a, b) in bad})
            figs = "; ".join(f"`{next((v for v in r.values() if isinstance(v, str) and v), '?')}`: calc {a:,.2f} vs shown {b:,.2f}" for r, (a, b) in bad[:3])
            note(rid, bl["title"], name, "fail" if bad else "pass", (f"{len(bad)} of {len(lines)} lines · {figs} · difference equals: {why}") if bad else f"{len(lines)} lines",
                 [round(a - b, 2) for _, (a, b) in bad[:3]] or None)


def tile_dues(rid, body):
    tiles = tile_map(body)
    for name, terms, result in TILE_DUES:
        got = calc(lambda k: num(tiles.get(k)), terms, result)
        if not got:
            continue
        ok = abs(got[0] - got[1]) <= TOL
        why = None if ok else design(got[0] - got[1], tiles)
        note(rid, "tiles", name, "pass" if ok else "fail", f"calc {got[0]:,.2f} vs shown {got[1]:,.2f}" + (f" · difference equals the tile “{why}”" if why else ""), None if ok else round(got[0] - got[1], 2))


def group71():
    for g, _, rid, *_ in screens():
        if g != 71:
            continue
        for key, body in variants(rid):
            who = key[len("/reports/"):]
            totals(who, key, body)
            flows(who, body)
            row_dues(who, body)
            tile_dues(who, body)


if __name__ == "__main__":
    group71()
    import cross71  # noqa: E402

    cross71.run(note)
    os.makedirs("/tmp/p71", exist_ok=True)
    json.dump(OUT, open("/tmp/p71/sense.json", "w"), indent=1, ensure_ascii=False)
    from collections import Counter

    print(Counter(o["result"] for o in OUT), "reports", len({o["report"] for o in OUT}))
    for o in OUT:
        if o["result"] == "fail":
            print("FAIL", o["report"][:50], "|", o["block"][:40], "|", o["check"][:50], "|", o["figures"][:260])
