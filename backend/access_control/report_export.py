"""Exports serialize actual scoped report payloads, never placeholder successes."""
import csv
import io
import json
from html import escape
from fastapi import HTTPException
from fastapi.responses import StreamingResponse


def report_tables(payload, prefix="Report"):
    tables = []
    if isinstance(payload, list):
        if payload and all(isinstance(row, dict) for row in payload):
            columns = list(dict.fromkeys(key for row in payload for key in row if key != "_id"))
            tables.append((prefix, columns, [[row.get(key, "") for key in columns] for row in payload]))
        elif payload:
            tables.append((prefix, ["value"], [[value] for value in payload]))
    elif isinstance(payload, dict):
        values = [[key, value] for key, value in payload.items() if not isinstance(value, (dict, list))]
        if values:
            tables.append((prefix, ["field", "value"], values))
        for key, value in payload.items():
            if isinstance(value, (dict, list)):
                tables.extend(report_tables(value, key.replace("_", " ").title()))
    return tables


def cell(value):
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return "" if value is None else value


def export_payload(payload, filename, format="excel"):
    tables = report_tables(payload)
    if sum(len(rows) for _, _, rows in tables) > 10000:
        raise HTTPException(409, "Narrow report filters before exporting over10000 rows")
    output = io.BytesIO()
    if format == "excel":
        import xlsxwriter
        book = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
        sheet = book.add_worksheet("Report")
        heading = book.add_format({"bold": True, "bg_color": "#E6F4EF", "border": 1})
        row_no = 0
        for name, columns, rows in tables:
            sheet.write(row_no, 0, name, heading)
            sheet.write_row(row_no + 1, 0, columns, heading)
            for offset, row in enumerate(rows, row_no + 2):
                sheet.write_row(offset, 0, [cell(value) for value in row])
            row_no += len(rows) + 4
        sheet.set_column(0, 30, 22)
        book.close()
        media, suffix = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", "xlsx"
    elif format == "pdf":
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        styles = getSampleStyleSheet()
        elements = []
        for name, columns, rows in tables:
            elements += [Paragraph(escape(name), styles["Heading2"]), Spacer(1, 8)]
            # Split wide tables into column groups rather than clipping data.
            identity = 2 if columns[:2] == ["supplier_id", "site_id"] else 1
            remaining = list(range(identity, len(columns)))
            groups = [remaining[start:start + 6 - identity] for start in range(0, len(remaining), 6 - identity)] or [[]]
            for group in groups:
                indices = list(range(identity)) + group
                grid = [[columns[i] for i in indices], *[[row[i] for i in indices] for row in rows]]
                data = [[Paragraph(escape(str(cell(v))), styles["BodyText"]) for v in row] for row in grid]
                table = Table(data, repeatRows=1, colWidths=[740 / len(grid[0])] * len(grid[0]))
                table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 0.5, "grey")]))
                elements += [table, Spacer(1, 12)]
        SimpleDocTemplate(output, pagesize=landscape(A4)).build(elements)
        media, suffix = "application/pdf", "pdf"
    elif format == "csv":
        text = io.StringIO()
        writer = csv.writer(text)
        for name, columns, rows in tables:
            writer.writerow([name]); writer.writerow(columns)
            for row in rows:
                values = [cell(v) for v in row]
                writer.writerow(["'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v for v in values])
            writer.writerow([])
        output.write(text.getvalue().encode("utf-8-sig"))
        media, suffix = "text/csv", "csv"
    else:
        raise HTTPException(400, "Export format must be excel, pdf or csv")
    output.seek(0)
    return StreamingResponse(output, media_type=media, headers={"Content-Disposition": f'attachment; filename="{filename}.{suffix}"', "Cache-Control": "private, no-store"})