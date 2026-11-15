# Inspect downloaded readable Transfer Register xlsx/pdf (UI export check, read-only)
import re
import sys
import openpyxl
import pypdf

xlsx = sys.argv[1] if len(sys.argv) > 1 else "/tmp/transfer.xlsx"
pdf = sys.argv[2] if len(sys.argv) > 2 else "/tmp/transfer.pdf"
wb = openpyxl.load_workbook(xlsx)
headings, idcols, snake, nonnum_money, fmts = [], [], [], [], set()
for ws in wb:
    print("SHEET", ws.title, ws.max_row, ws.max_column)
    for row in ws.iter_rows():
        vals = [c.value for c in row]
        nonempty = [v for v in vals if v not in (None, "")]
        if len(nonempty) == 1 and isinstance(nonempty[0], str):
            headings.append(nonempty[0])
        for c in row:
            v = c.value
            if isinstance(v, str):
                if re.search(r"\bIds?\b", v) and len(v) < 40:
                    idcols.append(v)
                if re.fullmatch(r"[a-z]+(_[a-z0-9]+)+", v):
                    snake.append(v)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                fmts.add(c.number_format)
print("HEADINGS:", headings)
print("ID-like cells:", sorted(set(idcols)))
print("snake_case cells:", sorted(set(snake))[:30])
print("number formats:", fmts)
for ws in wb:
    for i, row in enumerate(ws.iter_rows(values_only=True)):
        if i < 200:
            print([v for v in row if v is not None])
txt = "\n".join(p.extract_text() for p in pypdf.PdfReader(pdf).pages)
print("PDF pages", len(pypdf.PdfReader(pdf).pages), "Rs count", txt.count("Rs"), "8,873.34" in txt)
print(txt[:1500])
