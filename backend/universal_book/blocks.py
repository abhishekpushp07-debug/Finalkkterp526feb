"""Blocks a book page is made of, and how a number is written."""
import math
from datetime import date

TONES = ("navy", "teal", "blue", "green", "purple", "rose", "gold", "slate")


def col(key, label, kind="text", **extra):
    return {"key": key, "label": label, "kind": kind, **extra}


def headline(label, value, kind="money", sub="", was=None):
    return {"type": "headline", "label": label, "value": value, "kind": kind, "sub": sub, "was": was}


def bullets(items):
    return {"type": "bullets", "items": [i for i in items if i]}


def tile(label, value, kind="money", tone=None, sub="", was=None):
    return {"label": label, "value": value, "kind": kind, "tone": tone, "sub": sub, "was": was}


def tiles(items, title=""):
    for index, item in enumerate(items):
        item["tone"] = item["tone"] or TONES[index % len(TONES)]
    return {"type": "tiles", "title": title, "items": items}


def donut(title, slices, kind="money", center=""):
    rows = [{"label": label, "value": value} for label, value in slices if value and value > 0]
    return {"type": "donut", "title": title, "kind": kind, "center": center, "slices": rows}


def bars(title, rows, kind="money", limit=20):
    rows = [{"label": label, "value": value} for label, value in rows if value]
    return {"type": "bars", "title": title, "kind": kind, "rows": rows[:limit], "more": max(0, len(rows) - limit)}


def columns(title, categories, series, kind="money"):
    return {"type": "columns", "title": title, "kind": kind, "categories": categories,
            "series": [{"name": name, "values": values} for name, values in series]}


def table(title, cols, rows, total=None, note="", heat=()):
    return {"type": "table", "title": title, "columns": cols, "rows": rows, "total": total, "note": note, "heat": list(heat)}


def facts(items, title=""):
    return {"type": "facts", "title": title, "items": [[label, str(text)] for label, text in items if text not in (None, "")]}


def note(text):
    return {"type": "note", "text": text}


def heading(text):
    return {"type": "heading", "text": text}


def entity(key, title, subtitle, blocks, tag=""):
    return {"key": key, "title": title, "subtitle": subtitle, "tag": tag, "blocks": [b for b in blocks if b]}


def section(key, title, tagline, blocks, entities=None, entity_label="", used=""):
    return {"key": key, "title": title, "tagline": tagline, "used": used, "blocks": [b for b in blocks if b],
            "entities": entities or [], "entity_label": entity_label}


def filled(block):
    """False for a chart or table that has nothing to show."""
    return bool(block and (block.get("rows") or block.get("slices") or block.get("items") or block.get("text") or block.get("series")
                           or block["type"] == "headline"))


def many(count, one, more=None):
    """'1 party' / '3 parties': a count with its word."""
    return f"{grouped(half_up(count))} {one if count == 1 else more or one + 's'}"


def half_up(value, places=0):
    """The size of a number, scaled and rounded half-up to a whole number. The screen rounds with the very same sum."""
    return math.floor(abs(float(value)) * 10 ** places + 0.5)


def grouped(whole):
    """Indian digit grouping of a whole number: 12,34,567."""
    text = str(whole)
    head, tail, parts = text[:-3], text[-3:], []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts + [tail])


def minus(value, digits):
    return "−" if float(value) < 0 and digits else ""


def money_text(value, unit="exact", compact=False):
    value = float(value or 0)
    for word, size, wanted in ((" Cr", 1e7, "cr"), (" L", 1e5, "lakh")):
        if unit == wanted or (unit == "auto" and compact and abs(value) >= size):
            digits = half_up(value / size, 2)
            return f"{minus(value, digits)}₹{grouped(digits // 100)}.{digits % 100:02d}{word}"
    digits = half_up(value)
    return f"{minus(value, digits)}₹{grouped(digits)}"


def fmt(value, kind="text", unit="auto", compact=False):
    """One writer for the PDF and for sentences; the screen writes the same raw value with the same rules (bookFormat.js)."""
    if value is None or value == "":
        return "—"
    if kind == "money":
        return money_text(value, unit, compact)
    if kind == "rupee":   # money to the paisa, for the CA Master Book
        digits = half_up(value, 2)
        return f"{minus(value, digits)}{grouped(digits // 100)}.{digits % 100:02d}"
    if kind == "qty":
        digits = half_up(value, 3)
        part = f"{digits % 1000:03d}".rstrip("0")
        return minus(value, digits) + grouped(digits // 1000) + (f".{part}" if part else "")
    if kind == "count":
        digits = half_up(value)
        return minus(value, digits) + grouped(digits)
    if kind == "pct":
        digits = half_up(value, 1)
        return f"{minus(value, digits)}{grouped(digits // 10)}.{digits % 10} %"
    if kind in ("date", "month"):
        try:
            return date.fromisoformat(str(value)[:10]).strftime("%d %b %Y") if kind == "date" else date.fromisoformat(str(value)[:7] + "-01").strftime("%b %Y")
        except ValueError:
            return str(value)
    return str(value)


def change(now, was):
    """(difference, percent or None) between the selected period and the earlier one."""
    if was is None or now is None:
        return None, None
    diff = now - was
    return diff, (diff / abs(was) * 100 if was else None)
