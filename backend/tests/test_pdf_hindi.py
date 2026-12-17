"""542: Hindi words in the phone's report PDF are shaped (HarfBuzz); English lines keep the old plain drawing. No database needed."""
import os
import sys
from types import SimpleNamespace

os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27018")
os.environ.setdefault("DB_NAME", "scratch_pdf_hindi")
sys.path.insert(0, "/app/backend")

from reportlab.pdfbase.pdfmetrics import getFont  # noqa: E402

from owner_app import files, pdf_text  # noqa: E402
from universal_book.pdf import REG  # noqa: E402


def test_only_hindi_lines_are_shaped() -> None:
    style = files.ParagraphStyle("s", fontName=REG, fontSize=7, leading=8.5)
    assert getFont(REG).shapable, "uharfbuzz must be installed (requirements.txt)"
    assert not pdf_text.para("Ramesh Kumar · Cement 50 bags", style).style.shaping
    assert pdf_text.para("किशोर ठेकेदार", style).style.shaping
    assert pdf_text.para("राम", style).style.fontSize == 7 and pdf_text.para("राम", style).style is pdf_text.para("श्री", style).style
    big = files.ParagraphStyle("h", fontName=REG, fontSize=11, leading=13)
    assert pdf_text.para("राम", big).style.fontSize == 11   # same name, other size: its own shaped style


def test_a_hindi_register_prints() -> None:
    section = {"title": "Wallet ledger · राम कुमार", "blocks": [
        {"type": "tiles", "items": [{"label": "श्रीकृष्ण का हिस्सा", "value": 300, "kind": "money2"}]},
        {"type": "table", "title": "Entries", "columns": [{"key": "name", "label": "Kisko", "kind": "text"}, {"key": "amt", "label": "Gaya", "kind": "money2"}],
         "rows": [{"name": "क्षत्रिय", "amt": 1200}, {"name": "Ramesh", "amt": 99}], "total": {"name": "Total", "amt": 1299}}]}
    content = files.pdf(section, SimpleNamespace(words=[], period={"text": "Dec 2026"}))
    assert content.startswith(b"%PDF-") and len(content) > 5000
