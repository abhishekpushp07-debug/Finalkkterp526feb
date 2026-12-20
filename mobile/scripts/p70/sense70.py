"""Phase 70 sense checks (test-side only, read-only, never shipped; REQ-1063/1064). The website owns every number:
this only reads the recorded (or live-refreshed) answers and lists what does not add up. Nothing on screen changes.
  1. total row = sum of its lines as sent (only when every line of the table is recorded: first page + recorded next pages)
  2. opening + in − out = closing, where the website shows all four (rows, total row, tiles)
  3. the same thing, the same figure, across reports (only compared when both answers cover the same period end)
usage: python3 scripts/p70/sense70.py → /tmp/p70/sense.json + summary
"""
import json
import os

import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import snap70  # noqa: E402
from snap70 import answer, page_of, screens  # noqa: E402

ADD = {"money", "money2", "count", "qty"}
TOL = 0.011
# (opening, in, out, closing, extra +, extra −) as the website names the columns / tiles
FLOWS = [("opening", "credit", "debit", "closing", ["opening_introduced"], []),
         ("opening", "credits", "debits", "balance", ["opening_introduced"], []),
         ("opening", "money_in", "money_out", "closing", ["opening_introduced", "transfers_in"], ["transfers_out"]),
         ("opening", "cash_in", "cash_out", "closing", ["transfer_in"], ["transfer_out"]),
         ("opening", "received", "repaid", "closing", [], []),
         ("opening_balance", "credits", "debits", "current_balance", ["opening_introduced"], []),
         ("opening", "increases", "decreases", "closing", ["opening_introduced"], []),
         ("opening_principal", "period_draws", "period_principal_paid", "principal_outstanding", [], []),
         ("opening_funded_principal", "period_funding", "period_principal_released", "funded_principal_remaining", [], [])]
TILE_FLOWS = {"bank-book": ("Opening balance", "Money in", "Money out", "Closing balance", ["Opening added in period"], []),
              "full.financial.bank-reconciliation": ("Opening", "Money in", "Money out", "Closing balance (all banks)", ["Opening added"], []),
              "quick.company.cashflow": ("Opening", "Money in", "Money out", "Closing (bank + cash)", ["Opening added"], []),
              "cash-day-book": ("Opening (wallets)", "Cash aaya", "Cash gaya", "Closing (wallets)", ["Transfers"], []),
              "lender-statements": ("Opening owed", "Money received", "Principal repaid", "Closing owed", [], []),
              "ledger": ("Opening Balance", "Debits (Dr)", "Credits (Cr)", "Closing Balance", [], [])}
OUT = []


def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def note(rid, block, check, ok, figures, diff=None):
    OUT.append({"report": rid, "block": block, "check": check, "result": ok, "figures": figures, "difference": diff})


def all_rows(key, bl):
    """Every line of a table: the first page plus the recorded next pages; None when some lines are not recorded."""
    rows = list(bl["rows"])
    want = (bl.get("page") or {}).get("total") or len(rows)
    while len(rows) < want:
        nxt = page_of(key, bl.get("name") or (bl.get("page") or {}).get("table"), len(rows))
        more = [b for b in (nxt or {}).get("blocks", []) if b.get("type") == "table" and b.get("name") == bl.get("name")]
        if not more or not more[0]["rows"]:
            return None, want, len(rows)
        rows += more[0]["rows"]
    return rows, want, len(rows)


def totals(rid, key, body):
    for bl in body["blocks"]:
        if bl.get("type") != "table" or not isinstance(bl.get("total"), dict):
            continue
        rows, want, have = all_rows(key, bl)
        if rows is None:
            note(rid, bl["title"], "total = sum of lines", "skip", f"{have} of {want} lines recorded")
            continue
        kinds = {c["key"]: c["kind"] for c in bl["columns"]}
        bad = []
        for k, t in bl["total"].items():
            if kinds.get(k) not in ADD or num(t) is None:
                continue
            s = round(sum(num(r.get(k)) or 0 for r in rows), 2)
            if abs(s - t) > TOL:
                bad.append((k, t, s, round(t - s, 2)))
        figs = "; ".join(f"`{k}` total {t:,.2f} vs lines {s:,.2f}" for k, t, s, _ in bad) or f"{len(rows)} lines"
        note(rid, bl["title"], "total = sum of lines", "fail" if bad else "pass", figs, [d for *_, d in bad] or None)


def flow_ok(get, spec):
    o, i, x, c, plus, minus = spec
    vals = [get(k) for k in (o, i, x, c)]
    if any(v is None for v in vals):
        return None
    extra = sum(get(k) or 0 for k in plus) - sum(get(k) or 0 for k in minus)
    calc = round(vals[0] + vals[1] - vals[2] + extra, 2)
    return calc, vals[3]


def flows(rid, body):
    for bl in body["blocks"]:
        if bl.get("type") != "table":
            continue
        keys = {c["key"] for c in bl["columns"]}
        for spec in FLOWS:
            if not set(spec[:4]) <= keys:
                continue
            lines = list(bl["rows"]) + ([bl["total"]] if isinstance(bl.get("total"), dict) else [])
            bad = [(r, got) for r in lines if (got := flow_ok(lambda k, r=r: num(r.get(k)), spec)) and abs(got[0] - got[1]) > TOL]
            figs = "; ".join(f"line `{next((v for v in r.values() if isinstance(v, str) and v), '?')}`: calc {a:,.2f} vs closing {b:,.2f}" for r, (a, b) in bad[:4])
            note(rid, bl["title"], f"{spec[0]} + {spec[1]} − {spec[2]} = {spec[3]}", "fail" if bad else "pass",
                 (f"{len(bad)} of {len(lines)} lines · " + figs) if bad else f"{len(lines)} lines", [round(a - b, 2) for _, (a, b) in bad[:4]] or None)


def tile_map(body):
    return {t["label"]: t["value"] for bl in body["blocks"] if bl.get("type") == "tiles" for t in bl["items"]}


def tile_flow(rid, body, base):
    spec = TILE_FLOWS.get(base)
    tiles = tile_map(body)
    if not spec or not set(spec[:4]) <= set(tiles):
        return
    calc, shown = flow_ok(lambda k: num(tiles.get(k)), spec)
    ok = abs(calc - shown) <= TOL
    signless = not ok and abs(abs(calc) - abs(shown)) <= TOL
    note(rid, "tiles", " + ".join([spec[0]] + spec[4]) + f" + {spec[1]} − {spec[2]} = {spec[3]}", "pass" if ok else "fail",
         f"calc {calc:,.2f} vs shown {shown:,.2f}" + (" (same size, sign differs)" if signless else ""), None if ok else round(calc - shown, 2))


def variants(rid):
    """The default answer, and for a choice-first report every recorded choice (each bank, each party)."""
    key, body = answer(rid)
    if body and len(body["blocks"]) > 1:
        return [(key, body)]
    out = []
    for k, v in snap70.MANIFEST.items():
        if k.startswith(f"/reports/{rid}?") and v["status"] == 200 and "offset=" not in k and "date_" not in k and "table=" not in k:
            out.append((k, json.load(open(os.path.join(snap70.SNAP, v["file"])))["body"]))
    return out


def finance():
    for g, _, rid, *_ in screens():
        if g != 70:
            continue
        for key, body in variants(rid):
            who = key[len("/reports/"):]
            totals(who, key, body)
            flows(who, body)
            tile_flow(who, body, rid)


if __name__ == "__main__":
    finance()
    import cross70  # noqa: E402

    cross70.run(note)
    os.makedirs("/tmp/p70", exist_ok=True)
    json.dump(OUT, open("/tmp/p70/sense.json", "w"), indent=1, ensure_ascii=False)
    from collections import Counter

    print(Counter((o["check"].split(" ")[0] if "=" in o["check"] else o["check"], o["result"]) for o in OUT))
    print(Counter(o["result"] for o in OUT))
    for o in OUT:
        if o["result"] == "fail":
            print("FAIL", o["report"][:60], "|", o["block"][:50], "|", o["check"], "|", o["figures"][:240])
    print("reports checked", len({o["report"] for o in OUT}))

