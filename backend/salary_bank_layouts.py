"""Salary Phase 2 (plan 12 Dec, B2): the downloaded bank files, in each bank's standard bulk-upload layout. If a bank gave the company its own
layout, the first small Live upload shows it and only the column lists below change.
Axis: the salary-upload Excel (97-2003 .xls for the bank's file converter): every field text, Amount a number with 2 decimals, the rows' total
on the Summary sheet = the amount entered on the bank site. SBI (Corporate Internet Banking bulk upload): pipe-separated text, SBI-to-SBI and
other banks (NEFT / RTGS) as separate files."""
import io
import re
from datetime import date

import xlwt

AXIS_COLUMNS = ("Payment Mode", "Debit Account Number", "Beneficiary Account Number", "Beneficiary Name", "IFSC Code", "Amount",
                "Value Date", "Narration", "Employee Reference")


def clean(text: str, most: int) -> str:
    """Banks refuse special characters in names and narrations; also cut to the bank's length."""
    return re.sub(r"\s+", " ", re.sub(r"[^A-Za-z0-9 .]", " ", str(text or ""))).strip().upper()[:most]


def narration(doc: dict) -> str:
    return clean(f"SALARY {date.fromisoformat(doc['month'] + '-01').strftime('%b %Y')}", 30)


def day(value: str) -> str:
    return date.fromisoformat(value).strftime("%d-%m-%Y")


def axis_rows(doc: dict) -> list:
    return [(r["mode"], doc["company_bank"]["account_no"], r["payee"]["account_no"], clean(r["payee"].get("banking_name") or r["staff_name"], 35),
             r["payee"]["ifsc"], r["amount"], day(doc["value_date"]), narration(doc), clean(f"{doc['file_no']} {i}", 20))
            for i, r in enumerate(doc["rows"], 1)]


def axis_xls(doc: dict) -> bytes:
    book = xlwt.Workbook(encoding="utf-8")
    sheet, text, amount = book.add_sheet("Salary Upload"), xlwt.easyxf(num_format_str="@"), xlwt.easyxf(num_format_str="0.00")
    for col, title in enumerate(AXIS_COLUMNS):
        sheet.write(0, col, title, text)
    for row, values in enumerate(axis_rows(doc), 1):
        for col, value in enumerate(values):
            sheet.write(row, col, value, amount if col == 5 else text)
    summary = book.add_sheet("Summary")
    for row, (label, value) in enumerate((("File", doc["file_no"]), ("Month", doc["month"]), ("Rows", len(doc["rows"])),
                                          ("Total amount", doc["total"]), ("Debit account", f"••{doc['company_bank']['account_no'][-4:]}"))):
        summary.write(row, 0, label, text)
        summary.write(row, 1, value, amount if label == "Total amount" else text)
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def sbi_txt(doc: dict, part: str) -> str:
    """part "sbi": SBI-to-SBI credits; part "neft": other banks, NEFT below Rs 2 lakh, RTGS from it."""
    lines = []
    for i, r in enumerate(doc["rows"], 1):
        p, name, ref = r["payee"], clean(r["payee"].get("banking_name") or r["staff_name"], 35), clean(f"{doc['file_no']} {i}", 20)
        if part == "sbi" and r["mode"] == "SBI":
            lines.append("|".join((p["account_no"], f"{r['amount']:.2f}", name, narration(doc), ref)))
        elif part == "neft" and r["mode"] != "SBI":
            lines.append("|".join((r["mode"], p["ifsc"], doc["company_bank"]["account_no"], p["account_no"], "INR", f"{r['amount']:.2f}",
                                   narration(doc), name, ref)))
    return "\r\n".join(lines) + "\r\n"


def download(doc: dict, part: str) -> tuple[bytes, str, str]:
    """(content, file name, media type) of one part of a file."""
    base = f"Salary_{doc['bank'].upper()}_{doc['month']}_{doc['file_no'].replace('/', '-')}"
    if doc["bank"] == "axis":
        return axis_xls(doc), f"{base}.xls", "application/vnd.ms-excel"
    return sbi_txt(doc, part).encode("ascii", "replace"), f"{base}_{'SBI-to-SBI' if part == 'sbi' else 'Other-banks-NEFT'}.txt", "text/plain"
