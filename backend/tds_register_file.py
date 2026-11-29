"""TDS Register as an Excel file: a Summary sheet and one sheet per tab, the same figures as the screen (paise kept)."""
from universal_book.xlsx import Pen

M, T, C = "money", "text", "count"
SHEETS = [
    ("All individuals", "individuals", [("party", "Individual", T), ("party_type", "Type", T), ("pan", "PAN", T), ("pan_status", "PAN status", T), ("entries", "Entries", C),
                                        ("credited", "Paid / credited", M), ("bill_tds", "Individual TDS from bills", M), ("payment_tds", "Individual TDS from payments", M),
                                        ("salary_tds", "Salary TDS", M), ("tds", "Individual TDS cut", M), ("opening", "Before this period", M), ("deposited", "Deposited", M), ("to_deposit", "To deposit", M)]),
    ("From bills", "from_bills", [("date", "Date", T), ("bill_no", "Bill no", T), ("supplier_invoice_no", "Supplier invoice no", T), ("party", "Individual", T), ("pan", "PAN", T),
                                  ("site", "Site", T), ("bill_amount", "Bill amount", M), ("tds", "Individual TDS", M), ("deposited", "Deposited", M), ("due", "To deposit", M),
                                  ("challan_text", "Challan (reference · amount)", T), ("status", "Status", T), ("audit_text", "In Audit", T)]),
    ("Deposits", "deposits", [("date", "Date", T), ("ref", "Challan / reference", T), ("bill_no", "Bill no", T), ("party", "Individual", T), ("pan", "PAN", T), ("bank", "Bank", T),
                              ("amount", "Amount", M), ("earlier_text", "Bill of an earlier period", T)]),
    ("From payments", "from_payments", [("date", "Date", T), ("payment_no", "Payment no", T), ("party", "Individual", T), ("pan", "PAN", T), ("kind", "Kind", T), ("site", "Site", T),
                                        ("party_part", "Paid to party", M), ("tds", "Individual TDS", M), ("total", "Total credited", M), ("challan", "Challan", T),
                                        ("bank", "Bank", T), ("cancel", "Cancel", T)]),
    ("Salary TDS", "from_salary", [("month_label", "Salary month", T), ("date", "Cut on", T), ("party", "Staff", T), ("designation", "Designation", T), ("pan", "PAN", T),
                                   ("site", "Site", T), ("base", "Base salary", M), ("gross", "Gross", M), ("tds", "Salary TDS", M), ("deposited", "Deposited", M),
                                   ("due", "To deposit", M), ("challan_text", "Challan (reference · amount)", T), ("deposit_day", "Deposit date", T), ("status", "Status", T),
                                   ("checking_text", "Slip in Checking", T)]),
    ("Salary TDS deposits", "salary_deposits", [("date", "Date", T), ("deposit_no", "Deposit no", T), ("ref", "Challan / reference", T), ("bank", "Bank", T), ("kind", "Entry", T),
                                                ("staff_count", "Staff lines", C), ("staff", "Staff (salary month)", T), ("amount", "Amount", M), ("cancelled_text", "Cancelled", T),
                                                ("remarks", "Remarks", T)]),
    ("Govt TDS", "govt", [("date", "Date", T), ("ref", "Receipt no", T), ("ra_bill", "RA bill", T), ("site", "Site", T), ("kind", "Type", T), ("gross", "Gross", M),
                          ("tds", "Govt TDS", M), ("net", "Net received", M), ("bank", "Bank", T)]),
]
TILES = [("tds", "Individual TDS cut"), ("bill_tds", "  from bills"), ("payment_tds", "  from payments"), ("salary_tds", "  from salary (Salary TDS)"), ("opening", "Individual TDS to deposit before this period"),
         ("deposited", "Individual TDS deposited"), ("to_deposit", "Individual TDS to deposit (end of period)"), ("individuals", "Individuals with Individual TDS"),
         ("pan_missing", "  of them PAN missing / wrong"), ("salary_to_deposit", "Salary TDS to deposit (end of period)"), ("govt_tds", "Govt TDS (cut from our receipts)"), ("govt_gross", "  on gross receipts"),
         ("not_in_audit_bills", "Bills with Individual TDS not In Audit"), ("not_in_audit_tds", "  their Individual TDS")]


def day(iso):
    return f"{iso[8:10]}-{iso[5:7]}-{iso[:4]}" if iso and len(iso) >= 10 else iso


def flat(key, row):
    if key == "challan_text":
        return " | ".join(f"{c['ref']} · {c['amount']:,.2f}" for c in row["challans"])
    if key == "audit_text":
        return "Yes" if row["in_audit"] else "No"
    if key == "earlier_text":
        return "Yes" if row["earlier_bill"] else ""
    if key == "deposit_day":
        return day(row["deposit_date"])
    if key == "checking_text":
        return "" if row["checking"] == "checked" else "Yes"
    if key == "cancelled_text":
        return "Yes" if row["cancelled"] else ""
    if key == "pan_status":
        return {"valid": "OK", "invalid": "Wrong format", "missing": "Missing"}.get(row[key], row[key])
    return day(row[key]) if key == "date" else row.get(key)


def xlsx(data, company, made_by, made_at):
    pen = Pen()
    sheet = pen.sheet("Summary")
    sheet.line(["TDS Register"], pen.title)
    for name, text in (("Company", company), ("Period", data["period"]["label"]), ("From", day(data["period"]["from"])), ("To", day(data["period"]["to"])),
                       ("Made", f"{made_at} · {made_by}")):
        sheet.line([name, text])
    sheet.row += 1
    for key, label in TILES:
        sheet.put(0, label, bold=not label.startswith(" "))
        sheet.put(1, data["tiles"][key], C if key in ("individuals", "pan_missing", "not_in_audit_bills") else M)
        sheet.row += 1
    sheet.row += 1
    for line in data["basis"]:
        sheet.line([line], pen.note)
    sheet.done()
    for name, key, cols in SHEETS:
        sheet = pen.sheet(name)
        sheet.line([label for _, label, _ in cols], pen.head)
        for row in data[key]:
            for at, (field, _, kind) in enumerate(cols):
                sheet.put(at, flat(field, row), kind)
            sheet.row += 1
        if data[key]:
            sheet.put(0, f"Total · {len(data[key])}", bold=True)
            for at, (field, _, kind) in enumerate(cols):
                if kind == M:
                    sheet.put(at, round(sum(r[field] for r in data[key]), 2), M, bold=True)
            sheet.row += 1
        sheet.done(freeze=True)
    pen.book.close()
    return pen.out.getvalue()
