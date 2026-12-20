"""Phase 66 REQ-989 (test-side): keep WEBSITE-FINAL.md "needs open target" current. The source is the live Phase 64 audit
(every card the website gave no `open`: tiles, headlines, facts, rows per table). It is saved compactly in
reports-check/audit64/needs-open.json so it survives /tmp. Each line may carry a suggested target, but only a report
from the website's own catalogue: the catalogue report whose name shares the most words with the card label
(at least 2 shared words), and never the same report.
usage: python3 scripts/p66/needs_open.py
"""
import glob
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SAVED = os.path.join(HERE, "..", "..", "reports-check", "audit64", "needs-open.json")
FINAL = "/app/memory/product/WEBSITE-FINAL.md"
STOP = {"of", "and", "the", "to", "by", "a", "in", "for", "on", "with", "total", "report", "entries", "entry", "rows", "register", "summary",
        "details", "list", "all", "count", "amount", "value", "tab", "behind", "ko", "dena", "baaki", "net", "table", "type", "by"}


def words(x):
    return {w for w in re.findall(r"[a-z0-9]+", (x or "").lower()) if w not in STOP}


def collect():
    rows = {}
    for f in sorted(glob.glob("/tmp/p64/audit-*.jsonl")):
        for x in open(f):
            r = json.loads(x)
            miss, tables = [], {}
            for c in r.get("cards") or []:
                if c["open"]:
                    continue
                if c["kind"] == "row":
                    t = tables.setdefault(c["label"], {"kind": "row", "label": c["label"], "n": 0, "page": 0})
                    t["n"] += 1
                    t["page"] += bool(c.get("page_only"))
                else:
                    miss.append({"kind": c["kind"], "label": c["label"], "block": c.get("block")})
            miss += list(tables.values())
            if miss:
                rows[r["key"]] = {"report": r["report"], "base": r.get("base"), "kind": r["kind"], "missing": miss}
    if rows:
        json.dump(rows, open(SAVED, "w"), ensure_ascii=False)
    return rows or json.load(open(SAVED))


def catalogue():
    f = "/tmp/p64/catalog.json" if os.path.exists("/tmp/p64/catalog.json") else os.path.join(HERE, "..", "..", ".snapshot", "ST7301", "owner", "catalog.json")
    c = json.load(open(f))
    c = c.get("body", c)
    return [(r["id"], r["name"]) for g in c["groups"] for r in g["reports"] if not r.get("level_of")]  # main reports only


def suggest(label, own, cat):
    lw, best = words(label), None
    for rid, name in cat:
        if rid == own:
            continue
        n = len(lw & words(name))
        if n >= 2 and (not best or n > best[0]):
            best = (n, rid, name)
    return f' → suggest `{best[1]}` ("{best[2]}")' if best else ""


def lines(rows, cat):
    out = ["## needs open target", "",
           "Draft, not sent. Every card / tile / row the app shows that the website answer gives no `open` (so a tap can only show its facts sheet). "
           "Suggested targets are only reports from the website's own catalogue (by name); the website decides. One line per report (live audit 18 Dec).", ""]
    for r in rows.values():
        seen, tables = {}, {}
        for m in r["missing"]:
            if m["kind"] == "row":
                tables[m["label"]] = [m["n"], m["page"]]
            else:
                key = f'{m["kind"]} "{m["label"]}"' + (f' (in "{m["block"]}")' if m.get("block") else "")
                seen.setdefault(key, suggest(m["label"], r["report"], cat))
        parts = [k + v for k, v in seen.items()] + [f'table "{t}": {n} row(s) without open' + (f", {p} only a website page path" if p else "") + suggest(t, r["report"], cat) for t, (n, p) in tables.items()]
        out.append(f'- `{r["report"]}`' + (f' (first level from `{r["base"]}`)' if r["kind"] == "drill" else "") + ": " + "; ".join(parts))
    return out


def main():
    rows, cat = collect(), catalogue()
    text = open(FINAL).read()
    head, _, rest = text.partition("\n## needs open target")
    tail = rest.split("\n## ", 1)[1] if "\n## " in rest else ""
    sec = lines(rows, cat)
    open(FINAL, "w").write(head.rstrip() + "\n\n" + "\n".join(sec) + ("\n\n## " + tail if tail else "\n"))
    print(len(sec) - 4, "reports;", sum(1 for x in sec if "suggest" in x), "lines with a suggestion")


main()
