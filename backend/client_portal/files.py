"""Downloads of a portal page (when the Owner keeps Downloads on): every table as an Excel sheet, and the page as a PDF.
Made from the same clean page the client sees on screen, nothing more."""
import io
import re

from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

MONEY = {"money", "money2"}


def cell(value, kind):
    if value is None:
        return ""
    if kind in MONEY and isinstance(value, (int, float)):
        return f"{value:,.2f}"
    return str(value)


def tables(page):
    out = [b for b in page.get("blocks") or [] if b and b.get("type") == "table"]
    for e in page.get("entities") or []:
        out += [{**b, "title": f"{e.get('title')} · {b.get('title') or ''}"} for b in e.get("blocks") or [] if b and b.get("type") == "table"]
    return out


def name_of(page, ext):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", page.get("title") or "report").strip("_")[:60] + f".{ext}"


def xlsx(page):
    book = Workbook()
    book.remove(book.active)
    for index, t in enumerate(tables(page) or [{"title": page.get("title"), "columns": [], "rows": []}]):
        sheet = book.create_sheet(re.sub(r"[\[\]:*?/\\]", " ", f"{index + 1} {t.get('title') or 'Table'}")[:31])
        cols = t.get("columns") or []
        sheet.append([c["label"] for c in cols])
        for r in t.get("rows") or []:
            sheet.append([r.get(c["key"]) if isinstance(r.get(c["key"]), (int, float)) else cell(r.get(c["key"]), c.get("kind")) for c in cols])
        if t.get("total"):
            sheet.append([t["total"].get(c["key"]) if isinstance(t["total"].get(c["key"]), (int, float)) else cell(t["total"].get(c["key"]), "") for c in cols])
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def pdf(page, heading):
    out, styles = io.BytesIO(), ParagraphStyle("p", fontName="Helvetica", fontSize=7.5, leading=9.5)
    bold = ParagraphStyle("b", parent=styles, fontName="Helvetica-Bold", fontSize=11, leading=14)
    doc = SimpleDocTemplate(out, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm, topMargin=12 * mm, bottomMargin=12 * mm)
    story, width = [Paragraph(heading, bold), Paragraph(page.get("tagline") or "", styles), Spacer(1, 6)], landscape(A4)[0] - 24 * mm

    def p(text, style=styles):
        return Paragraph(str(text).replace("&", "&amp;").replace("<", "&lt;"), style)
    for b in page.get("blocks") or []:
        if not b:
            continue
        if b.get("type") == "tiles":
            items = b.get("items") or []
            story += [p(b.get("title") or ""), p("   ·   ".join(f"{i['label']}: {cell(i.get('value'), i.get('kind'))}" for i in items)), Spacer(1, 6)]
        elif b.get("type") in ("note", "heading"):
            story += [p(b.get("text") or ""), Spacer(1, 4)]
    for t in tables(page):
        cols = t.get("columns") or []
        if not cols:
            continue
        rows = [[p(c["label"]) for c in cols]] + [[p(cell(r.get(c["key"]), c.get("kind"))) for c in cols] for r in (t.get("rows") or []) + ([t["total"]] if t.get("total") else [])]
        grid = Table(rows, colWidths=[width / len(cols)] * len(cols), repeatRows=1)
        grid.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
                                  ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story += [Spacer(1, 8), p(t.get("title") or ""), grid]
    doc.build(story)
    return out.getvalue()
