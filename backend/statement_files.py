"""PDF and Excel files for lender statements (one loan, or every loan of the month with a summary page first)."""
import io
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import xlsxwriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

IST = ZoneInfo("Asia/Kolkata")
FONTS = Path(__file__).parent / "assets" / "fonts"
TEAL, INK, MUTED, LINE, SOFT = colors.HexColor("#0F766E"), colors.HexColor("#0F172A"), colors.HexColor("#64748B"), colors.HexColor("#E2E8F0"), colors.HexColor("#F0FDFA")
ROSE, EMERALD = colors.HexColor("#BE123C"), colors.HexColor("#047857")
try:
    pdfmetrics.registerFont(TTFont("SP", str(FONTS / "FreeSans.ttf")))
    pdfmetrics.registerFont(TTFont("SPB", str(FONTS / "FreeSansBold.ttf")))
    REG, BOLD, RUPEE = "SP", "SPB", "₹"
except Exception:  # font missing on a server: plain fonts, "Rs." instead of the rupee sign
    REG, BOLD, RUPEE = "Helvetica", "Helvetica-Bold", "Rs."


def inr(v):
    if v is None:
        return "—"
    neg, v = v < 0, abs(round(float(v), 2))
    whole, paise = f"{v:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    text = ",".join(([head] if head else []) + groups + [tail]) if head or groups else tail
    return f"{'−' if neg else ''}{RUPEE}{text}.{paise}"


def nice_date(d):
    try:
        return date.fromisoformat(d).strftime("%d %b %Y")
    except (TypeError, ValueError):
        return d or "—"


def p(text, size=8.5, bold=False, color=INK, right=False):
    return Paragraph(str(text), ParagraphStyle("s", fontName=BOLD if bold else REG, fontSize=size, leading=size + 3, textColor=color,
                                               alignment=TA_RIGHT if right else 0))


def grid(rows, widths, head=True, zebra=True, total=False):
    t = Table(rows, colWidths=widths, repeatRows=1 if head else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
             ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE)]
    if head:
        style += [("BACKGROUND", (0, 0), (-1, 0), TEAL), ("LINEBELOW", (0, 0), (-1, 0), 0, TEAL)]
    if zebra:
        style += [("ROWBACKGROUNDS", (0, 1), (-1, -1 if not total else -2), [colors.white, colors.HexColor("#F8FAFC")])]
    if total:
        style += [("BACKGROUND", (0, -1), (-1, -1), SOFT), ("LINEABOVE", (0, -1), (-1, -1), 0.8, TEAL)]
    t.setStyle(TableStyle(style))
    return t


def hcell(text, right=False):
    return p(text, 7.5, True, colors.white, right)


def made_line(meta):
    when = meta.get("generated_at")
    stamp = datetime.fromisoformat(when).astimezone(IST).strftime("%d %b %Y, %I:%M %p IST") if when else datetime.now(IST).strftime("%d %b %Y, %I:%M %p IST")
    how = "Made automatically" if meta.get("mode") == "auto" else "Made"
    return f"{how} on {stamp} · SitePe"


def header_band(data, title, subtitle):
    company = data["company"].get("name") or "Company"
    band = Table([[p(company, 15, True, colors.white), p(title, 10, True, colors.white, True)],
                  [p(subtitle, 8.5, False, colors.HexColor("#CCFBF1")), p(f"{nice_date(data['period']['from'])} – {nice_date(data['period']['to'])}", 8.5, False,
                                                                           colors.HexColor("#CCFBF1"), True)]],
                 colWidths=[110 * mm, 70 * mm])
    band.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TEAL), ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                              ("TOPPADDING", (0, 0), (-1, 0), 10), ("BOTTOMPADDING", (0, -1), (-1, -1), 10)]))
    return band


def boxes(items):
    cells = [[p(label.upper(), 6.5, True, MUTED) for label, _, _ in items], [p(value, 12, True, color) for _, value, color in items]]
    t = Table(cells, colWidths=[180 * mm / len(items)] * len(items))
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LINE), ("INNERGRID", (0, 0), (-1, -1), 0.6, LINE), ("BACKGROUND", (0, 0), (-1, -1), colors.white),
                           ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    return t


def loan_story(data, loan):
    out = [header_band(data, "Lender Interest Statement", f"{data['label']} · {loan['lender']} · {loan['loan_no']}"), Spacer(1, 6)]
    facts = [("Lender", loan["lender"]), ("Loan", f"{loan['loan_no']} {('· ' + loan['loan_name']) if loan['loan_name'] else ''}"),
             ("Site", loan["site"] or "—"), ("Started", nice_date(loan["start_date"])),
             ("Interest", f"{loan.get('rate', '—')}% a year" if loan["verified"] else "—"), ("Day count", loan.get("day_count") or "—"),
             ("Interest cycle", loan.get("frequency") or "—"), ("Approved amount", inr(loan["approved_principal"]))]
    rows = [[p(k, 7, True, MUTED), p(v, 8.5), p(k2, 7, True, MUTED), p(v2, 8.5)] for (k, v), (k2, v2) in zip(facts[::2], facts[1::2])]
    ft = Table(rows, colWidths=[28 * mm, 62 * mm, 28 * mm, 62 * mm])
    ft.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.3, LINE), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    out += [ft, Spacer(1, 8)]
    if not loan["verified"]:
        return out + [p(f"Not certified: {loan['reason']}", 9, True, ROSE)]
    o, c = loan["opening"], loan["closing"]
    out += [boxes([("Opening owed", inr(o["owed"]), INK), ("Interest this month", inr(loan["interest_for_month"]), colors.HexColor("#B45309")),
                   ("Paid this month", inr(loan["cash_paid"]), EMERALD), ("Closing owed", inr(c["owed"]), ROSE)]), Spacer(1, 8)]
    bal = [[hcell("Balance"), hcell("Opening", True), hcell("Closing", True)]]
    for label, key in (("Principal", "principal"), ("Interest earned, not paid", "interest_unpaid"), ("Interest paid in advance", "prepaid_interest")):
        bal.append([p(label), p(inr(o[key]), right=True), p(inr(c[key]), right=True)])
    bal.append([p("Total owed to lender", bold=True), p(inr(o["owed"]), bold=True, right=True), p(inr(c["owed"]), bold=True, right=True)])
    out += [grid(bal, [100 * mm, 40 * mm, 40 * mm], total=True), Spacer(1, 8), p("Entries this month", 9.5, True, TEAL), Spacer(1, 3)]
    mv = [[hcell("Date"), hcell("Entry"), hcell("Principal", True), hcell("Interest", True), hcell("Amount", True)]]
    for m in loan["movements"]:
        mv.append([p(nice_date(m["date"])), p(m["entry"], color=MUTED if m.get("info") else INK), p("" if m.get("info") else inr(m["principal"]), right=True),
                   p("" if m.get("info") else inr(m["interest"]), right=True), p("" if m.get("info") else inr(m["amount"]), right=True)])
    if len(mv) == 1:
        mv.append([p("—"), p("No money moved on this loan this month", color=MUTED), p(""), p(""), p("")])
    out += [grid(mv, [24 * mm, 76 * mm, 27 * mm, 27 * mm, 26 * mm]), Spacer(1, 8), p("How this month's interest was worked out", 9.5, True, TEAL), Spacer(1, 3)]
    wk = [[hcell("From"), hcell("To"), hcell("Days", True), hcell("Principal", True), hcell("Rate", True), hcell("Interest", True)]]
    for s in loan["interest_working"]:
        wk.append([p(nice_date(s["from"])), p(nice_date(s["to"])), p(s["days"], right=True), p(inr(s["principal"]), right=True), p(f"{s['rate']}%", right=True),
                   p(inr(s["interest"]), right=True)])
    if loan["interest_rounding"]:
        wk.append([p("Rounding / dated adjustment"), p(""), p(""), p(""), p(""), p(inr(loan["interest_rounding"]), right=True)])
    wk.append([p("Interest for the month", bold=True), p(""), p(""), p(""), p(""), p(inr(loan["interest_for_month"]), bold=True, right=True)])
    out += [grid(wk, [30 * mm, 30 * mm, 18 * mm, 40 * mm, 22 * mm, 40 * mm], total=True), Spacer(1, 4),
            p(f"Interest = principal × rate × days ÷ {'360' if loan.get('day_count') in ('ACTUAL/360', '30/360') else '365'} for each stretch where principal and rate stay the same.", 7, False, MUTED),
            Spacer(1, 8)]
    ok = loan["checks"]["passed"]
    check = (f"{'Checks passed' if ok else 'Check FAILED'} — Principal: {inr(o['principal'])} + {inr(loan['principal_drawn'])} − {inr(loan['principal_repaid'])} = {inr(c['principal'])}. "
             f"Owed: {inr(o['owed'])} + money in − repaid + interest {inr(loan['interest_for_month'])} − interest paid {inr(loan['interest_paid'])} = {inr(c['owed'])}.")
    out.append(KeepTogether([p(check, 8, True, EMERALD if ok else ROSE)]))
    if loan.get("next_due_date"):
        out.append(p(f"Next interest due date: {nice_date(loan['next_due_date'])} · Interest due and unpaid at month end: {inr(loan['interest_due_unpaid'])}", 7.5, False, MUTED))
    return out


def summary_story(data):
    t = data["totals"]
    out = [header_band(data, "All Lender Statements", f"{data['label']} · {t['loans']} loan{'s' if t['loans'] != 1 else ''}"), Spacer(1, 8),
           boxes([("Opening owed", inr(t["opening_owed"]), INK), ("Interest this month", inr(t["interest_for_month"]), colors.HexColor("#B45309")),
                  ("Interest paid", inr(t["interest_paid"]), EMERALD), ("Closing owed", inr(t["closing_owed"]), ROSE)]), Spacer(1, 10)]
    rows = [[hcell("Lender"), hcell("Loan"), hcell("Rate", True), hcell("Opening owed", True), hcell("In / repaid", True), hcell("Interest", True),
             hcell("Int. paid", True), hcell("Closing owed", True)]]
    for l in data["loans"]:
        if not l["verified"]:
            rows.append([p(l["lender"]), p(l["loan_no"]), p("—", right=True), p("Not certified", color=ROSE), p(""), p(""), p(""), p("")])
            continue
        rows.append([p(l["lender"]), p(l["loan_no"]), p(f"{l['rate']}%", right=True), p(inr(l["opening"]["owed"]), right=True),
                     p(f"{inr(l['principal_drawn'])} / {inr(l['principal_repaid'])}", 7.5, right=True), p(inr(l["interest_for_month"]), right=True),
                     p(inr(l["interest_paid"]), right=True), p(inr(l["closing"]["owed"]), bold=True, right=True)])
    rows.append([p("Total", bold=True), p(""), p(""), p(inr(t["opening_owed"]), bold=True, right=True),
                 p(f"{inr(t['principal_drawn'])} / {inr(t['principal_repaid'])}", 7.5, True, right=True), p(inr(t["interest_for_month"]), bold=True, right=True),
                 p(inr(t["interest_paid"]), bold=True, right=True), p(inr(t["closing_owed"]), bold=True, right=True)])
    out.append(grid(rows, [32 * mm, 30 * mm, 12 * mm, 23 * mm, 27 * mm, 19 * mm, 17 * mm, 20 * mm], total=True))
    out += [Spacer(1, 6), p("Every loan's own statement follows on the next pages." + (" All checks passed." if t["all_checks_passed"] else " Some checks FAILED — see the loan pages."),
                            8, True, EMERALD if t["all_checks_passed"] else ROSE)]
    return out


def pdf(data, loan_id=None, meta=None):
    meta = meta or {}
    buffer = io.BytesIO()
    title = f"{data['company'].get('name', '')} lender statement {data['label']}"

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont(REG, 7)
        canvas.setFillColor(MUTED)
        canvas.drawString(15 * mm, 10 * mm, made_line(meta) + (" · Month in progress: figures up to today" if data.get("in_progress") else ""))
        canvas.drawRightString(195 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=14 * mm, bottomMargin=16 * mm, title=title)
    if loan_id:
        loan = next((l for l in data["loans"] if l["loan_id"] == loan_id), None)
        story = loan_story(data, loan)
    else:
        story = summary_story(data)
        for loan in data["loans"]:
            story += [PageBreak(), *loan_story(data, loan)]
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


def xlsx(data, loan_id=None, meta=None):
    meta = meta or {}
    buffer = io.BytesIO()
    wb = xlsxwriter.Workbook(buffer, {"in_memory": True})
    f = {"title": wb.add_format({"bold": True, "font_size": 14, "font_color": "#0F172A"}), "muted": wb.add_format({"font_color": "#64748B", "font_size": 9}),
         "head": wb.add_format({"bold": True, "font_color": "#FFFFFF", "bg_color": "#0F766E", "border": 1, "border_color": "#0D9488"}),
         "money": wb.add_format({"num_format": "₹#,##,##0.00"}), "money_b": wb.add_format({"num_format": "₹#,##,##0.00", "bold": True, "bg_color": "#F0FDFA", "top": 1}),
         "bold": wb.add_format({"bold": True}), "total": wb.add_format({"bold": True, "bg_color": "#F0FDFA", "top": 1}),
         "date": wb.add_format({"num_format": "dd-mmm-yyyy"}), "ok": wb.add_format({"bold": True, "font_color": "#047857"}),
         "bad": wb.add_format({"bold": True, "font_color": "#BE123C"}), "pct": wb.add_format({"num_format": "0.00\"%\""})}
    loans = [l for l in data["loans"] if not loan_id or l["loan_id"] == loan_id]

    def day(ws, r, c, v):
        try:
            ws.write_datetime(r, c, datetime.fromisoformat(v), f["date"])
        except (TypeError, ValueError):
            ws.write(r, c, v or "")
    if not loan_id:
        ws = wb.add_worksheet("Summary")
        ws.write(0, 0, f"{data['company'].get('name', '')} — all lender statements, {data['label']}", f["title"])
        ws.write(1, 0, made_line(meta), f["muted"])
        heads = ["Lender", "Loan no", "Loan name", "Site", "Rate %", "Opening owed", "Money in", "Principal repaid", "Interest for month", "Interest paid",
                 "Closing principal", "Closing owed", "Checks"]
        for c, h in enumerate(heads):
            ws.write(3, c, h, f["head"])
        r = 4
        for l in loans:
            ws.write_row(r, 0, [l["lender"], l["loan_no"], l["loan_name"], l["site"]])
            if l["verified"]:
                ws.write_number(r, 4, l["rate"], f["pct"])
                for c, v in enumerate([l["opening"]["owed"], l["principal_drawn"], l["principal_repaid"], l["interest_for_month"], l["interest_paid"],
                                       l["closing"]["principal"], l["closing"]["owed"]], start=5):
                    ws.write_number(r, c, v, f["money"])
                ws.write(r, 12, "Passed" if l["checks"]["passed"] else "FAILED", f["ok"] if l["checks"]["passed"] else f["bad"])
            else:
                ws.write(r, 5, "Not certified: " + l["reason"], f["bad"])
            r += 1
        t = data["totals"]
        ws.write(r, 0, "Total", f["total"])
        for c in range(1, 5):
            ws.write_blank(r, c, None, f["total"])
        for c, v in enumerate([t["opening_owed"], t["principal_drawn"], t["principal_repaid"], t["interest_for_month"], t["interest_paid"], t["closing_principal"],
                               t["closing_owed"]], start=5):
            ws.write_number(r, c, v, f["money_b"])
        ws.set_column(0, 3, 22)
        ws.set_column(4, 12, 16)
        ws.freeze_panes(4, 2)
    used = set()
    for l in loans:
        name = (l["loan_no"].replace("/", "-")[:28] or "Loan")
        while name in used:
            name = name[:26] + "+"
        used.add(name)
        ws = wb.add_worksheet(name)
        ws.set_column(0, 0, 26)
        ws.set_column(1, 5, 18)
        ws.write(0, 0, f"{l['lender']} · {l['loan_no']} — {data['label']}", f["title"])
        ws.write(1, 0, f"{data['company'].get('name', '')} · {made_line(meta)}", f["muted"])
        for i, (k, v) in enumerate([("Loan name", l["loan_name"]), ("Site", l["site"]), ("Started", l["start_date"]), ("Interest cycle", l.get("frequency")),
                                    ("Day count", l.get("day_count")), ("Rate % a year", l.get("rate"))]):
            ws.write(3 + i, 0, k, f["bold"])
            ws.write(3 + i, 1, v if v is not None else "")
        r = 10
        if not l["verified"]:
            ws.write(r, 0, "Not certified: " + l["reason"], f["bad"])
            continue
        ws.write_row(r, 0, ["Balance", "Opening", "Closing"], f["head"])
        for i, (label, key) in enumerate((("Principal", "principal"), ("Interest earned, not paid", "interest_unpaid"), ("Interest paid in advance", "prepaid_interest"),
                                          ("Total owed to lender", "owed")), start=1):
            fmt = f["money_b"] if key == "owed" else f["money"]
            ws.write(r + i, 0, label, f["total"] if key == "owed" else None)
            ws.write_number(r + i, 1, l["opening"][key], fmt)
            ws.write_number(r + i, 2, l["closing"][key], fmt)
        r += 7
        ws.write_row(r, 0, ["Date", "Entry", "Principal", "Interest", "Amount"], f["head"])
        for m in l["movements"]:
            r += 1
            day(ws, r, 0, m["date"])
            ws.write(r, 1, m["entry"])
            if not m.get("info"):
                for c, k in ((2, "principal"), (3, "interest"), (4, "amount")):
                    ws.write_number(r, c, m[k], f["money"])
        r += 3
        ws.write_row(r, 0, ["From", "To", "Days", "Principal", "Rate %", "Interest"], f["head"])
        for s in l["interest_working"]:
            r += 1
            day(ws, r, 0, s["from"])
            day(ws, r, 1, s["to"])
            ws.write_number(r, 2, s["days"])
            ws.write_number(r, 3, s["principal"], f["money"])
            ws.write_number(r, 4, s["rate"], f["pct"])
            ws.write_number(r, 5, s["interest"], f["money"])
        if l["interest_rounding"]:
            r += 1
            ws.write(r, 0, "Rounding / dated adjustment")
            ws.write_number(r, 5, l["interest_rounding"], f["money"])
        r += 1
        ws.write(r, 0, "Interest for the month", f["total"])
        for c in range(1, 5):
            ws.write_blank(r, c, None, f["total"])
        ws.write_number(r, 5, l["interest_for_month"], f["money_b"])
        r += 2
        ws.write(r, 0, "Checks passed: principal and amount owed tie to the paise" if l["checks"]["passed"] else "Check FAILED", f["ok"] if l["checks"]["passed"] else f["bad"])
    wb.close()
    return buffer.getvalue()
