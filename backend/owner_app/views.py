"""The website's config-driven report screen (SectionReportView): tiles from `sections.summary`, then tables with their own columns and footers.
A view here is the same config the website's screen uses, written once in Python: same labels, same order, same totals."""
from . import kit
from .kit import b

M = "money2"


def c(key, label, kind="text", total=None, get=None):
    """One column. total: 'sum' = the website adds the rows (paise); a summary key = that figure; None = no footer."""
    return {"key": key, "label": label, "kind": kind, "total": total, "get": get}


def money(key, label, total="sum"):
    return c(key, label, M, total)


def count(key, label, total="sum"):
    return c(key, label, "count", total)


def chip(key, label, get=None):
    return c(key, label, "text", None, get or (lambda r: str(r.get(key) or "").replace("_", " ")))


def human(key, label):
    return c(key, label, "text", None, lambda r: kit.human(r.get(key)))


def tiles(summary, spec, title=""):
    """[(key, label, kind)]: only the keys the answer carries, in the screen's order."""
    items = [b.tile(label, summary[key], M if kind == "money" else kind) for key, label, *rest in spec if key in summary for kind in [(rest or ["money"])[0]]]
    return b.tiles(items, title) if items else None


def table(ask, name, title, columns, rows, summary=None, link=None, note="", paged=True):
    """One table of the screen. The footer covers every row, never only the page."""
    total = {}
    for col in columns:
        if col["total"] == "sum":
            total[col["key"]] = kit.paise_sum(rows, col["key"]) if col["kind"] != "count" else (None if any(r.get(col["key"]) is None for r in rows) else sum(r[col["key"]] for r in rows))
        elif col["total"] and summary is not None:
            total[col["key"]] = summary.get(col["total"])
    shown, page = ask.table_page(name, rows) if paged else (rows, None)
    out = []
    for row in shown:
        line = {col["key"]: (col["get"](row) if col["get"] else row.get(col["key"])) for col in columns}
        if link:
            line["_open"] = link(row)
        out.append(line)
    if total:
        total[columns[0]["key"]] = "Total"
    block = b.table(f"{title} ({len(rows)})", [b.col(col["key"], col["label"], col["kind"]) for col in columns], out, total or None, note)
    block["name"] = name
    if page:
        block["page"] = page
    return block


def blocks(ask, data, view):
    """view: {tiles, tables: [name], titles: {name: title}, columns: {name: [c]}} over data['sections']."""
    sections = data.get("sections") or {}
    summary = sections.get("summary") or {}
    out = [] if ask.chosen.get("table") else [tiles(summary, view["tiles"])]
    for index, name in enumerate(view["tables"]):
        if ask.wants(name):
            out.append(table(ask, name, view.get("titles", {}).get(name) or name.replace("_", " "), view["columns"][name], sections.get(name) or [],
                             summary if index == 0 else None, link=view.get("links", {}).get(name)))
    return out
