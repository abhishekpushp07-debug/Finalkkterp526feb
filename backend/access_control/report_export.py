"""Exports serialize actual scoped report payloads, never placeholder successes."""
import csv
import io
import json
import re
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
    if isinstance(value, Money):
        return inr(value)
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, default=str)
    return "" if value is None else value


class Money(float):
    """Rupee amount in a readable export: Excel number format, 'Rs' text in PDF/CSV."""


def inr(value):
    sign, whole, paise = "-" if value < 0 else "", *f"{abs(value):.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    groups = [head[max(0, i - 2):i] for i in range(len(head), 0, -2)][::-1]
    return f"{sign}Rs {','.join(groups + [tail]) if head else tail}.{paise}"


READABLE_HIDDEN = re.compile(r"(^|_)ids?$|^(source_type|source_date|original_source_type|line_index)$")
READABLE_MONEY = re.compile(r"(value|impact|amount|commission|receivable|received|pending|excess_collection|receipt|entitlement|adjustments|collections|position|cash_effect|bill)$"
                            r"|^period_(dispatched|received|returned)$|^commission_(period|ytd)$")
READABLE_COUNT = re.compile(r"count|days|deals$|_pct$|rate|_index$|quantity|qty")
READABLE_UNIT_MONEY = {"opening", "opening_introduced", "increases", "decreases", "closing", "calculated_closing", "difference"}
READABLE_TEXT = re.compile(r"(^|_)(status|kind|type)$")
# Salary/CTC payloads (report name contains "Salary"): every amount column carries paise in rupees.
SALARY_MONEY = re.compile(r"(gross|deductions|recovered|payable|paid|cutoff|due|_pf|_esi|ctc|balance|salary|advance|cost|"
                          r"overpayment|earned|issued|outstanding|change|earnings|introduced|by_component)$")
READABLE_LABELS = {"challan_no": "System Challan No", "company_challan_no": "Company Challan No", "vehicle_no": "Vehicle No",
                   "transfer_no": "Transfer No", "site": "Site", "source_count": "Entries", "missing_history_count": "Missing History",
                   "disabled_wallets_closing": "Disabled Wallets (Not In Total)", "disabled_wallets_opening": "Disabled Wallets At Opening (Not In Total)",
                   "disabled_wallet_cash": "Disabled Wallets (Not In Total)"}
TRANSFER_LABELS = {"from": "From Site", "to": "To Site", "count": "Transfers", "route": "Route (From → To)"}
ACRONYMS = {"Upi": "UPI", "Ytd": "YTD", "Gst": "GST", "Tds": "TDS", "Fy": "FY", "Neft": "NEFT", "Rtgs": "RTGS", "Pct": "%",
            "Pf": "PF", "Esi": "ESI", "Ctc": "CTC"}
SALARY_LABELS = {"paid_through_cutoff": "Paid", "residual_due": "Due", "entitlement_before_recovery": "Entitlement",
                 "net_salary": "Net Payable", "balance": "Due", "staff_name": "Staff", "slip_part": "Amount Basis",
                 "gross_salary_cost": "Gross Cost", "salary_due": "Due", "period_salary_entitlement_change": "Net Earned",
                 "opening_salary_balance": "Opening Due", "combined_balance": "Net (Due − Advance)", "total_balance": "Closing Due"}
MODES = {"upi": "UPI", "bank": "Bank", "cash": "Cash", "neft": "NEFT", "rtgs": "RTGS", "imps": "IMPS", "cheque": "Cheque"}
READABLE_DASH = re.compile(r"(^|_)(mode|last4|reference|reference_no)$")
READABLE_TITLES = {"positions": "Transfers", "sources": "Stock Movements", "tiles": "Summary", "data": "Details",
                   "disabled_wallets": "Disabled Wallets (Not In Total)"}
READABLE_FIRST = {"sources": ["date", "transfer_no", "site", "kind", "item", "unit", "quantity", "value"]}
WALLET_LABELS = {"wallet_name": "Wallet", "wallet_type": "Wallet Type", "opening_balance": "Opening", "opening_introduced": "Opening Cash Added",
                 "credits": "Cash In", "debits": "Cash Out", "current_balance": "Closing", "known_recorded_balance": "Recorded Closing",
                 "transfer_amount": "Amount", "counterparty": "Other Wallet", "scoped_debit": "Paid Out (In Scope)",
                 "scoped_credit": "Received (In Scope)", "scoped_cash_change": "Net Change (In Scope)", "kind": "Entry Type",
                 "total_balance": "Total Closing", "total_transferred": "Total Transferred", "transfer_count": "Transfers",
                 "disabled_wallets_not_in_total": "Disabled Wallets (Not In Total)", "disabled_wallets_count": "Disabled Wallets"}
WALLET_MONEY = {"opening_balance", "opening_introduced", "credits", "debits", "current_balance", "known_recorded_balance", "scoped_debit",
                "scoped_credit", "scoped_cash_change", "company_expense", "total_balance", "total_transferred", "total_spent",
                "disabled_wallets_not_in_total"}
WALLET_TITLES = {"sources": "Wallet Entries", "tiles": "Summary", "data": "Details"}


def export_label(key, transfer=True, wallet=False, salary=False):
    named = READABLE_LABELS.get(key) or (TRANSFER_LABELS.get(key) if transfer else None) or (WALLET_LABELS.get(key) if wallet else None) \
        or (SALARY_LABELS.get(key) if salary else None)
    return named or " ".join(ACRONYMS.get(w, w) for w in key.replace("_", " ").strip().title().split())


def readable_value(key, value, row=None, salary=False):
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if salary and isinstance(value, (int, float)) and not READABLE_COUNT.search(key) and SALARY_MONEY.search(key):
        return Money(round(value, 2))
    if salary and isinstance(value, dict) and value and all(isinstance(v, (int, float)) for v in value.values()):
        return " · ".join(f"{name} {inr(amount)[3:]}" for name, amount in value.items())
    if salary and isinstance(value, list) and value and all(isinstance(v, dict) for v in value):
        return f"{len(value)} source entries"
    if isinstance(value, (int, float)) and row and row.get("source_type") == "wallet" and key in WALLET_MONEY:
        return Money(round(value, 2))
    if isinstance(value, (int, float)) and not READABLE_COUNT.search(key) and (READABLE_MONEY.search(key) or (row and row.get("unit") == "INR" and key in READABLE_UNIT_MONEY)):
        return Money(round(value, 2))
    if isinstance(value, list) and all(not isinstance(v, (dict, list)) for v in value):
        return ", ".join(str(v) for v in value)
    if isinstance(value, str) and READABLE_TEXT.search(key):
        return value.replace("_", " ").capitalize()
    if READABLE_DASH.search(key) and value in (None, ""):
        return "—"
    if isinstance(value, str) and re.search(r"(^|_)mode$", key):
        return MODES.get(value.lower(), value)
    return value


def readable_tables(payload):
    """Human headings, rupees with paise, no raw ID columns; skips the duplicate tiles/data copies."""
    sections = payload.get("sections")
    if sections is None:  # flat report payloads (e.g. P2): tiles + bridge + rows
        sections = {k: payload[k] for k in ("tiles", "period_bridge", "financial_year", "data") if payload.get(k)}
    rows_all = [r for v in sections.values() if isinstance(v, list) for r in v if isinstance(r, dict)]
    # Cash wallet custody rows are never site/stock transfers.
    wallet = any(r.get("source_type") == "wallet" for r in rows_all)
    # Transfer-only labels/columns (From/To Site, Transfer No) never leak into other reports.
    transfer = not wallet and any(r.get("source_type") == "transfer" or "transfer_no" in r or "transfer_id" in r for r in rows_all)
    titles = {**READABLE_TITLES, **(WALLET_TITLES if wallet else {})}
    if wallet:
        titles["breakdown"] = "Transfers" if any("transfer_amount" in r for r in sections.get("breakdown") or []) else "Wallets"
    sites, numbers = {}, {}
    for r in rows_all:
        sites.setdefault(r.get("source_site_id"), r.get("from"))
        sites.setdefault(r.get("destination_site_id"), r.get("to"))
        if r.get("transfer_no"):
            numbers.setdefault(r.get("source_id"), r["transfer_no"])
    salary = bool(re.search(r"Salary|CTC", str(payload.get("report_name") or "")))
    period = payload.get("period") or {}
    head = [["Report", payload.get("report_name")], ["Period", f"{period.get('from') or 'All history'} to {period.get('to', '')}"],
            ["Basis", payload.get("basis")], ["Evidence", payload.get("evidence_status")]]
    tables = [("Report", ["Field", "Value"], [r for r in head if r[1]])]
    for key, value in sections.items():
        if key == "breakdown" and value == sections.get("positions"):
            continue  # same rows as Transfers; never print them twice
        title = titles.get(key) or export_label(key)
        if isinstance(value, dict):
            context = {"source_type": "wallet"} if wallet else None
            rows = [[export_label(k, transfer, wallet, salary), readable_value(k, v, context, salary)] for k, v in value.items() if not READABLE_HIDDEN.search(k) and not isinstance(v, (dict, list))]
            tables.append((title, ["Field", "Value"], rows))
        elif value and all(isinstance(r, dict) for r in value):
            value = [{**r, "transfer_no": r.get("transfer_no") or numbers.get(r.get("transfer_id")), "site": r.get("site") or sites.get(r.get("site_id"))}
                     if transfer and ("transfer_id" in r or "site_id" in r) else r for r in value]
            keys = list(dict.fromkeys(k for r in value for k in r if not READABLE_HIDDEN.search(k)))
            first = [k for k in READABLE_FIRST.get(key, []) if k in keys] if not wallet else []
            keys = first + [k for k in keys if k not in first]
            tables.append((title, [export_label(k, transfer, wallet, salary) for k in keys], [[readable_value(k, r.get(k), r, salary) for k in keys] for r in value]))
        elif value:
            tables.append((title, ["Value"], [[v] for v in value]))
    return tables


def export_payload(payload, filename, format="excel", readable=False):
    tables = readable_tables(payload) if readable else report_tables(payload)
    if sum(len(rows) for _, _, rows in tables) > 10000:
        raise HTTPException(409, "Narrow report filters before exporting over10000 rows")
    output = io.BytesIO()
    if format == "excel":
        import xlsxwriter
        book = xlsxwriter.Workbook(output, {"in_memory": True, "strings_to_formulas": False, "strings_to_urls": False})
        sheet = book.add_worksheet("Report")
        heading = book.add_format({"bold": True, "bg_color": "#E6F4EF", "border": 1})
        money = book.add_format({"num_format": '"₹"#,##0.00'})
        row_no = 0
        for name, columns, rows in tables:
            sheet.write(row_no, 0, name, heading)
            sheet.write_row(row_no + 1, 0, columns, heading)
            for offset, row in enumerate(rows, row_no + 2):
                for col, value in enumerate(row):
                    if isinstance(value, Money):
                        sheet.write_number(offset, col, value, money)
                    else:
                        sheet.write(offset, col, cell(value))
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
                # splitInRow: a row taller than a page (nested line lists) continues on the next page instead of failing.
                table = Table(data, repeatRows=1, colWidths=[740 / len(grid[0])] * len(grid[0]), splitInRow=1)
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