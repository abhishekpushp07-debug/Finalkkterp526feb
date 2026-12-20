"""Phase 77 REQ-1200..1202 (test-side, read-only): TABS-MAP.md — every tab / section the app draws, its reports in screen
order and the field that places each, from the live catalogue (snapshot) and the app's own lists in src/content.ts.
Checks: a placed report the catalogue does not have (not shown), a catalogue line the app leaves out, a report twice in
one list where the catalogue lists it once, a story holding a bottom-bar module (F-7).
usage: python3 scripts/p77/tabs77.py [company]  → /app/mobile/TABS-MAP.md (+ the counts printed)
"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
CO = sys.argv[1] if len(sys.argv) > 1 else "ST7301"


def catalog():
    d = os.path.join(ROOT, ".snapshot", CO, "owner")
    m = json.load(open(os.path.join(d, "manifest.json")))["answers"]["/catalog"]
    return json.load(open(os.path.join(d, m["file"])))["body"], m["at"]


def app_lists():
    """STORIES / GRID / OTHER_BOOKS / BILL_TABS / PAYMENT_TABS exactly as src/content.ts has them."""
    src = open(os.path.join(ROOT, "src", "content.ts"), encoding="utf-8").read()
    strs = lambda t: re.findall(r'"([^"]+)"', t)  # noqa: E731
    stories = [{"key": k, "name": n, "ids": strs(i), "groups": strs(g)}
               for k, n, i, g in re.findall(r'key: "([^"]+)",\s*name: "([^"]+)",[^\[]*?ids: \[([^\]]*)\],\s*groups: \[([^\]]*)\]', src, re.S)]
    block = lambda name: src.split(f"export const {name} = [", 1)[1].split("];", 1)[0]  # noqa: E731
    grid = re.findall(r'id: "([^"]+)", name: "([^"]+)"', block("GRID"))
    tabs = {t: re.findall(r'key: "([^"]+)", label: "([^"]+)"', block(t)) for t in ("BILL_TABS", "PAYMENT_TABS")}
    return stories, grid, strs(block("OTHER_BOOKS")), tabs


def indexes(cat):
    idx = {r["id"]: r for g in cat["groups"] for r in g["reports"] if r.get("available")}
    spec = dict(idx)
    for r in list(idx.values()):
        for v in r.get("dikhao") or []:
            if v.get("available", True):
                spec.setdefault(v["id"], v)
    return idx, spec


def dupes(ids):
    return sorted({i for i in ids if i and ids.count(i) > 1})


def story_lines(st, cat, idx, spec=None):
    """src/content.ts storyReports: the story's ids (a view alone only when its report is not in the story), then its
    catalogue groups' reports; once each. Also: the ids not shown (not in this catalogue, or a view its report's chooser has)."""
    spec = spec or indexes(cat)[1]
    groups = [r["id"] for g in cat["groups"] if g["key"] in st["groups"] for r in g["reports"] if r.get("available") and not r.get("level_of")]
    has = lambda i: bool(i) and ((i in idx and i in st["ids"]) or i in groups)  # noqa: E731
    out = [i for i in st["ids"] if i in idx or (i in spec and not has(spec[i].get("form_of")))] + groups
    seen = set()
    return [i for i in out if not (i in seen or seen.add(i))], [i for i in st["ids"] if i not in out]


def all_reports(cat, idx, spec):
    """all-reports.tsx `lines`: home groups (with `also` lines), more, naye not listed above, every other report + views."""
    rows = []
    for g in cat["home"]:
        for r in g["reports"]:
            if r.get("available") and (r["report"] is None or r["report"] in idx):
                rows += [(f"home · {g['name']}", r["report"] or "(checking flow)", f"catalog.home[{g['key']}] n={r['n']}")]
                rows += [(f"home · {g['name']}", r["report"], f"catalog.home[{g['key']}] n={r['n']} also") for _ in r.get("also") or []]
    for g in cat["more"]:
        rows += [(f"more · {g['name']}", r["id"], f"catalog.more[{g['key']}]") for r in g["reports"] if r.get("available") and r["id"] in idx]
    seen = {x[1] for x in rows}
    for g in cat.get("naye", {}).get("groups") or []:
        new = [r["report"] for r in g["reports"] if r["report"] in spec and r["report"] not in seen]
        rows += [(f"naye · {g['name']}", i, f"catalog.naye.groups[{g['key']}]") for i in new]
        seen |= set(new)
    for g in cat["groups"]:
        for r in [x for x in g["reports"] if x.get("available") and not x.get("level_of")]:
            for i in [r["id"]] + [v["id"] for v in r.get("dikhao") or [] if v.get("available", True)]:
                if i not in seen:
                    seen.add(i)
                    rows.append((f"group · {g['name']}", i, f"catalog.groups[{g['key']}]" + ("" if i == r["id"] else f" dikhao of {r['id']}")))
    return rows


def home_rows(cat, idx, spec, stories, grid, books):
    rows = [("Pinned", i, "catalog.pinned.reports") for i in (cat.get("pinned") or {}).get("reports") or []]
    rows += [("Stories row", s, "app F-7 (src/content.ts STORIES) + catalog.naye.story") for s in stories]
    rows += [("Checking strip", "checking", "catalog.groups[checking]")] if "checking" in idx else []
    rows += [("Grid", i, "app F-8 grid (src/content.ts GRID)") for i, _ in grid if i in idx]
    rows += [("Books · Universal", "universal-report", "catalog.home[books] + /universal/options")] if "universal-report" in idx else []
    rows += [("Books · Other books", i, "app F-9 (src/content.ts OTHER_BOOKS)") for i in books if i in idx]
    for g in cat.get("naye", {}).get("groups") or []:
        rows += [(f"Naye · {g['name']}", r["report"], f"catalog.naye.groups[{g['key']}]") for r in g["reports"] if r["report"] in spec]
    return rows


def checks(cat, idx, spec, stories, grid, books, tabs, ar):
    issues = []
    placed = [("Grid", i) for i, _ in grid] + [("Other books", i) for i in books] + [(t, i) for t, xs in tabs.items() for i, _ in xs]
    issues += [f"{w}: `{i}` is not in the catalogue (not shown)" for w, i in placed if i not in (spec if w.endswith("TABS") else idx)]
    bottom = {i for xs in tabs.values() for i, _ in xs} | {"checking"}
    for st in stories:
        lines, _ = story_lines(st, cat, idx, spec)
        issues += [f"story {st['name']}: holds bottom-bar module `{i}` (F-7)" for i in lines if i in bottom]
    for sec in {s for s, _, _ in ar}:
        issues += [f"All Reports {sec}: `{i}` twice" for i in dupes([x[1] for x in ar if x[0] == sec and "also" not in x[2]])]
    cat_lines = [r["report"] for g in cat["home"] for r in g["reports"] if r["report"]] + [r["id"] for g in cat["more"] for r in g["reports"]]
    issues += [f"All Reports leaves out catalogue line `{i}`" for i in cat_lines if i not in {x[1] for x in ar}]
    issues += [f"All Reports leaves out `{i}`" for i, r in spec.items() if not r.get("level_of") and i not in {x[1] for x in ar}]
    return issues


def shown_stories(cat, idx, stories):
    """src/content.ts shownStories: stories with ≥ 1 report, the website's Important story at naye.story.place."""
    out = [(st["name"], story_lines(st, cat, idx)[0], f"app F-7 STORIES[{st['key']}] ids + catalog groups {st['groups']}") for st in stories]
    out = [x for x in out if x[1]]
    n = cat.get("naye") or {}
    imp = next((g for g in n.get("groups") or [] if g["key"] == (n.get("story") or {}).get("group")), None)
    if imp:
        out.insert(min(max(1, n["story"]["place"]) - 1, len(out)), (n["story"]["name"], [r["report"] for r in imp["reports"]], "catalog.naye.story"))
    return out


def write(cat, at, home, tabs, ar, shown, issues, names, gone=(), spec_of=None):
    spec_of = spec_of or {}
    nm = lambda i: names.get(i, i)  # noqa: E731
    out = [f"# TABS-MAP — where every report sits (Phase 77, live catalogue {CO} Owner, {at[:16]})", "",
           "Each tab / section in screen order, each report with the field that places it. `catalog.*` = the website's catalogue "
           "decides; `app F-n` = the owner's decided app layout (product overview F-7 stories, F-8 grid, F-9 other books, F-22 Bill, "
           "F-23 Payment); the catalogue has no tab field, so for those the check is: every report is in the catalogue and open to this person.", "",
           f"**Result: {len(issues)} placement differences, {sum('twice' in x for x in issues)} duplicates.**", ""]
    out += [f"- {x}" for x in issues] + ([""] if issues else [])
    out += ["Fixed in the app this phase (before: the same checks found 2):",
            "- Payment tab lost **Outstanding Receivables** (F-23): it is now a दिखाओ view of Outstanding Payables and the hub only knew "
            "catalogue reports → `src/Hub.tsx` uses `specIndex` (a view is shown alone, as Naye already does).",
            "- Ledgers story lost **Loans Register** (`register.loans`, now a view of Loan & Interest, which is not in that story) → "
            "`src/content.ts storyReports`: a story id that is a view is its own card when its report is not in the story; a view whose "
            "report is in the story stays behind that report's दिखाओ chooser (Labour, Salary, PC — no duplicate).", ""]
    sec = lambda title, rows: [f"## {title}", "", "| # | Section | Report | Placed by |", "|---|---|---|---|"] + [  # noqa: E731
        f"| {k} | {s} | {nm(i)} (`{i}`) | {f} |" for k, (s, i, f) in enumerate(rows, 1)] + [""]
    out += sec("Home tab", [(s, i if isinstance(i, str) else i, f) for s, i, f in home])
    for t, title in (("BILL_TABS", "Bill tab"), ("PAYMENT_TABS", "Payment tab")):
        out += sec(title, [(lab, i, f"app {'F-22' if t == 'BILL_TABS' else 'F-23'} (src/content.ts {t}); catalog group `{names.get('@' + i, '?')}`") for i, lab in tabs[t]])
    out += ["## Checking tab", "", "| # | Section | Report | Placed by |", "|---|---|---|---|",
            "| 1 | Checking dashboard (types, entries, decisions) | Checking (`checking`) | catalog.groups[checking]; data from GET /checking |", ""]
    out += sec("All Reports", ar)
    out += ["## Stories (row order, then each story's cards in order)", ""]
    for k, (name, ids, f) in enumerate(shown, 1):
        out += [f"{k}. **{name}** — placed by {f}: " + ", ".join(f"{nm(i)} (`{i}`)" for i in ids)]
    out += ["", "Story ids in src/content.ts not drawn (the website decides): " + "; ".join(f"{n}: " + ", ".join(
        f"`{i}`" + (f" (दिखाओ view of `{spec_of[i]}`, in this story)" if i in spec_of else " (not in this catalogue)") for i in g) for n, g in gone if g)]
    open(os.path.join(ROOT, "TABS-MAP.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")


def main():
    cat, at = catalog()
    idx, spec = indexes(cat)
    stories, grid, books, tabs = app_lists()
    names = {i: r["name"] for i, r in spec.items()} | {"@" + r["id"]: g["key"] for g in cat["groups"] for r in g["reports"]}
    names["(checking flow)"] = "Checking"
    shown = shown_stories(cat, idx, stories)
    home = home_rows(cat, idx, spec, [s[0] for s in shown], grid, books)
    ar = all_reports(cat, idx, spec)
    issues = checks(cat, idx, spec, stories, grid, books, tabs, ar)
    gone = [(st["name"], story_lines(st, cat, idx, spec)[1]) for st in stories]
    write(cat, at, home, tabs, ar, shown, issues, names, gone, {i: r.get("form_of") for i, r in spec.items() if r.get("form_of")})
    print("home", len(home), "bill", len(tabs["BILL_TABS"]), "payment", len(tabs["PAYMENT_TABS"]), "all-reports", len(ar), "stories", len(shown), "issues", issues)


if __name__ == "__main__":
    main()
