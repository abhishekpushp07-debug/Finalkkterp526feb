"""Phase 65 (test-side): Python mirror of src/report/anatomy.ts — what a card shows (title · hero · second line) and what its
facts sheet lists (every field, website labels and order), so the harness can compare values and prove nothing is lost.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from harness import show  # noqa: E402
from fmt import cap, de_iso  # noqa: E402

MONEY = {"money2", "money"}
FIGURE = MONEY | {"count", "qty", "number", "pct"}


def filled(row, c):
    return row.get(c["key"]) not in (None, "") and c["key"] in row


def cell(row, c):
    return show(row.get(c["key"]), c["kind"]) if c else ""


def text(row, c):
    v = row.get(c["key"]) if c else None
    return "" if v in (None, "") else show(v, c["kind"])


def stacked(row, col, cols):
    """src/report/above.ts stacked()."""
    own = text(row, col)
    if not col.get("above"):
        return own or show(None, col["kind"]), None
    under = text(row, next((c for c in cols if c["key"] == col["above"]), None))
    if not own and not under:
        return show(None, col["kind"]), None
    if not own or not under:
        return own or under, None
    if own.strip().lower() == under.strip().lower():
        return own, None
    return own, under


def parts(cols):
    under = {c["above"] for c in cols if c.get("above")}
    shown = [c for c in cols if c["key"] not in under]
    main = next((c for c in shown if c["kind"] == "text"), shown[0] if shown else None)
    hero = next((c for c in shown if c.get("hero") is True and c is not main), None) or next((c for c in shown if c["kind"] in MONEY and c is not main), None) \
        or next((c for c in shown if c["kind"] in FIGURE and c is not main), None)
    return main, hero, [c for c in shown if c is not main and c is not hero]


def row_card(row, cols):
    main, hero, rest = parts(cols)
    top, below = stacked(row, main, cols) if main else ("", None)
    nxt = next((c for c in rest if (stacked(row, c, cols)[0] != show(None, c["kind"]) if c.get("above") else filled(row, c))), None)
    second = below
    if second is None and nxt:
        v = stacked(row, nxt, cols)[0] if nxt.get("above") else cell(row, nxt)
        second = v if nxt["kind"] in ("text", "date") else f"{cap(nxt['label'])}: {v}"
    return {"title": top, "hero": cell(row, hero) if hero else None, "second": second, "hero_col": hero["key"] if hero else None}


UUID = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.I)


def technical(c, v):
    return bool(re.search(r"(^|_)ids?$", c["key"], re.I)) or bool(UUID.search(v if isinstance(v, str) else json.dumps(v if v is not None else "")))


def link(o):
    """Phase 66: the card's own website open as the sheet's first line (label "Aage", the website title or "Kholo")."""
    return [("Aage", o.get("title") or "Kholo")] if o else []


def row_facts(row, cols):
    """Sheet order: the link line, the fields in website order, then the ids (under the opened "Technical" section)."""
    f = [(c["label"], cell(row, c), technical(c, row.get(c["key"]))) for c in cols if c["key"] in row]
    note = [("", row["_note"])] if isinstance(row.get("_note"), str) and row["_note"] else []  # Phase 68: the line's website note
    return link(row.get("_open")) + [(a, b) for a, b, t in f if not t] + [(a, b) for a, b, t in f if t] + note  # Phase 78: the note last


def tile_facts(t):
    return link(t.get("open") if not t.get("lock") else None) + [(t["label"], show(t.get("value"), t.get("kind")))] + ([("", t["sub"])] if t.get("sub") else [])


def opens_here(o, listed):
    """src/report/route.ts targetOf() != unknown."""
    if not isinstance(o, dict):
        return False
    if isinstance(o.get("report"), str) and o["report"]:
        return o["report"] in listed
    m = o.get("master")
    if isinstance(m, dict) and m.get("key") and m.get("id"):
        return True
    ref = o.get("checking") if isinstance(o.get("checking"), dict) else o.get("entry") if isinstance(o.get("entry"), dict) else None
    if not ref or not ref.get("module") or not ref.get("id"):
        return False
    return isinstance(o.get("checking"), dict) or str(o.get("path", "")).startswith(("/checking/", "/entries/"))


def cards(answer, listed):
    """Every card of the answer: testID, what the card shows, its facts, and whether a tap drills."""
    out = []

    def walk(blocks, prefix):
        for i, b in enumerate(blocks):
            bid = f"{prefix}-{i}"
            if b.get("type") == "tiles":
                for j, t in enumerate(b.get("items") or []):
                    drills = opens_here(b.get("open"), listed) or bool(not t.get("lock") and opens_here(t.get("open"), listed))
                    has = t.get("value") not in (None, "")  # REQ-970: no figure → no hero slot
                    v = show(t.get("value"), t.get("kind"))
                    out.append({"tid": f"block-{bid}-tile-{j}", "kind": "tile", "show": [cap(de_iso(t["label"]))] + ([v] if has else []) + ([de_iso(t["sub"])] if t.get("sub") else []),
                                "exact": {f"block-{bid}-tile-{j}-value": v} if has else {}, "facts": tile_facts(t), "drills": drills, "open": b.get("open") or t.get("open"), "tab": t.get("on") is not None,
                                "whole": bool(b.get("open"))})
            elif b.get("type") == "table":
                rows = [(f"row-{bid}-r{r}", row) for r, row in enumerate(b.get("rows") or [])] + ([(f"total-{bid}-total", b["total"])] if b.get("total") else [])
                for tid, row in rows:
                    row = {**row, "_open": b["open"]} if b.get("open") and not row.get("_open") and tid.startswith("row-") else row  # Phase 78: block.open → every line (not the total)
                    rc, o = row_card(row, b["columns"]), row.get("_open") or {}
                    drills = opens_here(o, listed)
                    out.append({"tid": tid, "kind": "row", "show": [x for x in (rc["title"], rc["hero"], rc["second"]) if x],
                                "exact": {f"{tid}-amount": rc["hero"]} if rc["hero"] else {}, "facts": row_facts(row, b["columns"]), "open": row.get("_open"),
                                "drills": bool(drills), "table": b.get("title") or b.get("name"), "hero_col": rc["hero_col"],
                                "paged_total": tid.startswith("total-") and bool((b.get("page") or {}).get("more"))})

    walk(answer.get("blocks") or [], "b")
    for e in answer.get("entities") or []:
        walk(e.get("blocks") or [], f"e-{e['key']}")
    return out
