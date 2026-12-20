"""Phase 74 REQ-1142 (test-side only, read-only, never shipped): the cross-report matrix.
Part A: every shared figure the Phase 70–73 cross checks compare (same thing in 2+ reports), each report's recorded value,
  its period, and match yes / no against the first report with the same period end (NC link where it differs).
Part B (Q-1141 meter): every money tile label that the recorded answers show in 2+ reports, with each report's value.
usage: python3 scripts/p74/cross74.py → /app/mobile/CROSS-REPORT.md + /tmp/p74/cross.json
"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("p73", "p72", "p71", "p70"):
    sys.path.insert(0, os.path.join(HERE, "..", p))
import cross70  # noqa: E402
import snap70  # noqa: E402

CAP, PAIRS = [], []
NC = {"Party dues (all parties)": "NC-4", "Gross payables (we owe)": "NC-4", "Loan principal outstanding": "NC-5",
      "FD principal (active FDs)": "NC-6", "Retention held": "NC-9", "Individual TDS held": "NC-9", "Challans · still to bill": "NC-23",
      "Total expense": "NC-11", "Total cost": "NC-11", "Stock value (closing)": "NC-12", "Other cost": "NC-13", "Bill cost": "NC-13",
      "Salary paid": "NC-16", "Advance outstanding (staff)": "NC-17", "Closing salary due": "NC-22", "Salary TDS cut": "NC-21",
      "Party due, net of advance": "NC-10", "Party payable, gross": "NC-10", "Site total expense": "NC-11", "Staff salary due": "NC-19",
      "Supplier dues": "explained (advance kept apart)", "Loan interest paid": "info (periods differ)", "P2 bill value": "info (periods differ)",
      "Individual TDS (bills)": "info (periods differ)"}
_same = cross70.same


def same(thing, how, places, note, extra=""):
    got = []
    for rid, where in places:
        key, body = snap70.answer(rid) if isinstance(rid, str) else rid
        v = cross70.find(body, where) if body else None
        got.append({"report": key[len("/reports/"):] if key else str(rid), "where": where[1], "value": v,
                    "period": cross70.period(body) if body else (None, None), "at": at(key)})
    CAP.append({"thing": thing + extra, "base": thing, "how": how, "got": got})
    _same(thing, how, places, note, extra)


def at(key):
    m = snap70.MANIFEST or {}
    return (m.get(key) or {}).get("at", "")[:10] if key else ""


cross70.same = same
import cross71  # noqa: E402

_pair = cross71.pair


def pair(note, thing, a, b):
    _pair(lambda *x: (PAIRS.append({"thing": thing, "a": a[0], "b": b[0], "result": x[3], "figures": x[4]}), note(*x)), thing, a, b)


cross71.pair = pair
import cross72  # noqa: E402
import cross73  # noqa: E402


def matched(rows, how):
    """yes / no / other period / not sent, each against the first shown report with the same period end (start too for a period figure)."""
    span = (lambda p: p[1]) if how == cross70.ASOF else (lambda p: tuple(p))
    shown = [r for r in rows if r["value"] is not None]
    for r in rows:
        if r["value"] is None:
            r["match"] = "not sent"
            continue
        base = next((g for g in shown if span(g["period"]) == span(r["period"])), None)
        if base is r:
            same_end = [g for g in shown if g is not r and span(g["period"]) == span(r["period"])]
            r["match"] = "base" if same_end else "other period"
        else:
            r["match"] = "yes" if abs(r["value"] - base["value"]) <= 0.011 else "no"
    return rows


def labels():
    lab = defaultdict(dict)
    for _g, _name, rid, *_ in snap70.screens():
        key, body = snap70.answer(rid)
        if not isinstance(body, dict) or "blocks" not in body:
            continue
        for t in cross70.tiles(body):
            if isinstance(t.get("value"), (int, float)) and t.get("kind") in ("money", "money2"):
                lab[t["label"].strip()].setdefault(rid, {"report": rid, "where": t["label"], "value": t["value"], "period": cross70.period(body), "at": at(key)})
    merged = defaultdict(dict)
    for k, v in lab.items():
        merged[k.lower()].update(v)
    return {k: matched(list(v.values()), cross70.ASOF) for k, v in sorted(merged.items()) if len(v) >= 2}


def run_all():
    snap70.answer("current-status")  # loads the manifest
    notes = []
    note = lambda *x: notes.append(x)  # noqa: E731
    for m in (cross70, cross71, cross72, cross73):
        m.run(note)
    for c in CAP:
        matched(c["got"], c["how"])
    return labels()


def fmt(v):
    s = f"{abs(v):,.2f}"
    whole, dec = s.split(".")
    if len(whole.replace(",", "")) > 3:  # Indian grouping, as the app shows money
        d = whole.replace(",", "")
        head, tail = d[:-3], d[-3:]
        head = ",".join([head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1])
        whole = head + "," + tail
    return ("−" if v < 0 else "") + whole + "." + dec


def cell(r):
    if r["value"] is None:
        return f"`{r['report']}` — not sent"
    p = r["period"]
    when = f"{p[0] or 'start'} → {p[1]}" if p[0] else f"to {p[1]}"
    old = f" · recorded {r['at']}" if r["at"] and r["at"] != "2026-12-19" else ""
    return f"`{r['report']}` › {r['where']}: **{fmt(r['value'])}** ({when}{old}) — {r['match']}"


if __name__ == "__main__":
    from write74 import write

    auto = run_all()
    os.makedirs("/tmp/p74", exist_ok=True)
    json.dump({"same": CAP, "pairs": PAIRS, "labels": auto}, open("/tmp/p74/cross.json", "w"), indent=1, ensure_ascii=False, default=str)
    write(CAP, PAIRS, auto, NC, cell)
