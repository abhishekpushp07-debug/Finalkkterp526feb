"""Salary Slip PDF: one slip on one A4 page, made fresh every time and never stored. Every number is the slip's own.
"Slip PDF" = the lines and the Net; "Slip PDF + payments" adds each payment, Paid so far and Balance.
Never printed: the employer's PF / ESI, the split of the cost over sites, the company's bank, the checker's name."""
import calendar
import io
import re
from datetime import datetime
from itertools import zip_longest
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from fastapi.responses import Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image, KeepInFrame, SimpleDocTemplate, Spacer, Table, TableStyle

from access_control.salary_scope import assert_salary_record
from company_logo import logo_bytes
from deps import db
from statement_files import INK, LINE, MUTED, inr, nice_date, p
from supplier_settlement import money

IST = ZoneInfo("Asia/Kolkata")
WIDTH, HEIGHT = A4[0] - 30 * mm, A4[1] - 30 * mm
SOFT, AMBER, MINUS = colors.HexColor("#F8FAFC"), colors.HexColor("#B45309"), colors.HexColor("#BE123C")
ONES = ("Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen Fifteen Sixteen Seventeen Eighteen Nineteen").split()
MODES = {"cash": "Cash", "upi": "UPI", "cheque": "Cheque"}
TENS = ("", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety")


def number_words(n):
    """A whole number in words, the Indian way (Thousand, Lakh, Crore)."""
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (f" {ONES[n % 10]}" if n % 10 else "")
    for size, name in ((10_000_000, "Crore"), (100_000, "Lakh"), (1000, "Thousand"), (100, "Hundred")):
        if n >= size:
            head, rest = divmod(n, size)
            return f"{number_words(head)} {name}" + (f" {number_words(rest)}" if rest else "")


def rupee_words(amount):
    rupees, paise = divmod(round(abs(money(amount)) * 100), 100)
    return (("Minus " if amount < 0 else "") + f"Rupees {number_words(rupees)}" + (f" and {number_words(paise)} Paise" if paise else "") + " Only")


def month_words(month):
    try:
        return f"{calendar.month_name[int(month[5:7])]} {month[:4]}"
    except (TypeError, ValueError, IndexError):
        return month or ""


def line_name(row):
    hint = f" ({row.get('value')}% of Base Salary)" if row.get("type") == "pct_of_basic" and row.get("name") != "Basic" else ""
    return escape(f"{row.get('name') or ''}{hint}")


def head_band(company, logo, slip):
    name = [p(escape(company.get("name") or "Company"), 16, True)]
    if logo:
        try:
            w, h = ImageReader(io.BytesIO(logo)).getSize()
            scale = min(46 * mm / w, 20 * mm / h)
            name = [Image(io.BytesIO(logo), width=w * scale, height=h * scale, hAlign="LEFT"), Spacer(1, 4)] + name
        except Exception:  # a logo that cannot be drawn never stops the slip: the name alone is printed
            pass
    band = Table([[name, [p("SALARY SLIP", 12, True, right=True), p(escape(month_words(slip.get("month"))), 10, False, MUTED, True)]]], colWidths=[WIDTH * 0.62, WIDTH * 0.38])
    band.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM"), ("LINEBELOW", (0, 0), (-1, 0), 1.2, INK), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                              ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return band


def haazri_block(slip):
    """A Daily slip made from haazri: the month's Present / Half day / Absent / Not marked days and the paid days (the slip's own count)."""
    h = slip.get("haazri")
    if not h:
        return []
    try:
        total = calendar.monthrange(int(slip["month"][:4]), int(slip["month"][5:7]))[1]
    except (KeyError, TypeError, ValueError):
        return []
    blank = max(total - h.get("p", 0) - h.get("h", 0) - h.get("a", 0), 0)
    cells = (("PRESENT (P)", h.get("p", 0)), ("HALF DAY (AADHA)", h.get("h", 0)), ("ABSENT (A)", h.get("a", 0)), ("NOT MARKED", blank),
             ("PAID DAYS", h.get("days", 0)))
    table = Table([[p(name, 7, True, MUTED) for name, _ in cells], [p(f"{value:g}", 12, True) for _, value in cells]], colWidths=[WIDTH / 5] * 5)
    table.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LINE), ("LINEAFTER", (0, 0), (-2, -1), 0.4, LINE), ("BACKGROUND", (-1, 0), (-1, -1), SOFT),
                               ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    basic = next((r for r in slip.get("earnings") or [] if r.get("code") == "basic" or r.get("name") == "Basic"), {})
    note = f"Haazri {month_words(slip.get('month'))}: {total} din · Paid days = P + ½ × Aadha"
    if basic.get("value"):
        note += f" · Daily rate {inr(basic['value'])} × {h.get('days', 0):g} = {inr(basic.get('amount') or 0)}"
    return [Spacer(1, 10), p("ATTENDANCE (HAAZRI)", 8, True, MUTED), Spacer(1, 3), table, Spacer(1, 3), p(escape(note), 8, False, MUTED)]


def lines_table(slip):
    cut = lambda v: p(inr(v), 9.5, right=True)  # noqa: E731
    rows = [[p("EARNINGS", 7.5, True, colors.white), p("AMOUNT", 7.5, True, colors.white, True), p("DEDUCTIONS", 7.5, True, colors.white), p("AMOUNT", 7.5, True, colors.white, True)]]
    for add, less in zip_longest(slip.get("earnings") or [], slip.get("deductions") or []):
        rows.append([p(line_name(add), 9.5) if add else "", cut(add.get("amount") or 0) if add else "",
                     p(line_name(less), 9.5) if less else "", cut(less.get("amount") or 0) if less else ""])
    rows.append([p("Gross", 9.5, True), p(inr(slip.get("gross") or 0), 9.5, True, right=True),
                 p("Total deductions", 9.5, True), p(inr(slip.get("total_deductions") or 0), 9.5, True, right=True)])
    table = Table(rows, colWidths=[WIDTH * 0.30, WIDTH * 0.20, WIDTH * 0.30, WIDTH * 0.20])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), INK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 1), (-1, -2), 0.4, LINE),
                               ("LINEAFTER", (1, 0), (1, -1), 0.6, LINE), ("BACKGROUND", (0, -1), (-1, -1), SOFT), ("LINEABOVE", (0, -1), (-1, -1), 0.8, INK),
                               ("BOX", (0, 0), (-1, -1), 0.6, LINE), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    return table


def net_box(slip):
    net = slip.get("net_salary") or 0
    box = Table([[p("NET SALARY", 11, True, colors.white), p(inr(net), 17, True, colors.white, True)]], colWidths=[WIDTH * 0.45, WIDTH * 0.55])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), INK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 10),
                             ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 9), ("BOTTOMPADDING", (0, 0), (-1, -1), 11)]))
    return [box, Spacer(1, 4), p(escape(rupee_words(net)), 9, False, MUTED)]


def payments_block(slip, payments):
    rows = [[p(h, 7.5, True, colors.white, i == 3) for i, h in enumerate(("DATE", "PAYMENT NO", "PAID BY", "AMOUNT"))]]
    for pay in payments:
        back = bool(pay.get("reverses_salary_payment_id")) or (pay.get("amount") or 0) < 0
        tone = MINUS if back else INK
        rows.append([p(nice_date(pay.get("payment_date")), 9, color=tone), p(escape(pay.get("pay_no") or ""), 9, color=tone),
                     p(MODES.get(pay.get("payment_mode"), "Bank") + (" · payment cancelled" if back else ""), 9, color=tone),
                     p(inr(pay.get("amount") or 0), 9, color=tone, right=True)])
    if not payments:
        rows.append([p("No payment made yet", 9, color=MUTED), "", "", ""])
    rows.append([p("Paid so far", 9.5, True), "", "", p(inr(slip.get("paid_amount") or 0), 9.5, True, right=True)])
    rows.append([p("Balance", 10.5, True), "", "", p(inr(slip.get("balance") or 0), 10.5, True, right=True)])
    table = Table(rows, colWidths=[WIDTH * 0.20, WIDTH * 0.28, WIDTH * 0.30, WIDTH * 0.22])
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), INK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 1), (-1, -3), 0.4, LINE),
                               ("LINEABOVE", (0, -2), (-1, -2), 0.8, INK), ("BACKGROUND", (0, -2), (-1, -1), SOFT), ("BOX", (0, 0), (-1, -1), 0.6, LINE),
                               ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
    out = [Spacer(1, 12), p("PAYMENTS", 8, True, MUTED), Spacer(1, 3), table]
    if money(sum(pay.get("amount") or 0 for pay in payments)) != money(slip.get("paid_amount") or 0):
        out += [Spacer(1, 3), p("Paid so far is the slip's own figure; the dated payments above do not show every part of it.", 7.5, False, MUTED)]
    return out


def slip_pdf(company, logo, slip, payments=None):
    """PDF bytes. `payments` None = lines and Net only; a list (may be empty) = also the payments, Paid so far and Balance."""
    who = Table([[[p("EMPLOYEE", 7, True, MUTED), p(escape(slip.get("staff_name") or ""), 13, True)],
                  [p("DESIGNATION", 7, True, MUTED, True), p(escape(slip.get("designation") or "-"), 10.5, right=True)]]], colWidths=[WIDTH * 0.62, WIDTH * 0.38])
    who.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    story = [head_band(company, logo, slip), Spacer(1, 10), who]
    if slip.get("checked_status") != "checked":
        story += [Spacer(1, 3), p("Not checked yet", 8.5, True, AMBER)]
    story += [*haazri_block(slip), Spacer(1, 12), lines_table(slip), Spacer(1, 12), *net_box(slip)]
    if payments is not None:
        story += payments_block(slip, payments)
    story += [Spacer(1, 14), p(f"Made on {datetime.now(IST).strftime('%d %b %Y')}", 7.5, False, MUTED)]
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
                            title=f"Salary Slip - {slip.get('staff_name') or ''} - {month_words(slip.get('month'))}", author=company.get("name") or "")
    doc.build([KeepInFrame(WIDTH, HEIGHT - 6 * mm, story, mode="shrink")])   # always one page: a long slip is made smaller, never cut
    return out.getvalue()


def file_name(slip, with_payments):
    staff = re.sub(r"[^A-Za-z0-9 ]+", "", slip.get("staff_name") or "").strip() or "Staff"
    return f"Salary Slip {staff} {month_words(slip.get('month'))}{' with payments' if with_payments else ''}.pdf"


async def slip_response(user, slip_id, with_payments):
    cid = user["company_id"]
    slip = await db.salary_slips.find_one({"id": slip_id, "company_id": cid, "is_deleted": {"$ne": True}}, {"_id": 0})
    if not slip:
        raise HTTPException(404, "Slip not found")
    assert_salary_record(user, slip)
    payments = None
    if with_payments:
        from rejected_rule import counting
        payments = await db.salary_payments.find(counting({"company_id": cid, "slip_id": slip_id}), {"_id": 0, "payment_date": 1, "pay_no": 1, "payment_mode": 1, "amount": 1,
                                                 "reverses_salary_payment_id": 1, "created_at": 1}).sort([("payment_date", 1), ("created_at", 1)]).to_list(500)
    company = await db.companies.find_one({"id": cid}, {"_id": 0, "name": 1}) or {}
    data = slip_pdf(company, await logo_bytes(cid), slip, payments)
    return Response(content=data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{file_name(slip, with_payments)}"', "Cache-Control": "no-store"})
