"""Downloads of a portal page (when the Owner keeps Downloads on): every table as an Excel sheet, and the page as a PDF.
Made from the same clean page the client sees on screen, nothing more."""
import io
import re

from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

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


def summary(page):
    """The headline tiles the client sees above the tables (R-BUG-234: e.g. Current Status 'Recognised Income', 'Active Sites')."""
    return [(b.get("title") or "", t.get("label") or "", t.get("value"), t.get("sub") or "")
            for b in page.get("blocks") or [] if b and b.get("type") == "tiles" for t in b.get("items") or []]


def xlsx(page):
    book = Workbook()
    book.remove(book.active)
    tiles = summary(page)
    if tiles:
        sheet = book.create_sheet("Summary")
        sheet.append(["Section", "Figure", "Value", "Detail"])
        for head, label, value, sub in tiles:
            sheet.append([head, label, value if isinstance(value, (int, float)) else cell(value, ""), sub])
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


def styles():
    body = ParagraphStyle("p", fontName="Helvetica", fontSize=7.5, leading=9.5)
    return body, ParagraphStyle("b", parent=body, fontName="Helvetica-Bold", fontSize=11, leading=14)


def text(value, style):
    return Paragraph(str(value).replace("&", "&amp;").replace("<", "&lt;"), style)


def story_of(page, heading, width):
    """One clean page as PDF flowables: heading, tiles and notes, then every table (with a line when a table has more rows than here)."""
    body, bold = styles()
    story = [Paragraph(heading, bold), text(page.get("tagline") or "", body), Spacer(1, 6)]
    for b in page.get("blocks") or []:
        if not b:
            continue
        if b.get("type") == "tiles":
            items = b.get("items") or []
            story += [text(b.get("title") or "", body), text("   ·   ".join(f"{i['label']}: {cell(i.get('value'), i.get('kind'))}" for i in items), body), Spacer(1, 6)]
        elif b.get("type") in ("note", "heading"):
            story += [text(b.get("text") or "", body), Spacer(1, 4)]
    for t in tables(page):
        cols = t.get("columns") or []
        if not cols:
            continue
        rows = [[text(c["label"], body) for c in cols]] + [[text(cell(r.get(c["key"]), c.get("kind")), body) for c in cols]
                                                          for r in (t.get("rows") or []) + ([t["total"]] if t.get("total") else [])]
        grid = Table(rows, colWidths=[width / len(cols)] * len(cols), repeatRows=1)
        grid.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")), ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
                                  ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        story += [Spacer(1, 8), text(t.get("title") or "", body), grid]
        more = (t.get("page") or {})
        if more.get("more"):
            story.append(text(f"Pehli {len(t.get('rows') or [])} lines (kul {more.get('total')}). Poori list portal me.", body))
    return story


def document(out):
    return SimpleDocTemplate(out, pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm, topMargin=12 * mm, bottomMargin=12 * mm)


WIDTH = landscape(A4)[0] - 24 * mm


def pdf(page, heading):
    out = io.BytesIO()
    document(out).build(story_of(page, heading, WIDTH))
    return out.getvalue()


def pack(cover, pages, logo=None):
    """The Monthly Client Pack: a cover (client's logo, month, sites), then every report page, each on its own sheet."""
    out, (body, bold) = io.BytesIO(), styles()
    big = ParagraphStyle("t", parent=bold, fontSize=22, leading=28)
    story = []
    if logo:
        picture = Image(io.BytesIO(logo))
        scale = min(60 * mm / picture.imageWidth, 25 * mm / picture.imageHeight, 1)
        picture.drawWidth, picture.drawHeight = picture.imageWidth * scale, picture.imageHeight * scale
        picture.hAlign = "LEFT"
        story += [picture, Spacer(1, 10)]
    story += [text(cover["client"], big), Spacer(1, 6), text(cover["title"], bold), Spacer(1, 10)]
    story += [text(line, body) for line in cover["lines"]]
    for heading, page in pages:
        story += [PageBreak(), *story_of(page, heading, WIDTH)]
    document(out).build(story)
    return out.getvalue()
