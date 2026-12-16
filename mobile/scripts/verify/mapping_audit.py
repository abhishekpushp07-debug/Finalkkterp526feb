"""Pocket 4 (Phase 37): every report the app maps (stories, grid, other books, Bill / Payment tabs; src/content.ts) against
the 5.1.0 catalog (ST7301 Owner, .snapshot). A target not in the catalog is hidden by the app (it filters by the catalog);
a target that is now a दिखाओ view of a catalog report is reachable through that report's chooser.
usage: python3 scripts/verify/mapping_audit.py
"""
import json
import re

src = open("/app/mobile/src/content.ts", encoding="utf-8").read()
cat = json.load(open("/app/mobile/.snapshot/ST7301/owner/catalog.json"))["body"]
have = {r["id"] for g in cat["groups"] for r in g["reports"] if r.get("available")}
views = {v["id"]: r["id"] for g in cat["groups"] for r in g["reports"] for v in (r.get("dikhao") or [])}
groups = {g["key"] for g in cat["groups"]}


def block(name):
    a = src.index(f"export const {name}")
    return src[a: src.index("\n];", a)]


rows = []
for line in block("STORIES").split("\n  { key: ")[1:]:
    key = line.split('"')[1]
    ids = re.findall(r'"([^"]+)"', line.split("ids: [", 1)[1].split("]", 1)[0])
    grp = re.findall(r'"([^"]+)"', line.split("groups: [", 1)[1].split("]", 1)[0])
    rows += [(f"story {key}", i) for i in ids] + [(f"story {key} (group)", f"group:{g}") for g in grp]
rows += [("grid", i) for i in re.findall(r'id: "([^"]+)"', block("GRID"))]
rows += [("other books", i) for i in re.findall(r'"([^"]+)"', re.search(r"export const OTHER_BOOKS = \[([^\]]*)\]", src).group(1))]
rows += [("bill tab", i) for i in re.findall(r'key: "([^"]+)"', block("BILL_TABS"))]
rows += [("payment tab", i) for i in re.findall(r'key: "([^"]+)"', block("PAYMENT_TABS"))]
shown, hidden = 0, []
for where, t in rows:
    if t.startswith("group:"):
        ok = t[6:] in groups
    else:
        ok = t in have
    if ok:
        shown += 1
    else:
        hidden.append((where, t, f"view of {views[t]}" if t in views else "not in the catalog"))
print(f"targets {len(rows)}, shown {shown}, hidden {len(hidden)}")
for h in hidden:
    print(" | ".join(h))
