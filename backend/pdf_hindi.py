"""Owner plan Phase 2 (542): Hindi (Devanagari) words print joined and readable in every PDF the server makes (ledgers, statements,
salary slips, books, reports), from one place for all printers. Only a line that has Hindi letters is touched: it is drawn in FreeSans (the
font that has Hindi) at the same size and shaped (HarfBuzz); every other line is drawn exactly as before. server.py installs it once."""
import logging
import re

from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import paragraph

from universal_book.pdf import BOLD, REG

HINDI = re.compile("[\u0900-\u097f\ua8e0-\ua8ff\u1cd0-\u1cff]")
SHAPED: dict = {}
LOG = logging.getLogger("pdf_hindi")


def has_hindi(text: object) -> bool:
    return isinstance(text, str) and bool(HINDI.search(text))


def hindi_font(name: str) -> str:
    return name if name in (REG, BOLD) else BOLD if "bold" in name.lower() else REG


def drawer(original: object) -> object:
    def draw(self: Canvas, x: float, y: float, text: object, *args: object, **kwargs: object) -> object:
        if not has_hindi(text):
            return original(self, x, y, text, *args, **kwargs)
        name, size, leading = self._fontname, self._fontsize, self._leading
        self.setFont(hindi_font(name), size, leading)
        try:
            return original(self, x, y, text, *args, **{**kwargs, "shaping": True})
        finally:
            self.setFont(name, size, leading)
    return draw


def shaped(style: object) -> object:
    key = (style.name, style.fontName, style.fontSize, style.leading)   # heading lines share a name, not a size
    if key not in SHAPED:
        SHAPED[key] = style.clone(f"{style.name}-hi", fontName=hindi_font(style.fontName), shaping=1)
    return SHAPED[key]


def install() -> None:
    if getattr(Canvas, "hindi_ready", False):
        return
    for name in ("drawString", "drawRightString", "drawCentredString"):
        setattr(Canvas, name, drawer(getattr(Canvas, name)))
    start = paragraph.Paragraph.__init__

    def init(self: object, text: object, style: object = None, *args: object, **kwargs: object) -> None:
        if style is not None and has_hindi(text) and not getattr(style, "shaping", 0):
            try:
                return start(self, text, shaped(style), *args, **kwargs)
            except Exception as error:   # noqa: BLE001  markup the Hindi font cannot take (a font family it lacks): drawn as before
                LOG.warning("Hindi line drawn unshaped: %s", error)
        return start(self, text, style, *args, **kwargs)
    paragraph.Paragraph.__init__ = init
    Canvas.hindi_ready = True
