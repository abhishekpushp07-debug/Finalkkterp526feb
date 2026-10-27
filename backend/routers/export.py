"""
Universal Report Export Router - Handles PDF/Excel export for ALL report sections.
Accepts JSON data from frontend and renders it.
"""
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional, Any
from datetime import datetime, timezone
import io

from deps import get_current_user

router = APIRouter(prefix="/api/export", tags=["Export"])


class ExportRequest(BaseModel):
    report_name: str
    data: Any
    format: str = "excel"  # "excel", "pdf", or "csv"


def _flatten_value(val):
    """Convert any value to a string for export."""
    if val is None:
        return ""
    if isinstance(val, (list, dict)):
        return str(val)
    return val


def _extract_tables(data: dict) -> list:
    """Extract all array-of-dict sections from report data as exportable tables."""
    tables = []
    for key, value in data.items():
        if key == "report_name":
            continue
        if isinstance(value, list) and len(value) > 0 and isinstance(value[0], dict):
            tables.append({"title": key.replace("_", " ").title(), "rows": value})
        elif isinstance(value, dict):
            # Check for nested arrays
            for sub_key, sub_val in value.items():
                if isinstance(sub_val, list) and len(sub_val) > 0 and isinstance(sub_val[0], dict):
                    tables.append({"title": f"{key} - {sub_key}".replace("_", " ").title(), "rows": sub_val})
            # Also add the dict itself as a summary row
            flat = {k: v for k, v in value.items() if not isinstance(v, (list, dict))}
            if flat:
                tables.append({"title": key.replace("_", " ").title(), "rows": [flat]})
    return tables


def _extract_summary(data: dict) -> dict:
    """Extract top-level scalar values as summary."""
    summary = {}
    for key, value in data.items():
        if key == "report_name":
            continue
        if isinstance(value, (int, float, str, bool)):
            summary[key] = value
    return summary


@router.post("/report")
async def export_report(request: ExportRequest, user: dict = Depends(get_current_user)):
    """Universal export: accept report JSON data, return Excel, PDF, or CSV."""
    report_name = request.report_name or "Report"
    data = request.data
    fmt = request.format

    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="Data must be a JSON object")

    if data.get("basis") == "supplier-settlement-v164" or data.get("report_contract") == "source-positions-v165":
        # All source rows/columns, including the date/basis bridge, in every format.
        # The old generic PDF renderer deliberately previews only 50 rows/10 columns.
        from access_control.report_export import export_payload
        return export_payload(data, report_name, fmt)

    tables = _extract_tables(data)
    summary = _extract_summary(data)
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M")
    safe_name = report_name.replace(" ", "_").replace("/", "_")[:40]

    # CSV export
    if fmt == "csv":
        import csv
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow([report_name])
        writer.writerow([f"Generated: {now_str}"])
        writer.writerow([])
        if summary:
            writer.writerow(["Summary"])
            for k, v in summary.items():
                writer.writerow([k.replace("_", " ").title(), v])
            writer.writerow([])
        for table in tables:
            writer.writerow([table["title"]])
            if table["rows"]:
                headers = list(table["rows"][0].keys())
                writer.writerow([h.replace("_", " ").title() for h in headers])
                for row in table["rows"]:
                    writer.writerow([_flatten_value(row.get(h)) for h in headers])
            writer.writerow([])
        csv_bytes = output.getvalue().encode("utf-8-sig")
        return StreamingResponse(
            io.BytesIO(csv_bytes),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{safe_name}.csv"'}
        )

    if fmt == "excel":
        import xlsxwriter
        output = io.BytesIO()
        wb = xlsxwriter.Workbook(output, {"in_memory": True})
        ws = wb.add_worksheet("Report")

        title_fmt = wb.add_format({"bold": True, "font_size": 14, "font_color": "#1a365d"})
        subtitle_fmt = wb.add_format({"font_size": 10, "font_color": "#64748b"})
        section_fmt = wb.add_format({"bold": True, "font_size": 11, "bg_color": "#f1f5f9", "bottom": 1})
        header_fmt = wb.add_format({"bold": True, "bg_color": "#1e293b", "font_color": "white", "border": 1, "text_wrap": True})
        cell_fmt = wb.add_format({"border": 1, "text_wrap": True})
        money_fmt = wb.add_format({"border": 1, "num_format": "₹#,##0.00"})
        num_fmt = wb.add_format({"border": 1, "num_format": "#,##0.00"})
        pct_fmt = wb.add_format({"border": 1, "num_format": "0.00%"})
        summary_key_fmt = wb.add_format({"bold": True, "font_color": "#475569"})
        summary_val_fmt = wb.add_format({"bold": True, "font_color": "#0f172a", "num_format": "#,##0.00"})

        row = 0
        ws.write(row, 0, report_name, title_fmt)
        row += 1
        ws.write(row, 0, f"Generated: {now_str}", subtitle_fmt)
        row += 2

        # Summary section
        if summary:
            ws.write(row, 0, "Summary", section_fmt)
            ws.write(row, 1, "", section_fmt)
            row += 1
            for k, v in summary.items():
                label = k.replace("_", " ").title()
                ws.write(row, 0, label, summary_key_fmt)
                if isinstance(v, (int, float)):
                    ws.write(row, 1, v, summary_val_fmt)
                else:
                    ws.write(row, 1, str(v))
                row += 1
            row += 1

        # Data tables
        for table in tables:
            ws.write(row, 0, table["title"], section_fmt)
            for ci in range(1, 10):
                ws.write(row, ci, "", section_fmt)
            row += 1

            if not table["rows"]:
                ws.write(row, 0, "No data", cell_fmt)
                row += 2
                continue

            keys = [k for k in table["rows"][0].keys() if not k.startswith("_") and k not in ("party_id", "site_id", "item_id")]
            money_keys = {"amount", "value", "cost", "total", "paid", "billed", "outstanding", "income", "expense", "profit", "balance", "debit", "credit", "cash", "bank", "budget", "actual", "variance", "total_amount", "total_value", "total_qty", "avg_rate", "rate", "min_rate", "max_rate", "avg_rate", "latest_rate", "dead_value", "est_cost", "reorder_value", "gross", "net", "retention", "tax", "subtotal", "net_amount", "gross_amount", "total_outstanding"}

            for ci, k in enumerate(keys):
                ws.write(row, ci, k.replace("_", " ").title(), header_fmt)
                ws.set_column(ci, ci, max(12, len(k) + 4))
            row += 1

            for record in table["rows"]:
                for ci, k in enumerate(keys):
                    val = record.get(k)
                    if val is None:
                        ws.write(row, ci, "", cell_fmt)
                    elif isinstance(val, (int, float)):
                        is_money = any(mk in k.lower() for mk in money_keys)
                        is_pct = "pct" in k.lower() or "percent" in k.lower() or "margin" in k.lower() or "ratio" in k.lower()
                        if is_pct:
                            ws.write(row, ci, val / 100 if val > 1 else val, pct_fmt)
                        elif is_money:
                            ws.write(row, ci, val, money_fmt)
                        else:
                            ws.write(row, ci, val, num_fmt)
                    else:
                        ws.write(row, ci, str(val), cell_fmt)
                row += 1
            row += 1

        wb.close()
        output.seek(0)
        filename = f"{safe_name}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.xlsx"
        return StreamingResponse(output, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", headers={"Content-Disposition": f'attachment; filename="{filename}"'})

    else:  # PDF
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm

        output = io.BytesIO()
        doc = SimpleDocTemplate(output, pagesize=landscape(A4), leftMargin=15*mm, rightMargin=15*mm, topMargin=15*mm, bottomMargin=15*mm)
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle("ReportTitle", parent=styles["Title"], fontSize=16, textColor=colors.HexColor("#1e293b"))
        subtitle_style = ParagraphStyle("ReportSubtitle", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#64748b"))
        section_style = ParagraphStyle("SectionTitle", parent=styles["Heading2"], fontSize=11, textColor=colors.HexColor("#0f172a"), spaceAfter=6)
        cell_style = ParagraphStyle("Cell", parent=styles["Normal"], fontSize=7, leading=9)

        elements = []
        elements.append(Paragraph(report_name, title_style))
        elements.append(Paragraph(f"Generated: {now_str}", subtitle_style))
        elements.append(Spacer(1, 10))

        # Summary
        if summary:
            elements.append(Paragraph("Summary", section_style))
            summary_data = [["Field", "Value"]]
            for k, v in summary.items():
                label = k.replace("_", " ").title()
                if isinstance(v, float):
                    val_str = f"{v:,.2f}"
                elif isinstance(v, int):
                    val_str = f"{v:,}"
                else:
                    val_str = str(v)
                summary_data.append([label, val_str])
            t = Table(summary_data, colWidths=[120, 150])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]))
            elements.append(t)
            elements.append(Spacer(1, 12))

        # Tables
        for table in tables:
            elements.append(Paragraph(table["title"], section_style))
            if not table["rows"]:
                elements.append(Paragraph("No data", cell_style))
                elements.append(Spacer(1, 8))
                continue

            keys = [k for k in table["rows"][0].keys() if not k.startswith("_") and k not in ("party_id", "site_id", "item_id")][:10]
            header_row = [k.replace("_", " ").title() for k in keys]
            pdf_data = [header_row]

            for record in table["rows"][:50]:
                row_data = []
                for k in keys:
                    val = record.get(k)
                    if val is None:
                        row_data.append("")
                    elif isinstance(val, float):
                        row_data.append(f"{val:,.2f}")
                    elif isinstance(val, int):
                        row_data.append(f"{val:,}")
                    else:
                        row_data.append(str(val)[:40])
                pdf_data.append(row_data)

            num_cols = len(keys)
            available_width = 750
            col_width = available_width / num_cols
            t = Table(pdf_data, colWidths=[col_width] * num_cols)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, 0), 7),
                ("FONTSIZE", (0, 1), (-1, -1), 6.5),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            elements.append(t)
            if len(table["rows"]) > 50:
                elements.append(Paragraph(f"Showing 50 of {len(table['rows'])} rows", subtitle_style))
            elements.append(Spacer(1, 12))

        doc.build(elements)
        output.seek(0)
        filename = f"{safe_name}_{datetime.now(timezone.utc).strftime('%Y%m%d')}.pdf"
        return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"'})
