"""R-BUG-562 / 566 (16 Dec 2026): what a report's Excel / PDF carries besides its tables and tiles: every note (like "Needs review: …"), facts,
a table's own note, and every entity card (Subcontract cards) with its own blocks, in screen order. Drawn as label lines; no figure is changed
(R-BUG-600: a report paged by cursor shows the totals of the page on screen, so its file adds up every page's money tiles and footer)."""


def line(label: object, value: object = "", kind: str = "") -> dict:
    return {"type": "tiles", "items": [{"label": str(label), "value": value, "kind": kind}]}


def flat(blocks: list) -> list:
    out = []
    for x in [x for x in blocks if x]:
        if x.get("type") == "note":
            out.append(line(x.get("text") or ""))
        elif x.get("type") == "facts":
            head = [{"label": x["title"], "value": ""}] if x.get("title") else []
            out.append({"type": "tiles", "items": head + [{"label": str(k), "value": v} for k, v in x.get("items") or []]})
        else:
            out += [x, *([line(x["note"])] if x.get("type") == "table" and x.get("note") else [])]
    return out


def plain(section: dict) -> dict:
    """The section with only blocks a file can draw (tiles / table): its own blocks, then each entity card under its title."""
    cards = [y for e in section.get("entities") or [] for y in [line(" · ".join(x for x in (e.get("title"), e.get("subtitle")) if x)), *flat(e.get("blocks") or [])]]
    return {**section, "blocks": flat(section.get("blocks") or []) + cards}


def plus(mine: dict, theirs: dict, keys: list) -> None:
    for key in keys:
        if isinstance(theirs.get(key), (int, float)) and not isinstance(theirs.get(key), bool):
            mine[key] = round((mine.get(key) or 0) + theirs[key], 2)


def next_table(again: dict, section: dict, block: dict, cursor: bool) -> dict:
    """The same table in the next page's answer (R-BUG-561: tables only); paged by cursor (Loan interest), its page totals are added in."""
    nxt = next(x for x in again["blocks"] if x and x.get("type") == "table" and x.get("name") == block.get("name"))
    if cursor:
        for mine, theirs in zip(*([x for x in part["blocks"] if x and x.get("type") == "tiles"] for part in (section, again)), strict=False):
            for a, b in zip(mine["items"], theirs["items"], strict=False):
                plus(a, b, ["value"] if a.get("kind") == "money2" and a["label"] == b["label"] else [])
        if block.get("total") and nxt.get("total"):
            plus(block["total"], nxt["total"], [c["key"] for c in block["columns"] if c["kind"] == "money2"])
    return nxt
