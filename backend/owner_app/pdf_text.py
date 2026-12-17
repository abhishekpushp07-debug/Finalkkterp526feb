"""542: Hindi (Devanagari) words in the phone's report PDF are joined the way they are read (मात्रा, आधा अक्षर, श्री), not as loose boxes.
Only a line that has Hindi letters is shaped (HarfBuzz, with the same FreeSans font); every English line is drawn exactly as before."""
import re

from reportlab.platypus import Paragraph

HINDI = re.compile("[\u0900-\u097f\ua8e0-\ua8ff\u1cd0-\u1cff]")
SHAPED: dict = {}


def para(text: str, style: object) -> Paragraph:
    if not HINDI.search(text):
        return Paragraph(text, style)
    key = (style.name, style.fontName, style.fontSize, style.leading)   # the heading lines share a name, not a size
    if key not in SHAPED:
        SHAPED[key] = style.clone(f"{style.name}-hi", shaping=1)
    return Paragraph(text, SHAPED[key])


def cell(text: str, style: object) -> object:
    """R-BUG-593: a plain value cell (a card's fact, a tile's value) stays a plain string unless it has Hindi letters, then a shaped line."""
    return para(text, style) if HINDI.search(text) else text
