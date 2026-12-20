"""Phase 64 REQ-946/947/948 (test-side): CARDS-AUDIT.md + the "needs open target" section of WEBSITE-FINAL.md from the audit
run (/tmp/p64/audit-*.jsonl, written by scripts/verify/audit64.py) and the live catalogue it read (/tmp/p64/catalog.json).
usage: python3 scripts/p64/audit_md.py
"""
import glob
import json
import os
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT = os.path.join(HERE, "..", "..", "CARDS-AUDIT.md")
FINAL = "/app/memory/product/WEBSITE-FINAL.md"
RULE = """Clutter score (per screen, higher = more cluttered), from what the app draws above the fold (390x844, light,
the bottom ~96 px under the tab bar not counted):
  A = cards above the fold · L = mean text lines per card · F = mean figures (text pieces with a digit) per card ·
  C = distinct colours above the fold (text colours + card backgrounds)
  score = A + 3·max(0, L − 3) + 2·max(0, F − 1) + max(0, C − 4)
The proposed anatomy (label + one hero figure + at most one secondary line, 1 figure, ≤ 4 colours) scores just A."""


def rows():
    out = OrderedDict()
    for f in sorted(glob.glob("/tmp/p64/audit-*.jsonl")):
        for x in open(f):
            if x.strip():
                r = json.loads(x)
                out[r["key"]] = r
    return out


def listed_ids(cat):
    return {r["id"] for g in cat["groups"] for r in g["reports"]} | {v["id"] for g in cat["groups"] for r in g["reports"] for v in (r.get("dikhao") or [])}


def score(seen):
    above = (seen or {}).get("above") or []
    a = len(above)
    lines = sum(c["lines"] for c in above) / a if a else 0
    figs = sum(c["figures"] for c in above) / a if a else 0
    col = (seen or {}).get("colours") or 0
    s = a + 3 * max(0, lines - 3) + 2 * max(0, figs - 1) + max(0, col - 4)
    return {"A": a, "L": round(lines, 1), "Lmax": max((c["lines"] for c in above), default=0), "F": round(figs, 1), "C": col, "score": f"{s:.1f}", "n": s}


def tally(r):
    cards = r.get("cards") or []
    return {"cards": len(cards), "open": sum(1 for c in cards if c["open"]), "none": sum(1 for c in cards if not c["open"]),
            "page": sum(1 for c in cards if c.get("page_only"))}


def missing(r):
    """(label, note) of every card the website gave no open (rows grouped per table)."""
    out, tables = OrderedDict(), OrderedDict()
    for c in r.get("cards") or []:
        if c["open"]:
            continue
        if c["kind"] == "row":
            t = tables.setdefault(c["label"], [0, 0])
            t[0] += 1
            t[1] += 1 if c.get("page_only") else 0
        else:
            out.setdefault(f'{c["kind"]} "{c["label"]}"' + (f' (in "{c["block"]}")' if c.get("block") else ""), None)
    for label, (n, page) in tables.items():
        out[f'table "{label}": {n} row(s) without open' + (f", {page} of them only a website page path" if page else "")] = None
    return list(out)


def line(r):
    if r.get("error") or r.get("status") != 200 and r["kind"] != "drill-entry":
        return f'| {r["kind"]} | `{r["report"]}` | {r.get("base") or ""} | — | — | — | — | — | — | — | {r.get("error") or ("needs a choice first: the picture is the filter prompt; its cards: live pending" if r.get("status") is None else "status " + str(r.get("status")))} |'
    sc, t = score(r.get("seen")), tally(r)
    types = ", ".join(f"{k}×{v}" for k, v in (r.get("types") or {}).items()) or ("entry sheet" if r["kind"] == "drill-entry" else "")
    return (f'| {r["kind"]} | `{r["report"]}` | {r.get("base") or ""} | {types} | {sc["A"]} | {sc["L"]} / {sc["Lmax"]} | {sc["F"]} | {sc["C"]} | '
            f'**{sc["score"]}** | {t["open"]} / {t["none"]} | {r.get("shot")} |')


def coverage(cat, rs):
    main = [r for g in cat["groups"] for r in g["reports"] if not r.get("level_of") and r.get("available", True)]
    views = [v["id"] for r in main for v in (r.get("dikhao") or []) if v["id"] != r["id"]]
    with_open = [k for k, r in rs.items() if r["kind"] == "main" and tally(r)["open"]]
    got = {k.split(":", 1)[0]: sum(1 for x in rs if x.startswith(k.split(":", 1)[0] + ":")) for k in ("main:", "view:", "drill:")}
    shots = [r for r in rs.values() if r.get("shot") and os.path.exists(os.path.join(HERE, "..", "..", "reports-check", "audit64", "dark", r["shot"] + ".jpg"))]
    return {"main": len(main), "views": len(views), "levels": len(with_open), "got": got, "shots": len(shots), "rows": len(rs)}


def findings(rs):
    agg = {}
    for r in rs.values():
        kinds = {c["tid"]: c["kind"] for c in r.get("cards") or []}
        for c in (r.get("seen") or {}).get("above") or []:
            agg.setdefault(kinds.get(c["tid"]), []).append((c["lines"], c["figures"]))
    out = ["## What the numbers say", ""]
    for k, v in sorted(agg.items(), key=lambda x: -len(x[1])):
        out.append(f"- {k if k.endswith('s') else k + 's'} above the fold: {len(v)}; mean {sum(a for a, _ in v) / len(v):.1f} text lines and {sum(b for _, b in v) / len(v):.1f} figures each; "
                   f"{sum(1 for a, _ in v if a > 3)} have more than 3 lines.")
    cols = [(r.get("seen") or {}).get("colours") or 0 for r in rs.values() if r.get("status") == 200]
    out += [f"- Distinct colours above the fold: mean {sum(cols) / len(cols):.1f}, up to {max(cols)}.",
            "- Rows: every column after title + amount is drawn as its own `label: value` piece under the row (Rows.tsx `rest`), "
            "which is where the 4+ lines and ~6 figures per row come from.",
            "- Tiles: a tile that opens looks the same as one that does not (Tiles.tsx: no chevron, only a press glow). With ~90 % of tiles "
            "having no website `open`, the owner's \"cards click nahi ho rahe\" is mostly the website (no target) plus no visible sign on the few that do.", ""]
    return out


def head(cat, rs):
    cv = coverage(cat, rs)
    ok = [r for r in rs.values() if r["kind"] in ("main", "view") and r.get("status") == 200]
    worst = sorted(ok, key=lambda r: -score(r.get("seen"))["n"])[:10]
    allc = [tally(r) for r in rs.values()]
    kinds = {}
    for r in rs.values():
        for c in r.get("cards") or []:
            k = kinds.setdefault("table rows" if c["kind"] == "row" else "cards (tiles, headlines, facts)", [0, 0])
            k[0] += 1
            k[1] += 1 if c["open"] else 0
    out = ["# CARDS-AUDIT — Phase 64 (read-only, ST7301 Owner, 390×844, light + dark)", "",
           f"Live catalogue: {cv['main']} main reports · {cv['views']} दिखाओ views · {cv['levels']} main reports with a first drill level "
           f"(their first card with an `open`). Audited screens: main {cv['got']['main']} · views {cv['got']['view']} · first levels {cv['got']['drill']} "
           f"· light+dark pictures for {cv['shots']} of {cv['rows']} rows (`reports-check/audit64/{{light,dark}}/<shot>.jpg`).", "",
           "## Rule", "```", RULE, "```", "", *findings(rs),
           f"## Headline numbers", "",
           *[f"- {k} in the audited website answers: {n}; with a website `open`: {o}; without: {n - o}." for k, (n, o) in sorted(kinds.items())],
           f"- Rows whose `_open` is only a website page path (no phone target): {sum(t['page'] for t in allc)}.",
           f"- Main reports with no card or row that opens anything: {sum(1 for r in rs.values() if r['kind'] == 'main' and not tally(r)['open'])} of {sum(1 for r in rs.values() if r['kind'] == 'main')}.",
           f"- Screens with at least one card without `open`: {sum(1 for t in allc if t['none'])} of {len(allc)}.", "",
           "Worst 10 by clutter (main reports + views):", "", "| # | report | score | A | L mean / max | F | C |", "|---|---|---|---|---|---|---|"]
    for i, r in enumerate(worst, 1):
        sc = score(r.get("seen"))
        out.append(f'| {i} | `{r["report"]}` {r.get("name") or ""} | **{sc["score"]}** | {sc["A"]} | {sc["L"]} / {sc["Lmax"]} | {sc["F"]} | {sc["C"]} |')
    return out


MOCKS = (("current-status", "finance", "live answer, both sides"), ("full.projects.site-performance", "site", "recorded answer, both sides (preview asleep)"),
         ("register.other-income", "register", "recorded answer, both sides (preview asleep)"))


def mocks(rs):
    out = ["", "| mock | kind | numbers from | clutter before (live audit) | clutter after (same rule) | picture |", "|---|---|---|---|---|---|"]
    for rid, kind, src in MOCKS:
        f = os.path.join(HERE, "..", "..", "reports-check", "audit64", "mocks", f"{rid}.after-seen.json")
        after = score(json.load(open(f)))["score"] if os.path.exists(f) else "—"
        before = score((rs.get(f"main:{rid}") or {}).get("seen"))["score"]
        out.append(f"| `{rid}` | {kind} | {src} | {before} | {after} | `reports-check/audit64/mocks/{rid}.before-after.png` |")
    return out


def main():
    cat, rs = json.load(open("/tmp/p64/catalog.json")), rows()
    out = head(cat, rs) + ["", "## Every screen", "",
                           "A = cards above fold · L = text lines per card (mean / max) · F = figures per card · C = colours above fold · open = cards with / without a website `open`", "",
                           "| kind | report | from | block types | A | L | F | C | clutter | open | shot |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    out += [line(r) for r in rs.values()]
    out += ["", "## Proposed card anatomy (not shipped)", "",
            "One label (1 line, muted) · one hero figure (the website value, never cut; the type shrinks to fit) · at most one secondary line "
            "(the website `sub`, 1 line) · optional chip (state / trend from the website) · a chevron only when the website gives an `open`; a card "
            "without one is drawn flat so it no longer looks tappable. Table rows: title + amount on one line, one secondary line (first two other "
            "columns), the rest behind the tap. Before/after: `reports-check/audit64/mocks/<id>.before-after.png`."]
    out += mocks(rs)
    open(AUDIT, "w").write("\n".join(out) + "\n")
    asks = ["## needs open target", "", "Draft, not sent. Every card / tile the app shows that the website answer gives no `open` (so the phone cannot open anything on tap). One line per report.", ""]
    for r in rs.values():
        m = missing(r)
        if m:
            asks.append(f'- `{r["report"]}`' + (f' (first level from `{r["base"]}`)' if r["kind"] == "drill" else "") + ": " + "; ".join(m))
    text = open(FINAL).read() if os.path.exists(FINAL) else ""
    text = text.split("\n## needs open target")[0].rstrip() + "\n\n" + "\n".join(asks) + "\n"
    open(FINAL, "w").write(text)
    print("wrote", AUDIT, len(rs), "rows;", len(asks) - 4, "reports need open targets")


main()
