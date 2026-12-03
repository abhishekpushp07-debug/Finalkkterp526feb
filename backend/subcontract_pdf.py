"""Theka sheet PDF (Subcontract): one theka on one A4 page for the contractor to sign. Made fresh every time, never stored.
Prints the work, the contractor, the Fixed amount with milestones, and every Kaam / Haazri rate with its dates.
Only for those who see money (it carries the Fixed amount). Never printed: who made / changed it, the history, internal ids."""
import io
import re
from datetime import date, datetime, timedelta
from xml.sax.saxutils import escape
from zoneinfo import ZoneInfo

from fastapi import HTTPException
from fastapi.responses import Response
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Image, KeepInFrame, SimpleDocTemplate, Spacer, Table, TableStyle

from company_logo import logo_bytes
from deps import db
from labour_deals import sees_money
from salary_slip_pdf import rupee_words
from statement_files import INK, LINE, MUTED, inr, nice_date, p
from supplier_settlement import money

IST = ZoneInfo("Asia/Kolkata")
WIDTH, HEIGHT = A4[0] - 30 * mm - 12, A4[1] - 30 * mm - 12   # the page frame keeps 6 pt inside each side
SOFT, AMBER = colors.HexColor("#F8FAFC"), colors.HexColor("#B45309")
OVER = {"warn": "Warn", "block": "Not allowed", "none": "No check"}


def till(versions, i):
    if i + 1 >= len(versions):
        return "onwards"
    return nice_date((date.fromisoformat(versions[i + 1]["from_date"]) - timedelta(days=1)).isoformat())


def style(table, head=True, total=False):
    table.hAlign = "LEFT"
    rules = [("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("BOX", (0, 0), (-1, -1), 0.6, LINE), ("LINEBELOW", (0, 0), (-1, -1), 0.4, LINE),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    if head:
        rules.append(("BACKGROUND", (0, 0), (-1, 0), INK))
    if total:
        rules += [("BACKGROUND", (0, -1), (-1, -1), SOFT), ("LINEABOVE", (0, -1), (-1, -1), 0.8, INK)]
    table.setStyle(TableStyle(rules))
    return table


def head_band(company, logo, theka):
    name = [p(escape(company.get("name") or "Company"), 15, True)]
    if logo:
        try:
            w, h = ImageReader(io.BytesIO(logo)).getSize()
            scale = min(44 * mm / w, 18 * mm / h)
            name = [Image(io.BytesIO(logo), width=w * scale, height=h * scale, hAlign="LEFT"), Spacer(1, 4)] + name
        except Exception:  # a logo that cannot be drawn never stops the sheet: the name alone is printed
            pass
    state = "Active" if theka.get("status") == "active" else "Closed"
    band = Table([[name, [p("SUBCONTRACT SHEET", 12, True, right=True), p(f"Work contract · {state}", 9, False, MUTED, True)]]], colWidths=[WIDTH * 0.62, WIDTH * 0.38])
    band.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "BOTTOM"), ("LINEBELOW", (0, 0), (-1, 0), 1.2, INK), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                              ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0)]))
    return band


def who_block(theka, work, party, site):
    plan = f"{work['planned_qty']:,.4f}".rstrip("0").rstrip(".") + f" {work.get('unit_symbol') or ''}" if work.get("planned_qty") else "—"
    contact = " · ".join(x for x in (party.get("phone"), party.get("address")) if x) or "—"
    cell = lambda label, value: [p(label, 7, True, MUTED), p(escape(value), 10)]  # noqa: E731
    rows = [[cell("SITE", site.get("name") or theka.get("site_name") or "—"), cell("WORK", work.get("name") or theka.get("work_name") or "—")],
            [cell("SUBCONTRACTOR", party.get("name") or theka.get("party_name") or "—"), cell("CONTACT", contact)],
            [cell("SUBCONTRACT FROM", nice_date(theka.get("start_date")) if theka.get("start_date") else "—"), cell("PLANNED QUANTITY", plan)]]
    table = Table(rows, colWidths=[WIDTH * 0.5, WIDTH * 0.5])
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    return table


def fixed_block(fixed):
    if not fixed:
        return []
    out = [p("FIXED AMOUNT", 8, True, MUTED), Spacer(1, 3)]
    box = Table([[p("Fixed amount", 10.5, True), p(inr(fixed["amount"]), 13, True, right=True)]], colWidths=[WIDTH * 0.5, WIDTH * 0.5])
    out += [style(box, head=False), Spacer(1, 2), p(escape(rupee_words(fixed["amount"])), 8, False, MUTED)]
    milestones = fixed.get("milestones") or []
    if not milestones:
        return out + [Spacer(1, 3), p("No milestones: the Fixed amount is billed in installments.", 8.5, False, MUTED), Spacer(1, 10)]
    rows = [[p(h, 7.5, True, colors.white, i > 1) for i, h in enumerate(("#", "MILESTONE", "SHARE", "AMOUNT"))]]
    total = sum(m["percent"] for m in milestones)
    for i, m in enumerate(milestones, 1):
        rows.append([p(str(i), 9), p(escape(m["name"]), 9.5), p(f"{m['percent']:g}%", 9.5, right=True), p(inr(money(fixed["amount"] * m["percent"] / 100)), 9.5, right=True)])
    rows.append([p("", 9), p("Total", 9.5, True), p(f"{total:g}%", 9.5, True, right=True), p(inr(money(fixed["amount"] * total / 100)), 9.5, True, right=True)])
    out += [Spacer(1, 6), style(Table(rows, colWidths=[WIDTH * 0.07, WIDTH * 0.53, WIDTH * 0.15, WIDTH * 0.25], repeatRows=1), total=True)]
    if total < 100:
        out += [Spacer(1, 3), p(f"Milestones cover {total:g}%; the rest ({100 - total:g}%) is billed in installments.", 8, False, MUTED)]
    return out + [Spacer(1, 10)]


def rates_block(lines, kind, title):
    rows = [[p(h, 7.5, True, colors.white, i == 2) for i, h in enumerate(("SERVICE", "UNIT", "RATE", "FROM", "TILL"))]]
    for line in (l for l in lines if l["kind"] == kind):
        unit = "per day" if kind == "attendance" else line["unit"]
        closed = " (closed)" if line.get("status") != "active" else ""
        for i, v in enumerate(line["versions"]):
            rows.append([p(escape(line["item_name"] + closed), 9.5, True) if i == 0 else p(escape(line["item_name"]), 8, False, MUTED), p(escape(unit), 9), p(inr(v["rate"]), 9.5, right=True),
                         p(nice_date(v["from_date"]), 9), p(till(line["versions"], i), 9, color=MUTED)])
    if len(rows) == 1:
        return []
    return [p(title, 8, True, MUTED), Spacer(1, 3), style(Table(rows, colWidths=[WIDTH * 0.34, WIDTH * 0.14, WIDTH * 0.16, WIDTH * 0.18, WIDTH * 0.18], repeatRows=1)), Spacer(1, 10)]


def sign_block(company, party):
    def box(label, name):
        return [p(label, 7.5, True, MUTED), Spacer(1, 26), p("Signature ______________________________", 9), Spacer(1, 5),
                p(f"Name: {escape(name)}" if name else "Name: ______________________________", 9), Spacer(1, 5), p("Date: ________________", 9)]
    table = Table([[box("SUBCONTRACTOR", party.get("name") or ""), box(f"FOR {escape((company.get('name') or 'COMPANY').upper())}", "")]], colWidths=[WIDTH * 0.5, WIDTH * 0.5])
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOX", (0, 0), (0, 0), 0.6, LINE), ("BOX", (1, 0), (1, 0), 0.6, LINE),
                               ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    return table


def theka_pdf(company, logo, theka, work, party, site):
    lines = theka.get("lines") or []
    story = [head_band(company, logo, theka), Spacer(1, 10), who_block(theka, work, party, site), Spacer(1, 6)]
    story += fixed_block(theka.get("fixed"))
    story += rates_block(lines, "work", "QUANTITY RATES (quantity x rate)")
    story += rates_block(lines, "attendance", "ATTENDANCE RATES (per day; half day and overtime as per company rules)")
    if not theka.get("fixed") and not lines:
        story += [p("No Fixed amount and no rates are set on this subcontract yet.", 9, False, AMBER), Spacer(1, 10)]
    elif not lines:
        story += [p("No work or attendance rates: daily entries on this work are a record only.", 8.5, False, MUTED), Spacer(1, 10)]
    over = theka.get("over_plan") or work.get("over_plan") or "warn"
    notes = [f"Each rate applies from its date. Measured quantity above the plan: {OVER.get(over, over)}."]
    if theka.get("note"):
        notes.append(f"Note: {theka['note']}")
    story += [p(escape(" ".join(notes)), 8.5, False, MUTED), Spacer(1, 18), sign_block(company, party),
              Spacer(1, 10), p(f"Made on {datetime.now(IST).strftime('%d %b %Y')}", 7.5, False, MUTED)]
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm,
                            title=f"Subcontract - {party.get('name') or ''} - {work.get('name') or ''}", author=company.get("name") or "")
    page = KeepInFrame(WIDTH, HEIGHT - 6 * mm, story, mode="shrink")
    page.wrapOn(Canvas(io.BytesIO()), WIDTH, HEIGHT - 6 * mm)
    doc.build([page] if getattr(page, "_scale", 1) <= 1.6 else story)   # one page, made a little smaller if needed; a huge theka goes on more pages, never unreadable
    return out.getvalue()


def file_name(theka, work):
    clean = lambda text: re.sub(r"[^A-Za-z0-9 ]+", "", text or "").strip()  # noqa: E731
    return f"Subcontract {clean(theka.get('party_name')) or 'Subcontractor'} {clean(work.get('name') or theka.get('work_name')) or 'Work'}.pdf"


async def theka_response(user, theka_id):
    from subcontracts import load
    if not sees_money(user):
        raise HTTPException(403, "Subcontract sheet me Fixed rakam hai; sirf paisa dekhne wale nikal sakte hain")
    cid = user["company_id"]
    theka = await load(user, theka_id)
    work = await db.site_works.find_one({"company_id": cid, "id": theka["work_id"]}, {"_id": 0}) or {}
    party = await db.parties.find_one({"company_id": cid, "id": theka["party_id"]}, {"_id": 0, "name": 1, "phone": 1, "address": 1}) or {}
    site = await db.sites.find_one({"company_id": cid, "id": theka["site_id"]}, {"_id": 0, "name": 1}) or {}
    company = await db.companies.find_one({"id": cid}, {"_id": 0, "name": 1}) or {}
    data = theka_pdf(company, await logo_bytes(cid), theka, work, party, site)
    return Response(content=data, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="{file_name(theka, work)}"', "Cache-Control": "no-store"})
