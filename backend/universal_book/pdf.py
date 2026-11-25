"""The book as a PDF: cover, contents, a title page per chapter, gem tiles, charts and tables.

Every number is written by blocks.fmt from the same blocks the screen shows. Nothing is calculated here.
"""
import io
import math
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.platypus import BaseDocTemplate, CondPageBreak, Flowable, Frame, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle

from . import blocks as b

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"


def font(name, file, fallback):
    try:
        pdfmetrics.registerFont(TTFont(name, str(FONTS / file)))
        return name
    except Exception:  # font file missing on a server: the book still prints
        return fallback


REG, BOLD = font("UB", "FreeSans.ttf", "Helvetica"), font("UBB", "FreeSansBold.ttf", "Helvetica-Bold")
SERIF = font("UBS", "FreeSerifBold.ttf", BOLD)

W, H = A4
FX, FY, PAD = 39.7, 42.5, 10
FW, FH = W - 2 * FX, H - FY - 65
NAVY, INK, SLATE, LINE = HexColor("#101B3F"), HexColor("#0F172A"), HexColor("#5B6577"), HexColor("#E2E8F0")
TEAL, GOLD, ROSE, GREEN, FRAME = HexColor("#0E6B6B"), HexColor("#B8944A"), HexColor("#B4234C"), HexColor("#0B7A53"), HexColor("#5CC6D6")
PAPER, ZEBRA, SUBTOTAL, TOTAL = HexColor("#F5F7FC"), HexColor("#F3F6FA"), HexColor("#E9EEF6"), HexColor("#E3F1F1")
TONES = {"navy": ("#0A1130", "#22315F"), "teal": ("#0A5A61", "#13868F"), "blue": ("#122C86", "#2C54C6"), "green": ("#09613F", "#179A63"),
         "purple": ("#45278A", "#7048BD"), "rose": ("#86103A", "#BE2753"), "gold": ("#7E6020", "#BC9A50"), "slate": ("#182033", "#39475F")}
PALETTE = [NAVY, GOLD, TEAL, HexColor("#5B7FCB"), HexColor("#8A8F9C"), HexColor("#D9B66B"), GREEN, ROSE, HexColor("#6D45B8"), HexColor("#2AA7B8")]
SERIES = [NAVY, GREEN, GOLD, HexColor("#5B7FCB")]   # the bars of a column chart: first, second, third series
TAGS = {"DUE": ROSE, "ADVANCE": GREEN, "SETTLED": SLATE, "OVER BUDGET": ROSE, "WITHIN BUDGET": GREEN, "NO BUDGET": SLATE}
TEXT = ("text", "date", "month")
MAXCOLS, CHUNK = 9, 250


def style(name, face=REG, size=7.5, color=INK, **more):
    return ParagraphStyle(name, fontName=face, fontSize=size, leading=more.pop("leading", size + 2.8), textColor=color, **more)


BODY = style("body", spaceAfter=3)
BULLET = style("bullet", leftIndent=11, bulletIndent=1, bulletFontName=REG, bulletFontSize=5.5, bulletColor=GOLD, spaceAfter=2)
NOTE = style("note", size=6.4, color=SLATE, spaceAfter=3)
LABEL = style("label", BOLD, 6.2, GOLD, spaceBefore=3, spaceAfter=3)
HEADING = style("heading", SERIF, 11.5, spaceBefore=8, spaceAfter=5)
TABLE_TITLE = style("table-title", BOLD, 8.2, spaceBefore=4, spaceAfter=4)


def fit(text, face, size, width):
    text = str(text or "")
    if stringWidth(text, face, size) <= width:
        return text
    while len(text) > 1 and stringWidth(text + "…", face, size) > width:
        text = text[:-1]
    return text.rstrip() + "…"


def shrink(text, face, size, width, least):
    while size > least and stringWidth(text, face, size) > width:
        size -= 0.5
    return size


def delta(now, was, kind, unit, short=False):
    """How a figure moved from the earlier period, in words."""
    if was is None or now is None or kind in TEXT:
        return ""
    diff, pct = b.change(now, was)
    if abs(diff) < 0.005:
        return "same as earlier" if now else ""
    moved = f"{'▲' if diff > 0 else '▼'} {b.fmt(abs(diff), kind, unit, True)}" + (f" ({b.fmt(abs(pct), 'pct')})" if pct is not None else "")
    return moved if short else f"{moved} · earlier {b.fmt(was, kind, unit, True)}"


def verdict(meta):
    """(words, tick) for the foot of every page."""
    checks = meta.get("checks")
    if meta.get("failed"):
        return f"{len(meta['failed'])} chapter could not be read", False
    if not checks:
        return "", False
    if checks["passed"] == checks["total"]:
        return "Ties to source", True
    return f"{checks['total'] - checks['passed']} of {checks['total']} checks differ", False


def gem(canv, cx, cy, size):
    w, h = size, size * 0.82
    top, girdle, bottom = cy + h / 2, cy + h * 0.2, cy - h / 2
    left, right, tl, tr = (cx - w / 2, girdle), (cx + w / 2, girdle), (cx - w * 0.3, top), (cx + w * 0.3, top)
    ml, mr, tip = (cx - w * 0.17, girdle), (cx + w * 0.17, girdle), (cx, bottom)
    for points, color in (((left, tl, ml), "#9CC2FF"), ((tl, tr, mr, ml), "#6E9CF4"), ((tr, right, mr), "#4270D9"),
                          ((left, ml, tip), "#3F6DE2"), ((ml, mr, tip), "#2A52C4"), ((mr, right, tip), "#1B3A99")):
        path = canv.beginPath()
        path.moveTo(*points[0])
        for point in points[1:]:
            path.lineTo(*point)
        path.close()
        canv.setFillColor(HexColor(color))
        canv.drawPath(path, stroke=0, fill=1)


def sparkle(canv, cx, cy, r):
    path = canv.beginPath()
    for i in range(8):
        radius, angle = (r if i % 2 == 0 else r * 0.28), math.pi / 4 * i
        (path.moveTo if i == 0 else path.lineTo)(cx + radius * math.sin(angle), cy + radius * math.cos(angle))
    path.close()
    canv.setFillColor(GOLD)
    canv.drawPath(path, stroke=0, fill=1)


def tick(canv, x, y):
    canv.setLineWidth(0.9)
    canv.line(x, y + 2.4, x + 2, y + 0.4)
    canv.line(x + 2, y + 0.4, x + 5.6, y + 5)


def caps(canv, x, y, text, face, size, color, right=False):
    canv.setFont(face, size)
    canv.setFillColor(color)
    (canv.drawRightString if right else canv.drawString)(x, y, text, charSpace=0.5)


class Run:
    """What the pages of one book need to know about each other."""

    def __init__(self, meta):
        self.meta, self.page, self.toc, self.used, self.total = meta, {}, [], "", 0


def paint_body(run):
    def paint(canv, _):
        run.page = {"mode": "body", "used": run.used}
        canv.saveState()
        canv.setFillColor(PAPER)
        canv.rect(0, 0, W, H, stroke=0, fill=1)
        for points, color in ((((W * 0.6, H), (W, H), (W, H * 0.7)), "#E1E8FA"), (((0, 0), (W * 0.42, 0), (0, H * 0.22)), "#FBE8EE"),
                              (((W, 0), (W, H * 0.3), (W * 0.5, 0)), "#D9EEF7")):
            path = canv.beginPath()
            path.moveTo(*points[0])
            for point in points[1:]:
                path.lineTo(*point)
            path.close()
            canv.setFillColor(HexColor(color))
            canv.drawPath(path, stroke=0, fill=1)
        canv.setFillColor(white)
        canv.setFillAlpha(0.94)
        canv.setStrokeColor(FRAME)
        canv.setLineWidth(1.1)
        canv.roundRect(FX, FY, FW, FH, 9, stroke=1, fill=1)
        canv.restoreState()
    return paint


def paint_dark(run):
    def paint(canv, _):
        run.page = {"mode": "dark"}
        canv.saveState()
        canv.setFillColor(NAVY)
        canv.rect(0, 0, W, H, stroke=0, fill=1)
        canv.setFillColor(white)
        for lift, alpha in ((0, 0.035), (130, 0.05), (270, 0.03)):
            canv.setFillAlpha(alpha)
            path = canv.beginPath()
            path.moveTo(0, H * 0.2 + lift)
            path.lineTo(W, H * 0.58 + lift)
            path.lineTo(W, H * 0.69 + lift)
            path.lineTo(0, H * 0.31 + lift)
            path.close()
            canv.drawPath(path, stroke=0, fill=1)
        canv.setFillAlpha(1)
        canv.setStrokeColor(FRAME)
        canv.setLineWidth(1)
        canv.roundRect(22, 22, W - 44, H - 44, 12, stroke=1, fill=0)
        canv.restoreState()
    return paint


def contents(canv, run):
    left, right, y = FX + PAD + 4, FX + FW - PAD - 4, FY + FH - PAD - 56
    for title, page, count, key in run.toc:
        canv.setFont(REG, 9.5)
        canv.setFillColor(INK)
        canv.drawString(left, y, title)
        canv.drawRightString(right, y, str(page))
        if count:
            canv.setFont(REG, 7)
            canv.setFillColor(SLATE)
            canv.drawString(left + stringWidth(title, REG, 9.5) + 7, y, count)
        canv.setStrokeColor(LINE)
        canv.setLineWidth(0.4)
        canv.line(left, y - 7, right, y - 7)
        canv.linkAbsolute("", key, (left, y - 7, right, y + 11))
        y -= 24


def chrome(canv, run, info, number, total):
    """Head and foot of a finished page (drawn last, when the page count is known)."""
    meta, mode = run.meta, info.get("mode")
    words, ticked = verdict(meta)
    foot = " · ".join(x for x in (meta["ref"], words) if x)
    head = f"{meta['title']} · as of {meta['as_of_text']}"
    canv.saveState()
    if mode == "dark":
        caps(canv, 36, H - 40, meta["company"], BOLD, 7, GOLD)
        caps(canv, W - 36, H - 40, head, REG, 6.5, GOLD, right=True)
        left, right, y, color = 36, W - 36, 34, GOLD
    elif mode == "body":
        canv.setFont(BOLD, 7.5)
        canv.setFillColor(INK)
        canv.drawString(FX, H - 30, meta["company"])
        canv.setFont(REG, 7)
        canv.setFillColor(SLATE)
        canv.drawRightString(W - FX, H - 30, head)
        canv.setStrokeColor(GOLD)
        canv.setLineWidth(0.4)
        canv.line(FX, H - 36, W - FX, H - 36)
        canv.setFont(REG, 6.4)
        canv.drawString(FX, H - 47, fit(info.get("used") or meta["scope"], REG, 6.4, FW))
        left, right, y, color = FX, W - FX, 27, SLATE
        if info.get("contents"):
            contents(canv, run)
    if mode in ("dark", "body"):
        canv.setFont(REG, 6.5)
        canv.setFillColor(color)
        canv.setStrokeColor(color)
        canv.drawString(left, y, foot)
        if ticked:
            tick(canv, left + stringWidth(foot, REG, 6.5) + 3, y)
        canv.setFont(BOLD, 6.5)
        canv.drawRightString(right, y, f"Page {number} of {total}")
    canv.restoreState()


def canvas_of(run):
    class BookCanvas(pdfcanvas.Canvas):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.kept = []

        def showPage(self):
            self.kept.append((dict(self.__dict__), dict(run.page)))
            self._startPage()

        def save(self):
            run.total = len(self.kept)
            for number, (saved, info) in enumerate(self.kept, 1):
                self.__dict__.update(saved)
                chrome(self, run, info, number, run.total)
                # A bookmark is tied to the page being written, so it is made here, not while the page was first laid out.
                for key, title, level in info.get("marks", ()):
                    self.bookmarkPage(key)
                    self.addOutlineEntry(title, key, level, closed=True)
                super().showPage()
            super().save()
    return BookCanvas


class Mark(Flowable):
    """Takes no room: runs one action on the page it lands on."""

    def __init__(self, action):
        super().__init__()
        self.action = action

    def wrap(self, *_):
        return 0, 0

    def draw(self):
        self.action(self.canv)


class Dark(Flowable):
    """The cover, or the title page of a chapter."""

    def __init__(self, run, section=None, count=""):
        super().__init__()
        self.run, self.section, self.count = run, section, count

    def wrap(self, width, height):
        self.width, self.height = width, height - 1
        return self.width, self.height

    def centre(self, y, text, face, size, color, space=0):
        self.canv.setFont(face, size)
        self.canv.setFillColor(color)
        self.canv.drawCentredString(self.width / 2, y, fit(text, face, size, self.width - 110), charSpace=space)

    def draw(self):
        canv, meta, mid, pale = self.canv, self.run.meta, self.width / 2, HexColor("#C5D0EA")
        if self.section:
            section = self.section
            self.run.used = section.get("used") or ""
            key = f"s-{section['key']}"
            self.run.toc.append((section["title"], canv.getPageNumber(), self.count, key))
            self.run.page.setdefault("marks", []).append((key, section["title"], 0))
            gem(canv, mid, self.height * 0.61, 52)
            self.centre(self.height * 0.5, section["title"], SERIF, 27, white)
            self.centre(self.height * 0.5 - 24, " · ".join(x for x in (section.get("tagline"), self.count) if x), REG, 9, pale)
            return
        self.run.page["mode"] = "cover"
        words, ticked = verdict(meta)
        gem(canv, mid, self.height * 0.71, 64)
        self.centre(self.height * 0.615, meta["company"].upper(), BOLD, 8.5, GOLD, 1.2)
        self.centre(self.height * 0.56, meta["title"], SERIF, 31, white)
        canv.setStrokeColor(GOLD)
        canv.setLineWidth(0.8)
        canv.line(mid - 34, self.height * 0.535, mid + 34, self.height * 0.535)
        self.centre(self.height * 0.5, f"{meta['scope']} · {meta['period']['text']}", REG, 9, pale)
        if meta.get("compare"):
            self.centre(self.height * 0.5 - 15, f"compared with {meta['compare']['text']} ({meta['compare']['label']})", REG, 8, pale)
        if not meta.get("stable", True):
            self.centre(self.height * 0.5 - 32, "Entries were being saved while this book was prepared. Prepare it again for a settled copy.", REG, 7.5, GOLD)
        self.centre(118, meta["address"], REG, 8, pale)
        line = " · ".join(x for x in (f"As of {meta['as_of_text']}", meta["ref"], words) if x)
        self.centre(92, line, REG, 8, white)
        if ticked:
            canv.setStrokeColor(white)
            tick(canv, mid + stringWidth(fit(line, REG, 8, self.width - 110), REG, 8) / 2 + 4, 92)
        self.centre(76, f"Prepared {meta['generated_at']}" + (f" by {meta['generated_by']}" if meta["generated_by"] else ""), REG, 7, pale)


class Title(Flowable):
    """Gem, chapter name and a thin three-colour rule."""

    def __init__(self, text):
        super().__init__()
        self.text, self.height = text, 31

    def wrap(self, width, _):
        self.width = width
        return width, self.height

    def draw(self):
        canv = self.canv
        gem(canv, 8, 17, 13)
        canv.setFont(SERIF, 15.5)
        canv.setFillColor(INK)
        canv.drawString(20, 11.5, fit(self.text, SERIF, 15.5, self.width - 24))
        canv.saveState()
        rule = canv.beginPath()
        rule.rect(0, 3, self.width, 1.1)
        canv.clipPath(rule, stroke=0, fill=0)
        canv.linearGradient(0, 0, self.width, 0, (TEAL, GOLD, ROSE))
        canv.restoreState()


class Card(Flowable):
    """The name plate at the top of a party / site / item / card page."""

    def __init__(self, page):
        super().__init__()
        self.page, self.height = page, 43

    def wrap(self, width, _):
        self.width = width
        return width, self.height

    def draw(self):
        canv, page = self.canv, self.page
        canv.setFillColor(HexColor("#EDF6F7"))
        canv.setStrokeColor(HexColor("#9AD0D8"))
        canv.setLineWidth(0.8)
        canv.roundRect(0, 5, self.width, 34, 6, stroke=1, fill=1)
        name = fit(page["title"], SERIF, 12.5, self.width * 0.74)
        canv.setFont(SERIF, 12.5)
        canv.setFillColor(INK)
        canv.drawString(10, 23.5, name)
        if page.get("tag"):
            caps(canv, 16 + stringWidth(name, SERIF, 12.5), 24.5, page["tag"].upper(), BOLD, 6, TAGS.get(page["tag"], TEAL))
        canv.setFont(REG, 7)
        canv.setFillColor(SLATE)
        canv.drawString(10, 12, fit(page.get("subtitle"), REG, 7, self.width - 20))


class Headline(Flowable):
    def __init__(self, block, unit):
        super().__init__()
        self.block, self.unit = block, unit
        self.moved = delta(block["value"], block.get("was"), block["kind"], unit)
        self.height = 49 + (10 if block.get("sub") else 0) + (10 if self.moved else 0)

    def wrap(self, width, _):
        self.width = width
        return width, self.height

    def draw(self):
        canv, block, y = self.canv, self.block, self.height
        caps(canv, 0, y - 9, block["label"].upper(), BOLD, 6.2, GOLD)
        value = b.fmt(block["value"], block["kind"], self.unit, True)
        size = shrink(value, SERIF, 24, self.width - 30, 14)
        canv.setFont(SERIF, size)
        canv.setFillColor(INK)
        canv.drawString(0, y - 34, value)
        sparkle(canv, stringWidth(value, SERIF, size) + 9, y - 17, 4.2)
        canv.setFont(REG, 7.2)
        canv.setFillColor(SLATE)
        if block.get("sub"):
            canv.drawString(0, y - 46, fit(block["sub"], REG, 7.2, self.width))
        if self.moved:
            canv.drawString(0, y - (56 if block.get("sub") else 46), fit(self.moved, REG, 7.2, self.width))


def label_lines(label, w):
    """A tile's name in capitals, on one line or, when it is long, on two."""
    words, room = label.upper().split(), w - 16
    wide = lambda text: stringWidth(text, REG, 5.4) + 0.4 * len(text)  # noqa: E731
    first = []
    while words and wide(" ".join([*first, words[0]])) <= room:
        first.append(words.pop(0))
    if not first:
        return [fit(" ".join(words), REG, 5.4, room - 8)]
    return [" ".join(first)] + ([fit(" ".join(words), REG, 5.4, room - 8)] if words else [])


def tile(canv, x, y, w, h, item, unit):
    dark, light = TONES.get(item.get("tone")) or TONES["navy"]
    canv.saveState()
    shape = canv.beginPath()
    shape.roundRect(x, y, w, h, 5)
    canv.clipPath(shape, stroke=0, fill=0)
    canv.linearGradient(x, y + h, x + w, y, (HexColor(dark), HexColor(light)))
    canv.setFillColor(white)
    canv.setFillAlpha(0.07)
    sheen = canv.beginPath()
    sheen.moveTo(x + w * 0.5, y + h)
    sheen.lineTo(x + w * 0.74, y + h)
    sheen.lineTo(x + w * 0.42, y)
    sheen.lineTo(x + w * 0.18, y)
    sheen.close()
    canv.drawPath(sheen, stroke=0, fill=1)
    canv.restoreState()
    canv.saveState()
    canv.setStrokeColor(white)
    canv.setStrokeAlpha(0.5)
    canv.setLineWidth(0.7)
    canv.roundRect(x + 1.3, y + 1.3, w - 2.6, h - 2.6, 4, stroke=1, fill=0)
    canv.setFillColor(white)
    canv.setFillAlpha(0.84)
    canv.setFont(REG, 5.4)
    for at, text in enumerate(label_lines(item["label"], w)):
        canv.drawString(x + 7, y + h - 11.5 - 7 * at, text, charSpace=0.4)
    canv.setFillAlpha(1)
    value = b.fmt(item["value"], item["kind"], unit, True)
    canv.setFont(BOLD, shrink(value, BOLD, 11.5, w - 14, 6.5))
    canv.drawString(x + 7, y + 17, value)
    under = " · ".join(text for text in (item.get("sub"), delta(item["value"], item.get("was"), item["kind"], unit, short=True)) if text)
    if under:
        canv.setFillAlpha(0.82)
        canv.setFont(REG, 5.4)
        canv.drawString(x + 7, y + 6.5, fit(under, REG, 5.4, w - 14))
    canv.restoreState()


class TileRow(Flowable):
    def __init__(self, items, unit, per=4):
        super().__init__()
        self.items, self.unit, self.per, self.height = items, unit, per, 50

    def wrap(self, width, _):
        self.width, self.each = width, (width - 5 * (self.per - 1)) / self.per
        # A row with a long name is a little taller, so the name gets its second line.
        self.height = 57 if any(len(label_lines(item["label"], self.each)) > 1 for item in self.items) else 50
        return width, self.height

    def draw(self):
        for index, item in enumerate(self.items):
            tile(self.canv, index * (self.each + 5), 3, self.each, self.height - 5, item, self.unit)


def wedge(canv, cx, cy, outer, inner, start, extent, color):
    extent = max(min(extent, 359.99), -359.99)
    path = canv.beginPath()
    path.arc(cx - outer, cy - outer, cx + outer, cy + outer, start, extent)
    path.arcTo(cx - inner, cy - inner, cx + inner, cy + inner, start + extent, -extent)
    path.close()
    canv.setFillColor(color)
    canv.setStrokeColor(white)
    canv.setLineWidth(0.7)
    canv.drawPath(path, stroke=1, fill=1)


class Donut(Flowable):
    def __init__(self, block, unit):
        super().__init__()
        slices = block["slices"]
        if len(slices) > 8:
            slices = [*slices[:7], {"label": f"Other ({len(slices) - 7})", "value": sum(s["value"] for s in slices[7:])}]
        self.block, self.unit, self.slices = block, unit, slices
        self.height = max(100, 14 * len(slices) + 12) + 18

    def wrap(self, width, _):
        self.width = width
        return width, self.height

    def draw(self):
        canv, block, unit = self.canv, self.block, self.unit
        caps(canv, 0, self.height - 10, block["title"].upper(), BOLD, 6.2, GOLD)
        total = sum(s["value"] for s in self.slices)
        cx, cy, angle = 50, (self.height - 18) / 2, 90
        for index, piece in enumerate(self.slices):
            extent = -360 * piece["value"] / total
            wedge(canv, cx, cy, 42, 27, angle, extent, PALETTE[index % len(PALETTE)])
            angle += extent
        middle = b.fmt(total, block["kind"], unit, True)
        canv.setFont(SERIF, shrink(middle, SERIF, 9, 48, 5.5))
        canv.setFillColor(INK)
        canv.drawCentredString(cx, cy - 1, middle)
        canv.setFont(REG, 5.4)
        canv.setFillColor(SLATE)
        canv.drawCentredString(cx, cy - 9, block.get("center") or "")
        y = cy + 7 * len(self.slices) - 9
        for index, piece in enumerate(self.slices):
            canv.setFillColor(PALETTE[index % len(PALETTE)])
            canv.rect(118, y, 6.5, 6.5, stroke=0, fill=1)
            canv.setFont(BOLD, 7)
            canv.setFillColor(INK)
            canv.drawString(130, y + 0.5, fit(piece["label"], BOLD, 7, self.width - 290))
            canv.setFont(REG, 7)
            canv.drawRightString(self.width - 52, y + 0.5, b.fmt(piece["value"], block["kind"], unit, True))
            canv.setFillColor(SLATE)
            canv.drawRightString(self.width - 4, y + 0.5, b.fmt(piece["value"] / total * 100, "pct"))
            y -= 14


class Bars(Flowable):
    def __init__(self, block, unit):
        super().__init__()
        self.block, self.unit = block, unit
        self.height = 18 + 12 * len(block["rows"]) + (10 if block.get("more") else 0) + 5

    def wrap(self, width, _):
        self.width = width
        return width, self.height

    def draw(self):
        canv, block, unit = self.canv, self.block, self.unit
        rows = block["rows"]
        caps(canv, 0, self.height - 10, block["title"].upper(), BOLD, 6.2, GOLD)
        values = [b.fmt(r["value"], block["kind"], unit, True) for r in rows]
        names = min(max(stringWidth(str(r["label"]), REG, 6.6) for r in rows) + 6, self.width * 0.38)
        track = self.width - names - max(stringWidth(v, BOLD, 6.2) for v in values) - 10
        top = max(abs(r["value"]) for r in rows) or 1
        y = self.height - 28
        for index, row in enumerate(rows):
            canv.setFont(REG, 6.6)
            canv.setFillColor(INK)
            canv.drawString(0, y + 1.6, fit(row["label"], REG, 6.6, names - 6))
            length = max(1.5, track * abs(row["value"]) / top)
            canv.setFillColor(ROSE if row["value"] < 0 else GOLD if index == 0 else NAVY)
            canv.roundRect(names, y, length, 7, 1.5, stroke=0, fill=1)
            canv.setFont(BOLD, 6.2)
            canv.setFillColor(INK)
            canv.drawString(names + length + 4, y + 1.6, values[index])
            y -= 12
        if block.get("more"):
            canv.setFont(REG, 6.2)
            canv.setFillColor(SLATE)
            canv.drawString(0, y + 3, f"+ {block['more']} more, listed in the table")


class Columns(Flowable):
    def __init__(self, block, unit):
        super().__init__()
        self.block, self.unit, self.height = block, unit, 150

    def wrap(self, width, _):
        self.width = width
        return width, self.height

    def draw(self):
        canv, block, unit = self.canv, self.block, self.unit
        series, names = block["series"], block["categories"]
        caps(canv, 0, self.height - 10, block["title"].upper(), BOLD, 6.2, GOLD)
        x = self.width
        for index in reversed(range(len(series))):
            x -= stringWidth(series[index]["name"], REG, 6.4) + 4
            canv.setFont(REG, 6.4)
            canv.setFillColor(INK)
            canv.drawString(x, self.height - 10, series[index]["name"])
            x -= 9
            canv.setFillColor(SERIES[index % len(SERIES)])
            canv.rect(x, self.height - 10.5, 6, 6, stroke=0, fill=1)
            x -= 10
        base, tall = 20, self.height - 52
        top = max((abs(v or 0) for s in series for v in s["values"]), default=0) or 1
        group = self.width / len(names)
        wide = min(20, group * 0.78 / len(series))
        labelled = len(names) * len(series) <= 26
        canv.setStrokeColor(LINE)
        canv.setLineWidth(0.6)
        canv.line(0, base, self.width, base)
        for i, name in enumerate(names):
            left = i * group + (group - wide * len(series)) / 2
            for j, one in enumerate(series):
                value = one["values"][i] or 0
                rise = tall * abs(value) / top
                canv.setFillColor(ROSE if value < 0 else SERIES[j % len(SERIES)])
                canv.rect(left + j * wide, base, wide - 1.2, max(rise, 0.6), stroke=0, fill=1)
                if labelled and value:
                    canv.setFont(BOLD, 4.8)
                    canv.setFillColor(INK)
                    canv.drawCentredString(left + j * wide + wide / 2 - 0.6, base + rise + 2.5, b.fmt(value, block["kind"], unit, True))
            canv.setFont(REG, 5.6)
            canv.setFillColor(SLATE)
            canv.drawCentredString(i * group + group / 2, base - 9, fit(name, REG, 5.6, group - 2))


def cell(row, col, unit):
    kind = col["kind"] if col["kind"] != "auto" else row.get("kind", "money")
    value = row.get(col["key"])
    try:
        if kind == "num":
            return "—" if value in (None, "") else b.fmt(value, "qty") if isinstance(value, (int, float)) else str(value)
        return b.fmt(value, kind, unit)
    except (TypeError, ValueError):
        return str(value)


def column_sets(cols):
    """A wide table is printed in parts; each part repeats the leading name columns."""
    if len(cols) <= MAXCOLS:
        return [cols]
    keys = []
    for col in cols:
        if col["kind"] not in TEXT or len(keys) == 3:
            break
        keys.append(col)
    rest = cols[len(keys):]
    parts = math.ceil(len(rest) / (MAXCOLS - len(keys)))
    each = math.ceil(len(rest) / parts)
    return [keys + rest[at:at + each] for at in range(0, len(rest), each)]


def measure(cols, lines, size, width):
    """Column widths: every column gets what its widest value needs; spare room is shared by all, a shortage is taken from the long text columns."""
    need = []
    for index, col in enumerate(cols):
        words = max(stringWidth(word, BOLD, size) for word in col["label"].split() or [""])
        widest = max([stringWidth(line[index], REG, size) for line in lines[:300]] + [words]) + 9
        need.append(min(widest, 190) if col["kind"] in TEXT else widest)
    spare = width - sum(need)
    if spare >= 0:
        return [n + spare * n / sum(need) for n in need]
    long = [i for i, col in enumerate(cols) if col["kind"] in TEXT and need[i] > 70]
    if long:
        room = max(width - sum(n for i, n in enumerate(need) if i not in long), 60 * len(long))
        have = sum(need[i] for i in long)
        need = [n * room / have if i in long else n for i, n in enumerate(need)]
    return [n * width / sum(need) for n in need] if sum(need) > width else need


def grids(cols, rows, total, heat, unit, width):
    size = 7.2 if len(cols) <= 5 else 6.6 if len(cols) <= 7 else 6
    plain, right = style("cell", size=size), style("cell-right", size=size, alignment=TA_RIGHT)
    head, head_right = style("head", BOLD, size, white), style("head-right", BOLD, size, white, alignment=TA_RIGHT)
    # A subtotal line leaves a column it has nothing for empty, instead of a dash.
    lines = [["" if row.get("_total") and row.get(col["key"]) in (None, "") else cell(row, col, unit) for col in cols] for row in rows]
    last = [cell(total, col, unit) if total.get(col["key"]) not in (None, "") else "" for col in cols] if total else None
    widths = measure(cols, lines + ([last] if last else []), size, width)
    tops = {key: max((abs(row.get(key) or 0) for row in rows), default=0) for key in heat}
    numeric = [col["kind"] not in TEXT for col in cols]
    base = [("FONT", (0, 1), (-1, -1), REG, size), ("TEXTCOLOR", (0, 1), (-1, -1), INK), ("BACKGROUND", (0, 0), (-1, 0), TEAL),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6),
            ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [white, ZEBRA]),
            ("LINEBELOW", (0, 1), (-1, -1), 0.3, LINE), ("BOX", (0, 0), (-1, -1), 0.8, FRAME), ("ROUNDEDCORNERS", [5, 5, 5, 5]),
            *(("ALIGN", (i, 1), (i, -1), "RIGHT") for i, is_number in enumerate(numeric) if is_number)]
    out = []
    for start in range(0, len(rows), CHUNK):
        part, styles = rows[start:start + CHUNK], list(base)
        data = [[Paragraph(escape(col["label"]), head_right if numeric[i] else head) for i, col in enumerate(cols)]]
        for at, row in enumerate(part, 1):
            texts = lines[start + at - 1]
            data.append([Paragraph(escape(text), right if numeric[i] else plain) if stringWidth(text, REG, size) > widths[i] - 8 else text
                         for i, text in enumerate(texts)])
            if row.get("_total"):
                styles += [("FONTNAME", (0, at), (-1, at), BOLD), ("BACKGROUND", (0, at), (-1, at), SUBTOTAL)]
            for key in heat:
                index = next((i for i, col in enumerate(cols) if col["key"] == key), None)
                if index is not None and row.get(key) and tops[key]:
                    depth = abs(row[key]) / tops[key]
                    styles.append(("BACKGROUND", (index, at), (index, at), HexColor("#FBEBD0") if depth < 0.34 else HexColor("#F4CF98") if depth < 0.67 else HexColor("#E8A862")))
        if last and start + CHUNK >= len(rows):
            data.append(last)
            styles += [("FONTNAME", (0, -1), (-1, -1), BOLD), ("BACKGROUND", (0, -1), (-1, -1), TOTAL), ("LINEABOVE", (0, -1), (-1, -1), 0.8, TEAL)]
        grid = Table(data, colWidths=widths, repeatRows=1)
        grid.setStyle(TableStyle(styles))
        out.append(grid)
    return out


def table(block, unit, width):
    sets, out = column_sets([col for col in block["columns"] if col.get("pdf", True)]), []
    for index, cols in enumerate(sets):
        title = block["title"] + (f" · part {index + 1} of {len(sets)}" if len(sets) > 1 else "")
        out += [CondPageBreak(74), Paragraph(escape(title), TABLE_TITLE), *grids(cols, block["rows"], block.get("total"), block.get("heat") or (), unit, width),
                Spacer(1, 5)]
    if block.get("note"):
        out.append(Paragraph(escape(block["note"]), NOTE))
    return out


def card_room(block):
    """Points a card of tiles takes, with its name line."""
    return 57 * math.ceil(len(block["items"]) / 4) + 22


def lead_room(blocks, at):
    """Extra room a heading needs so the whole card it introduces follows on the same page (0 when it introduces none)."""
    need = 0
    for block in blocks[at + 1:at + 4]:
        if block["type"] == "note":
            need += 34
        elif block["type"] == "tiles":
            need += card_room(block)
            if block.get("whole"):
                return need
        else:
            break
    return 0


def flow(blocks, unit, width):
    out = []
    for at, block in enumerate(blocks):
        kind = block["type"]
        if kind == "headline":
            out.append(Headline(block, unit))
        elif kind == "bullets":
            out += [Paragraph(escape(text), BULLET, bulletText="◆") for text in block["items"]] + [Spacer(1, 5)]
        elif kind == "tiles":
            rows = [TileRow(block["items"][at:at + 4], unit) for at in range(0, len(block["items"]), 4)]
            if block.get("title"):
                # A card marked "whole" (a site's card) starts on a new page rather than break in the middle.
                out += [CondPageBreak(min(card_room(block), 600) if block.get("whole") else 74), Paragraph(escape(block["title"].upper()), LABEL)]
            out += rows + [Spacer(1, 4)]
        elif kind == "donut":
            out.append(Donut(block, unit))
        elif kind == "bars":
            out.append(Bars(block, unit))
        elif kind == "columns":
            out.append(Columns(block, unit))
        elif kind == "table":
            out += table(block, unit, width)
        elif kind == "facts":
            if block.get("title"):
                out.append(Paragraph(escape(block["title"].upper()), LABEL))
            out += [Paragraph(f'<font name="{BOLD}">{escape(label)}</font> &nbsp;{escape(text)}', BODY) for label, text in block["items"]] + [Spacer(1, 3)]
        elif kind == "note":
            out += [Paragraph(escape(block["text"]), NOTE), Spacer(1, 3)]
        elif kind == "heading":
            out += [CondPageBreak(min(96 + lead_room(blocks, at), 640)), Paragraph(escape(block["text"]), HEADING)]
    return out


def pin(run, key, title):
    return lambda _: run.page.setdefault("marks", []).append((key, title, 1))


def render(book):
    """(pdf bytes, number of pages)."""
    meta, run, out = book["meta"], Run(book["meta"]), io.BytesIO()
    unit, inner = meta["unit"], FW - 2 * PAD
    doc = BaseDocTemplate(out, pagesize=A4, leftMargin=0, rightMargin=0, topMargin=0, bottomMargin=0,
                          title=f"{meta['title']} · {meta['company']}", author=meta["company"])
    doc.addPageTemplates([PageTemplate("dark", [Frame(0, 0, W, H, 0, 0, 0, 0)], onPage=paint_dark(run)),
                          PageTemplate("body", [Frame(FX + PAD, FY + PAD, inner, FH - 2 * PAD, 0, 0, 0, 0)], onPage=paint_body(run))])
    story = [Dark(run), NextPageTemplate("body"), PageBreak(), Mark(lambda canv: run.page.update(contents=True)), Title("Contents")]
    for section in book["sections"]:
        pages = section["entities"]
        count = b.many(len(pages), f"{section['entity_label'].lower()} page") if pages else ""
        # A chapter of pages whose opening holds only the page count goes straight to its first page.
        opening = [] if pages and len(section["blocks"]) <= 1 else [NextPageTemplate("body"), PageBreak(), Title(section["title"]), *flow(section["blocks"], unit, inner)]
        story += [NextPageTemplate("dark"), PageBreak(), Dark(run, section, count), NextPageTemplate("body"), *opening]
        for index, page in enumerate(pages):
            story += [PageBreak(), Mark(pin(run, f"p-{section['key']}-{index}", page["title"])), Title(section["title"]), Card(page), *flow(page["blocks"], unit, inner)]
    doc.build(story, canvasmaker=canvas_of(run))
    return out.getvalue(), run.total
