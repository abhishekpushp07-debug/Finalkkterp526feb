"""Phase 2 (542): pdf_hindi.install() shapes Hindi in every server PDF (Canvas strings, Table cells, Paragraphs); English stays byte for byte.
A fresh process (the hook is installed once per process): python -m pytest tests/test_pdf_hindi_web.py"""
import io
import os
import sys

os.environ.setdefault("MONGO_URL", "mongodb://127.0.0.1:27018")
os.environ.setdefault("DB_NAME", "scratch_pdf_hindi")
sys.path.insert(0, "/app/backend")

import reportlab.rl_config as rc
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Table, TableStyle

rc.invariant = 1


def ledger(rows: list, title: str) -> bytes:
    out = io.BytesIO()

    def foot(c: object, _doc: object) -> None:
        c.setFont("Helvetica", 8)
        c.drawRightString(500, 20, title)
        c.drawCentredString(300, 20, title)
    grid = Table(rows)
    grid.setStyle(TableStyle([("FONTNAME", (0, 0), (-1, -1), "Helvetica"), ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]))
    SimpleDocTemplate(out).build([Paragraph(f"Ledger · {title}", ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=14, leading=17)), grid], onFirstPage=foot)
    return out.getvalue()


def test_english_is_byte_for_byte_and_hindi_is_shaped() -> None:
    import pdf_hindi
    assert not getattr(pdf_hindi.Canvas, "hindi_ready", False), "run in a fresh process"
    english = [["Party", "Amount"], ["Ramesh Kumar", "1,200.00"]]
    hindi = [["Party", "Amount"], ["श्रीकृष्ण किशोर", "1,200.00"]]
    before = ledger(english, "Ramesh"), ledger(hindi, "राम")
    pdf_hindi.install()
    pdf_hindi.install()   # twice is once
    after = ledger(english, "Ramesh"), ledger(hindi, "राम")
    assert before[0] == after[0]
    assert before[1] != after[1] and b"FreeSans" in after[1] and b"FreeSans" not in before[1]
    assert pdf_hindi.hindi_font("Helvetica-Bold") == pdf_hindi.BOLD and pdf_hindi.hindi_font("Helvetica") == pdf_hindi.REG
