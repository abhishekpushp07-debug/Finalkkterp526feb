"""The book as an Excel file: one sheet per chapter. A chapter that has pages (parties, sites, items, cards) also gets
one row per page, and the tables of its pages stacked into sheets that can be filtered. Excel always holds full rupees."""
import io
import re
from collections import Counter

import xlsxwriter

NUMBER = {"money": "#,##0.00", "rupee": "#,##0.00", "qty": "#,##0.###", "count": "#,##0", "pct": '0.0" %"', "num": "#,##0.##"}
BAD = re.compile(r"[\[\]:*?/\\]")
TAIL = re.compile(r"\s*[·(].*$")


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def kind_of(row, col):
    return col["kind"] if col["kind"] != "auto" else row.get("kind", "money")


class Pen:
    def __init__(self):
        self.out = io.BytesIO()
        self.book = xlsxwriter.Workbook(self.out, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
        make = self.book.add_format
        self.bold, self.note = make({"bold": True}), make({"italic": True, "font_color": "#5B6577"})
        self.title, self.label = make({"bold": True, "font_size": 14, "font_color": "#101B3F"}), make({"bold": True, "font_color": "#9A7A32"})
        self.head = make({"bold": True, "bg_color": "#0E6B6B", "font_color": "#FFFFFF", "border": 1, "text_wrap": True, "valign": "vcenter"})
        self.formats, self.names = {}, set()

    def number(self, kind, bold=False):
        if (kind, bold) not in self.formats:
            self.formats[(kind, bold)] = self.book.add_format({"num_format": NUMBER.get(kind, "General"), "bold": bold})
        return self.formats[(kind, bold)]

    def sheet(self, name):
        base = BAD.sub(" ", name).strip()[:31] or "Sheet"
        clean, count = base, 2
        while clean.lower() in self.names:
            clean, count = base[:31 - len(str(count)) - 1] + f" {count}", count + 1
        self.names.add(clean.lower())
        return Sheet(self, self.book.add_worksheet(clean), clean)


class Sheet:
    def __init__(self, pen, ws, name):
        self.pen, self.ws, self.name, self.row, self.wide = pen, ws, name, 0, {}

    def put(self, col, value, kind="text", bold=False, fmt=None):
        if value is None or value == "":
            return
        if is_number(value):
            self.ws.write_number(self.row, col, value, fmt or self.pen.number(kind if kind in NUMBER else "num", bold))
            width = 15
        else:
            self.ws.write_string(self.row, col, str(value), fmt or (self.pen.bold if bold else None))
            width = len(str(value)) + 2
        self.wide[col] = min(max(self.wide.get(col, 9), width), 60)

    def line(self, values, fmt=None, bold=False):
        for col, value in enumerate(values):
            self.put(col, value, bold=bold, fmt=fmt)
        self.row += 1

    def cells(self, row, cols, start=0, bold=False):
        for at, col in enumerate(cols, start):
            self.put(at, row.get(col["key"]), kind_of(row, col), bold)
        self.row += 1

    def done(self, freeze=False):
        for col, width in self.wide.items():
            self.ws.set_column(col, col, width)
        if freeze:
            self.ws.freeze_panes(1, 1)


def write(sheet, block):
    pen, kind = sheet.pen, block["type"]
    if kind == "headline":
        sheet.put(0, block["label"], fmt=pen.label)
        sheet.put(1, block["value"], block["kind"], bold=True)
        sheet.put(2, block.get("sub"))
        sheet.row += 1
        if block.get("was") is not None:
            sheet.put(0, "Earlier period")
            sheet.put(1, block["was"], block["kind"])
            sheet.row += 1
    elif kind == "bullets":
        for text in block["items"]:
            sheet.line([text])
    elif kind == "tiles":
        compared = any(item.get("was") is not None for item in block["items"])
        sheet.line([block.get("title") or "Figures", "Value", "Note", *(["Earlier period", "Change"] if compared else [])], pen.head)
        for item in block["items"]:
            sheet.put(0, item["label"])
            sheet.put(1, item["value"], item["kind"])
            sheet.put(2, item.get("sub"))
            if item.get("was") is not None and is_number(item["value"]):
                sheet.put(3, item["was"], item["kind"])
                sheet.put(4, item["value"] - item["was"], item["kind"])
            sheet.row += 1
    elif kind == "donut":
        total = sum(s["value"] for s in block["slices"]) or 1
        sheet.line([block["title"], "Value", "Share"], pen.head)
        for piece in block["slices"]:
            sheet.put(0, piece["label"])
            sheet.put(1, piece["value"], block["kind"])
            sheet.put(2, piece["value"] / total * 100, "pct")
            sheet.row += 1
    elif kind == "bars":
        sheet.line([block["title"], "Value"], pen.head)
        for row in block["rows"]:
            sheet.put(0, row["label"])
            sheet.put(1, row["value"], block["kind"])
            sheet.row += 1
    elif kind == "columns":
        sheet.line([block["title"], *(s["name"] for s in block["series"])], pen.head)
        for index, name in enumerate(block["categories"]):
            sheet.put(0, name)
            for at, one in enumerate(block["series"], 1):
                sheet.put(at, one["values"][index], block["kind"])
            sheet.row += 1
    elif kind == "table":
        sheet.line([block["title"]], bold=True)
        sheet.line([col["label"] for col in block["columns"]], pen.head)
        for row in block["rows"]:
            sheet.cells(row, block["columns"], bold=bool(row.get("_total")))
        if block.get("total"):
            sheet.cells(block["total"], block["columns"], bold=True)
        if block.get("note"):
            sheet.line([block["note"]], pen.note)
    elif kind == "facts":
        for label, text in block["items"]:
            sheet.put(0, label, bold=True)
            sheet.put(1, text)
            sheet.row += 1
    elif kind == "note":
        sheet.line([block["text"]], pen.note)
    elif kind == "heading":
        sheet.line([block["text"]], pen.title)
    sheet.row += 1


def page_list(pen, section):
    """One row per page: name, details, status, the headline and every tile."""
    label, pages = section["entity_label"] or "Page", section["entities"]
    tiles, facts = {}, {}
    for page in pages:
        for block in page["blocks"]:
            if block["type"] == "tiles":
                tiles.update({item["label"]: item["kind"] for item in block["items"]})
            elif block["type"] == "facts":
                facts.update({item[0]: 1 for item in block["items"]})
    sheet = pen.sheet(f"{label} list")
    sheet.line([label, "Details", "Status", "Headline", "Headline value", *tiles, *facts], pen.head)
    for page in pages:
        head = next((x for x in page["blocks"] if x["type"] == "headline"), None)
        have = {item["label"]: item for x in page["blocks"] if x["type"] == "tiles" for item in x["items"]}
        said = {item[0]: item[1] for x in page["blocks"] if x["type"] == "facts" for item in x["items"]}
        sheet.put(0, page["title"])
        sheet.put(1, page.get("subtitle"))
        sheet.put(2, page.get("tag"))
        if head:
            sheet.put(3, head["label"])
            sheet.put(4, head["value"], head["kind"])
        for at, (name, kind) in enumerate(tiles.items(), 5):
            sheet.put(at, (have.get(name) or {}).get("value"), kind)
        for at, name in enumerate(facts, 5 + len(tiles)):
            sheet.put(at, said.get(name))
        sheet.row += 1
    sheet.ws.autofilter(0, 0, max(sheet.row - 1, 0), 4 + len(tiles) + len(facts))
    sheet.done(freeze=True)


def page_tables(pen, section):
    """Tables of the same shape on every page become one sheet, with the page name in the first column."""
    label, groups = section["entity_label"] or "Page", {}
    for page in section["entities"]:
        for block in page["blocks"]:
            if block["type"] != "table":
                continue
            shape = tuple(col["label"] for col in block["columns"])
            group = groups.setdefault(shape, {"cols": block["columns"], "titles": Counter(), "rows": []})
            title = TAIL.sub("", block["title"])
            group["titles"][title] += 1
            group["rows"] += [(page["title"], title, row) for row in block["rows"] if not row.get("_total")]
    for group in groups.values():
        named = len(group["titles"]) > 1
        sheet = pen.sheet(f"{label} · {group['titles'].most_common(1)[0][0]}")
        sheet.line([label, *(["Table"] if named else []), *(col["label"] for col in group["cols"])], pen.head)
        for name, title, row in group["rows"]:
            sheet.put(0, name)
            if named:
                sheet.put(1, title)
            sheet.cells(row, group["cols"], start=2 if named else 1)
        sheet.ws.autofilter(0, 0, max(sheet.row - 1, 0), len(group["cols"]) + (1 if named else 0))
        sheet.done(freeze=True)


def render(book):
    pen, meta = Pen(), book["meta"]
    cover = pen.sheet("Book")
    cover.line([meta["title"]], pen.title)
    checks = meta.get("checks")
    for name, text in (("Company", meta["company"]), ("Filters", meta["scope"]), ("Period", meta["period"]["text"]),
                       ("Compared with", meta["compare"] and f"{meta['compare']['text']} ({meta['compare']['label']})"),
                       ("Prepared", f"{meta['generated_at']} by {meta['generated_by']}"), ("Reference", meta["ref"]),
                       ("Checks", checks and f"{checks['passed']} of {checks['total']} tie to source"),
                       ("Could not be read", ", ".join(meta.get("failed") or [])), ("Amounts", "Full rupees in every sheet")):
        if text:
            cover.put(0, name, bold=True)
            cover.put(1, text)
            cover.row += 1
    cover.row += 1
    cover.line(["Chapter", "Pages of its own"], pen.head)
    for section in book["sections"]:
        cover.line([section["title"], len(section["entities"]) or None])
    cover.done()
    for section in book["sections"]:
        sheet = pen.sheet(section["title"])
        sheet.line([section["title"]], pen.title)
        sheet.line([section.get("used")], pen.note)
        sheet.row += 1
        for block in section["blocks"]:
            write(sheet, block)
        sheet.done()
        if section["entities"]:
            page_list(pen, section)
            page_tables(pen, section)
    pen.book.close()
    return pen.out.getvalue()
