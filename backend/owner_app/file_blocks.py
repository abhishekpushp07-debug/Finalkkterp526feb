"""R-BUG-562 / 566 (16 Dec 2026): what a report's Excel / PDF carries besides its tables and tiles: every note (like "Needs review: …"), facts,
a table's own note, and every entity card (Subcontract cards) with its own blocks, in screen order. Drawn as label lines; no figure is changed."""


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
