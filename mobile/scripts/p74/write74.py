"""Phase 74: writes /app/mobile/CROSS-REPORT.md from cross74's captures (test-side only)."""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "CROSS-REPORT.md")


def verdict(rows):
    m = [r["match"] for r in rows]
    if "no" in m:
        return "differs"
    if "yes" in m:
        return "same" if "other period" not in m else "same where the dates match"
    return "dates differ (not compared)" if any(x in ("other period", "base") for x in m) else "not sent"


def part_a(caps, nc, cell):
    lines = ["## A. Shared figures (the Phase 70–73 cross checks)", ""]
    for c in caps:
        v = verdict(c["got"])
        link = nc.get(c["base"], "") if v == "differs" or nc.get(c["base"], "").startswith(("explained", "info")) else ""
        lines.append(f"### {c['thing']} — {v}{' → ' + link if link else ''}")
        lines.append(f"Compared {c['how']}.")
        lines += [f"- {cell(r)}" for r in c["got"]] + [""]
    return lines


def part_a2(pairs, nc):
    lines = ["## A2. Per-name lists (same name, same figure)", "", "| Figure | Report A | Report B | Match | Lines | NC |", "|---|---|---|---|---|---|"]
    for p in pairs:
        ok = "yes" if p["result"] == "pass" else ("no" if p["result"] == "fail" else p["result"])
        lines.append(f"| {p['thing']} | `{p['a']}` | `{p['b']}` | {ok} | {str(p['figures'])[:140].replace('|', '/')} | {nc.get(p['thing'], '') if ok == 'no' else ''} |")
    return lines + [""]


def part_b(auto, covered, cell):
    lines = ["## B. Every money tile label shown in 2+ reports (Q-1141 meter)", "",
             "Same label = not always the same thing (\"Cash\", \"Paid\", \"Opening\" mean different things in different reports). "
             "\"differs\" here is only a pointer; the findings are the NC items in WEBSITE-FINAL.md. Compared as of the end date.", ""]
    for label, rows in auto.items():
        v = verdict(rows)
        inA = " · in part A" if label in covered else ""
        lines.append(f"- **{rows[0]['where']}** ({len(rows)} reports) — {v}{inA}: " + "; ".join(cell(r) for r in rows))
    return lines + [""]


def write(caps, pairs, auto, nc, cell):
    covered = {r["where"].lower() for c in caps for r in c["got"]}
    diff = sum(verdict(c["got"]) == "differs" for c in caps)
    head = ["# CROSS-REPORT — one figure, every report that shows it", "",
            "Test-side only (`scripts/p74/cross74.py` + `write74.py`), read-only, ST7301 owner, the live recording of 19 Dec 2026 "
            "(a line says when its answer is older). The app shows every figure as the website sends it and computes nothing.",
            "Match: each report is compared with the first report in the row that has the same end date (same start too, for a period figure); "
            "\"base\" = that first report, \"other period\" = no other report with the same dates.", "",
            f"Part A: {len(caps)} shared figures, {diff} differ. Part A2: {len(pairs)} per-name pairs, "
            f"{sum(p['result'] == 'fail' for p in pairs)} differ. Part B: {len(auto)} labels in 2+ reports, all listed (100 %).", ""]
    body = head + part_a(caps, nc, cell) + part_a2(pairs, nc) + part_b(auto, covered, cell)
    open(OUT, "w").write("\n".join(body))
    print(f"A {len(caps)} ({diff} differ) · A2 {len(pairs)} · B {len(auto)}")
