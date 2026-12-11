"""Pipeline 4.1 Pocket 5: Excel / PDF of a register with the filters on the person's screen, like the website's Detailed Reports
export: every row of every table (all pages, not just the one on screen; at most 10,000 rows like the website), its tiles and footers.
Only drawing: every figure is the report's own (the website address's), written as it is."""
import io

import xlsxwriter
from fastapi import HTTPException
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from universal_book.blocks import fmt
from universal_book.pdf import BOLD, REG

from . import registry

MOST_ROWS = 10_000   # the website's own export limit
RIGHT = "reports.export.export"
KIND = {"money2": "rupee", "date": "date"}   # other boxes as they are (quantities keep their decimals)


async def whole(reader: object, user: dict, report_id: str, query: dict) -> tuple[dict, dict]:
    """The report with every row of each paged table (the app's table pages, read one after another)."""
    section, ask = await registry.run(reader, user, report_id, {**query, "offset": 0, "limit": 200})
    tables = any(f["key"] == "table" for f in ask.spec["filters"])   # a report with several paged tables pages each by its name
    for block in [x for x in section["blocks"] if x.get("page")]:
        page = block["page"]
        while page["more"] and len(block["rows"]) < MOST_ROWS:
            more = {**query, "offset": page["offset"] + page["limit"], "limit": 200, **({"table": page.get("table") or block["name"]} if tables else {})}
            nxt = next(x for x in (await registry.run(reader, user, report_id, more))[0]["blocks"] if x.get("name") == block.get("name"))
            block["rows"] += nxt["rows"]
            page = nxt["page"]
        if page["more"]:
            raise HTTPException(409, f"Is export me {MOST_ROWS:,} se zyada entries hain. Tareekh ya site chhoti karke dobara Excel / PDF banaiye.")
    return section, ask


def text(value: object, kind: str) -> str:
    return fmt(value, KIND.get(kind, "text")) if value not in (None, "") else ""


def head(section: dict, ask: object) -> list[str]:
    words = ask.words if isinstance(ask.words, list) else []
    period = (ask.period or {}).get("text") if isinstance(ask.period, dict) else ""
    return [section.get("title") or "", period or "", " · ".join(f"{w['label']}: {w['text']}" for w in words if w.get("text") not in (None, "", "Sab"))]


def excel(section: dict, ask: object) -> bytes:
    out = io.BytesIO()
    book = xlsxwriter.Workbook(out, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
    sheet, bold, money = book.add_worksheet("Register"), book.add_format({"bold": True}), book.add_format({"num_format": "#,##0.00"})
    row = 0
    for line in head(section, ask):
        sheet.write(row, 0, line, bold)
        row += 1
    for block in section["blocks"]:
        row += 1
        for tile in block.get("items") or [] if block.get("type") == "tiles" else []:
            sheet.write(row, 0, tile["label"])
            sheet.write(row, 1, tile["value"], money if tile.get("kind") == "money2" else None)
            row += 1
        if block.get("type") != "table":
            continue
        sheet.write(row, 0, block["title"], bold)
        row += 1
        cols = block["columns"]
        for line in [{c["key"]: c["label"] for c in cols}, *block["rows"], *([block["total"]] if block.get("total") else [])]:
            for i, c in enumerate(cols):
                value = line.get(c["key"])
                sheet.write(row, i, value if isinstance(value, (int, float, str)) or value is None else str(value), money if c["kind"] == "money2" else None)
            row += 1
    book.close()
    return out.getvalue()


def pdf(section: dict, ask: object) -> bytes:
    out, small = io.BytesIO(), ParagraphStyle("s", fontName=REG, fontSize=7, leading=8.5)
    story = [Paragraph(line, ParagraphStyle("h", fontName=BOLD, fontSize=11 if i == 0 else 8, leading=13)) for i, line in enumerate(head(section, ask)) if line]
    grid = TableStyle([("FONTNAME", (0, 0), (-1, -1), REG), ("FONTSIZE", (0, 0), (-1, -1), 7), ("FONTNAME", (0, 0), (-1, 0), BOLD),
                       ("GRID", (0, 0), (-1, -1), 0.25, "#C9CED6"), ("VALIGN", (0, 0), (-1, -1), "TOP")])
    for block in section["blocks"]:
        if block.get("type") == "tiles" and block.get("items"):
            story += [Spacer(1, 6), Table([[t["label"], text(t["value"], t.get("kind", ""))] for t in block["items"]], style=grid, hAlign="LEFT")]
        if block.get("type") == "table":
            cols = block["columns"]
            lines = [[c["label"] for c in cols], *[[Paragraph(text(r.get(c["key"]), c["kind"]), small) for c in cols] for r in [*block["rows"], *([block["total"]] if block.get("total") else [])]]]
            story += [Spacer(1, 8), Paragraph(block["title"], ParagraphStyle("t", fontName=BOLD, fontSize=8)), Table(lines, style=grid, repeatRows=1)]
    SimpleDocTemplate(out, pagesize=landscape(A4), leftMargin=18, rightMargin=18, topMargin=18, bottomMargin=18).build(story)
    return out.getvalue()


async def make(reader: object, user: dict, report_id: str, fmt_name: str, query: dict) -> tuple[bytes, str, str]:
    spec = registry.find(report_id)
    if fmt_name not in ("excel", "pdf") or not spec.get("files"):
        raise HTTPException(404, "Is report ki Excel / PDF nahi banti")
    if not (user.get("is_owner") or user.get("is_super_admin") or RIGHT in user.get("permission_keys", [])):
        raise HTTPException(403, "Excel / PDF ka haq (Reports export) aapke paas website par nahi hai.")
    section, ask = await whole(reader, user, report_id, query)
    name = report_id.replace(".", "_")
    if fmt_name == "excel":
        return excel(section, ask), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", f'attachment; filename="{name}.xlsx"'
    return pdf(section, ask), "application/pdf", f'attachment; filename="{name}.pdf"'
