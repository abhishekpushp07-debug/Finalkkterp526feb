"""Phase 74 REQ-1140/1141/1146 (test-side only): rewrites /app/memory/product/WEBSITE-FINAL.md as the one list the owner sends.
Source: the Phase 63–73 list (kept whole as WEBSITE-FINAL-sources-p63-73.md) + scripts/p74/items74.py (hand-checked, 19 Dec live).
usage: python3 scripts/p74/final74.py  (then scripts/p74/lint74.py)
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from asks74 import P, page_heroes, summary  # noqa: E402
from items74 import DONE, EXPLAINED, LIVE, NC, NOT_COMPARED  # noqa: E402

PRODUCT = "/app/memory/product"
DST = os.path.join(PRODUCT, "WEBSITE-FINAL.md")
SRC = os.path.join(PRODUCT, "WEBSITE-FINAL-sources-p63-73.md")
HERO = re.compile(r'^- \*\*PRIORITY\*\* `([^`]+)`: table "(.*)" shows `([^`]*)` \(wants `([^`]*)`\)$')
SUGGEST = re.compile(r'^(.*?) → suggest `([^`]+)` \("([^"]*)"\)$')


def source_lines():
    if not os.path.exists(SRC):  # first run: the old list is kept whole, never deleted
        shutil.copy(DST, SRC)
    return open(SRC).read().split("\n")


def section(lines, start, stop):
    i = next(n for n, l in enumerate(lines) if l.startswith(start))
    j = next((n for n, l in enumerate(lines) if n > i and l.startswith(stop)), len(lines))
    return lines[i + 1:j]


def nc_items():
    out = []
    for i, title, a, b, diff, dates, words, prio, ask in NC:
        out += [f"- **{i} · {title}** · priority: {prio}", f"  - report A: {a}", f"  - report B: {b}",
                f"  - difference: {diff} · dates: {dates} · live-confirmed: {LIVE}", f"  - website words / possible by-design reason: {words}", f"  - ask: {ask}"]
    return out


def hero_items(lines):
    out = []
    for l in lines:
        m = HERO.match(l)
        if m:
            rid, table, now, want = m.groups()
            out.append(f"- H-{len(out) + 1} · report: `{rid}` → table \"{table}\" → lead with `{want}` (app now: `{now}`) · priority: high")
    for rid, where, want, now in page_heroes():
        out.append(f"- H-{len(out) + 1} · report: `{rid}` → {where} → lead with {want} (app now: {now}) · priority: high")
    return out


def target_items(lines):
    out = []
    for l in lines:
        m = re.match(r"^- `([^`]+)`[^:]*: (.*)$", l)
        if not m:
            continue
        for part in m.group(2).split("; "):
            s = SUGGEST.match(part)
            if s:
                out.append(f"- T-{len(out) + 1} · report: `{m.group(1)}` → card: {s.group(1)} → target: `{s.group(2)}` (\"{s.group(3)}\") · priority: medium")
    return out


def explained_items():
    out = []
    for i, what, figs, words, opt in EXPLAINED:
        out.append(f"- **{i}** · report: {what} · figures: {figs} · website words: {words} {opt}".rstrip() + " · priority: none (explained)")
    return out


def build():
    lines = source_lines()
    hero_src = section(lines, "## needs hero hint", "## open shapes")
    nc, h, t = nc_items(), hero_items(hero_src), target_items(section(lines, "## needs open target", "## needs hero hint"))
    p, ex = P, explained_items()
    counts = {"nc": len(NC), "high": sum(x[7] == "high" for x in NC), "h": len(h), "t": len(t), "p": len(p), "ex": len(ex), "done": len(DONE)}
    doc = ["# WEBSITE-FINAL — the one list to send (Phase 74, live-checked 19 Dec 2026)", "", "## Paste this as is (10 lines)", ""]
    doc += summary(counts) + ["", "How to read: every item names the report id(s), the figures (or the target), and a priority — high = money the owner "
                              "acts on (dues, salary, TDS, loans), medium = a figure or label that misleads, low = presentation. "
                              "The app shows every figure as sent and computes nothing.", ""]
    doc += [f"## 1. Numbers that disagree — {len(NC)} items", ""] + nc + [""]
    doc += [f"## 2. Hero hints needed — {len(h)} items", "", "Ask: `hero: true` on the column (per table) or tile (per page) named below.", ""] + h + [""]
    doc += [f"## 3. Open targets needed — {len(t)} items", "", "A tap on these cards can only show facts today; the target is the website's own catalogue report.", ""] + t + [""]
    doc += [f"## 4. Other asks — {len(p)} items", ""] + p + [""]
    doc += [f"## Explained by the website's own words — {len(ex)} items (no ask; kept for the record)", ""] + ex + [""]
    doc += ["## Not compared — different periods (kept for the record)", ""] + [f"- {x}" for x in NOT_COMPARED] + [""]
    doc += [f"## Done — already answered by the website (not asks) — {len(DONE)}", ""] + [f"- ✓ {k}: {v}" for k, v in DONE] + [""]
    doc += ["## Appendix A — tables with no hero hint, the app's pick (confirm only, no ask)", ""]
    doc += [l for l in hero_src if l.startswith("- `")] + [""]
    doc += ["## Appendix B — cards without an open, as recorded (targets above; the rest: website decides)", ""]
    doc += [l for l in section(lines, "## needs open target", "## needs hero hint") if l.startswith("- `")] + [""]
    doc += [f"Sources: the full Phase 63–73 list is kept unchanged in `{os.path.basename(SRC)}`; figures: `CROSS-REPORT.md`, scripts/p70–p74.", ""]
    open(DST, "w").write("\n".join(doc))
    print(counts)


if __name__ == "__main__":
    build()
