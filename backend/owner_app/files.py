"""Pipeline 4.1 Pocket 5: Excel / PDF of a register with the filters on the person's screen, like the website's Detailed Reports
export: every row of every table (all pages, not just the one on screen; at most 10,000 rows like the website), its tiles and footers.
Only drawing: every figure is the report's own (the website address's), written as it is."""
import asyncio
import io

import xlsxwriter
from fastapi import HTTPException
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Spacer, Table, TableStyle

from universal_book.blocks import fmt
from universal_book.pdf import BOLD, REG

from . import file_blocks, pdf_text, registry

MOST_ROWS = 10_000   # the website's own export limit
RIGHT = "reports.export.export"
KIND = {"money2": "rupee", "date": "date"}   # other boxes as they are (quantities keep their decimals)
WIDE = landscape(A4)[0] - 36 - 12   # the page less its margins and the table's own padding


async def whole(reader: object, user: dict, report_id: str, query: dict) -> tuple[dict, dict]:
    """The report with every row of each paged table (the app's table pages, read one after another)."""
    keys = {f["key"] for f in registry.find(report_id)["filters"]}   # W-28: pages by offset, by cursor (`after`: Loan interest) or not at all
    section, ask = await registry.run(reader, user, report_id, {**query, **({"offset": 0, "limit": 200} if "limit" in keys else {})})
    for block in [x for x in section["blocks"] if x.get("page")]:
        page = block["page"]
        while page["more"] and len(block["rows"]) < MOST_ROWS:
            more = {**query, "after": page["after"]} if "after" in page else {**query, "offset": page["offset"] + page["limit"], "limit": 200, **({"table": page.get("table") or block["name"]} if "table" in keys else {})}
            nxt = next(x for x in (await registry.run(reader, user, report_id, more))[0]["blocks"] if x and x.get("type") == "table" and x.get("name") == block.get("name"))   # R-BUG-561: tables only
            block["rows"], page = block["rows"] + nxt["rows"], nxt["page"]
        if page["more"]:
            raise HTTPException(409, f"Is export me {MOST_ROWS:,} se zyada entries hain. Tareekh ya site chhoti karke dobara Excel / PDF banaiye.")
    return file_blocks.plain(section), ask   # R-BUG-562 / 566: notes, facts and entity cards too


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
    lines = head(section, ask)
    for row, line in enumerate(lines):
        sheet.write(row, 0, line, bold)
    row = len(lines)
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
    out, small, bold = io.BytesIO(), ParagraphStyle("s", fontName=REG, fontSize=7, leading=8.5), ParagraphStyle("b", fontName=BOLD, fontSize=7, leading=8.5)
    story = [pdf_text.para(line, ParagraphStyle("h", fontName=BOLD, fontSize=11 if i == 0 else 8, leading=13)) for i, line in enumerate(head(section, ask)) if line]
    grid = TableStyle([("FONTNAME", (0, 0), (-1, -1), REG), ("FONTSIZE", (0, 0), (-1, -1), 7), ("FONTNAME", (0, 0), (-1, 0), BOLD),
                       ("GRID", (0, 0), (-1, -1), 0.25, "#C9CED6"), ("VALIGN", (0, 0), (-1, -1), "TOP")])
    for block in section["blocks"]:
        if block.get("type") == "tiles" and block.get("items"):
            story += [Spacer(1, 6), Table([[pdf_text.para(str(t["label"]), small), text(t["value"], t.get("kind", ""))] for t in block["items"]], colWidths=[WIDE * 0.62, WIDE * 0.2], style=grid, hAlign="LEFT")]
        if block.get("type") == "table" and (cols := block["columns"]):   # W-28: every column fits the page width (long tables wrap in their cells)
            lines = [[pdf_text.para(c["label"], bold) for c in cols], *[[pdf_text.para(text(r.get(c["key"]), c["kind"]), small) for c in cols] for r in [*block["rows"], *([block["total"]] if block.get("total") else [])]]]
            story += [Spacer(1, 8), pdf_text.para(block["title"], ParagraphStyle("t", fontName=BOLD, fontSize=8)), Table(lines, colWidths=[WIDE / len(cols)] * len(cols), style=grid, repeatRows=1)]
    SimpleDocTemplate(out, pagesize=landscape(A4), leftMargin=18, rightMargin=18, topMargin=18, bottomMargin=18).build(story)
    return out.getvalue()


async def make(reader: object, user: dict, report_id: str, fmt_name: str, query: dict) -> tuple[bytes, str, str]:
    spec = registry.find(report_id)
    if fmt_name not in ("excel", "pdf") or not spec.get("files"):
        raise HTTPException(404, "Is report ki Excel / PDF nahi banti")
    if not (user.get("is_owner") or user.get("is_super_admin") or RIGHT in user.get("permission_keys", [])):
        raise HTTPException(403, "Excel / PDF ka haq (Reports export) aapke paas website par nahi hai.")
    section, ask = await whole(reader, user, report_id, query)
    if fmt_name == "excel":
        return await asyncio.to_thread(excel, section, ask), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", f'attachment; filename="{report_id.replace(".", "_")}.xlsx"'
    return await asyncio.to_thread(pdf, section, ask), "application/pdf", f'attachment; filename="{report_id.replace(".", "_")}.pdf"'   # R-BUG-572/574: drawn off the main loop
