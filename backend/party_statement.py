"""Shareable party statement (opening → closing) built from the verified /ledgers statement.
A reversal is shown as a minus amount in the column of the entry it cancels; the running balance is unchanged."""
import io
import re
from datetime import datetime, timezone

from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from access_control.report_export import inr
from supplier_settlement import money

INK, MUTED, LINE, SOFT, MINUS = (colors.HexColor(c) for c in ("#0f172a", "#64748b", "#e2e8f0", "#f8fafc", "#be123c"))


def statement_rows(entries):
    rows = []
    for e in entries:
        due, paid, reversal = money(e.get("debit") or 0), money(e.get("credit") or 0), "reversal" in (e.get("type") or "")
        if reversal:
            due, paid = money(-paid), money(-due)
        rows.append({"date": e.get("date") or "", "ref_no": e.get("ref_no") or "", "particulars": e.get("description") or (e.get("type") or "").replace("_", " ").title(),
                     "site": e.get("site_name") or "", "due": due, "paid": paid, "balance": money(e.get("balance") or 0), "reversal": reversal})
    return rows


def statement_totals(opening, rows):
    due, paid = money(sum(r["due"] for r in rows)), money(sum(r["paid"] for r in rows))
    return {"opening": money(opening), "due": due, "paid": paid, "closing": money(opening + due - paid)}


def balance_text(value):
    return "Settled" if not value else f"{inr(abs(value))} {'payable' if value > 0 else 'advance'}"


def _p(text, size=8, color=INK, bold=False, align=None):
    style = ParagraphStyle("s", fontName="Helvetica-Bold" if bold else "Helvetica", fontSize=size, leading=size + 3, textColor=color, **({"alignment": align} if align is not None else {}))
    return Paragraph(str(text).replace("&", "&amp;").replace("<", "&lt;"), style)


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(14 * mm, 9 * mm, "Computer-generated statement. Reversed / cancelled entries are shown as minus amounts.")
    canvas.drawRightString(A4[0] - 14 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


def statement_pdf(ledger, company, party, sites_label):
    summary, filters = ledger["summary"], ledger.get("filters_applied") or {}
    rows = statement_rows(ledger["entries"])
    totals = statement_totals(summary.get("opening_balance") or 0, rows)
    start, end = filters.get("from_date"), filters.get("to_date") or datetime.now(timezone.utc).date().isoformat()
    width = A4[0] - 28 * mm
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=16 * mm,
                            title=f"Statement - {party.get('name')}", author=company.get("name") or "")
    contact = " · ".join(x for x in (company.get("address"), company.get("phone") and f"Ph {company['phone']}", company.get("gstin") and f"GSTIN {company['gstin']}") if x)
    head = Table([[[_p(company.get("name") or "", 14, bold=True), _p(contact, 8, MUTED)],
                   [_p("STATEMENT OF ACCOUNT", 11, bold=True, align=TA_RIGHT), _p(f"{start or 'All recorded history'} to {end}", 8, MUTED, align=TA_RIGHT)]]],
                 colWidths=[width * 0.6, width * 0.4])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 1.2, INK), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    who = [x for x in (party.get("party_type", "").replace("_", " ").title(), party.get("phone") and f"Ph {party['phone']}", party.get("gstin") and f"GSTIN {party['gstin']}") if x]
    to = Table([[[_p("Statement for", 7, MUTED), _p(party.get("name") or "", 12, bold=True), _p(" · ".join(who), 8, MUTED), _p(party.get("address") or "", 8, MUTED)],
                 [_p("Sites", 7, MUTED, align=TA_RIGHT), _p(sites_label, 8, align=TA_RIGHT), _p(f"Generated {datetime.now(timezone.utc).strftime('%d %b %Y')}", 7, MUTED, align=TA_RIGHT)]]],
               colWidths=[width * 0.6, width * 0.4])
    to.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 8)]))
    tiles = [("Opening balance", balance_text(totals["opening"])), ("Due added (+)", inr(totals["due"])), ("Paid / adjusted (-)", inr(totals["paid"])), ("Closing balance", balance_text(totals["closing"]))]
    strip = Table([[[_p(k, 7, MUTED), _p(v, 10, MINUS if i == 3 and totals["closing"] > 0 else INK, bold=True)] for i, (k, v) in enumerate(tiles)]], colWidths=[width / 4] * 4)
    strip.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LINE), ("INNERGRID", (0, 0), (-1, -1), 0.6, LINE), ("BACKGROUND", (0, 0), (-1, -1), SOFT),
                               ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    amount = lambda v: _p(inr(v) if v else "-", 7.5, MINUS if v < 0 else INK, align=TA_RIGHT)  # noqa: E731
    body = [[_p(h, 7, colors.white, True, TA_RIGHT if i > 3 else None) for i, h in enumerate(("Date", "Ref no.", "Particulars", "Site", "Due (+)", "Paid (-)", "Balance"))],
            [_p(start or "", 7.5), "", _p("Opening balance", 7.5, bold=True), "", "", "", _p(balance_text(totals["opening"]), 7.5, bold=True, align=TA_RIGHT)]]
    for r in rows:
        body.append([_p(r["date"], 7.5), _p(r["ref_no"], 7.5), _p(r["particulars"] + (" (reversal)" if r["reversal"] else ""), 7.5, MINUS if r["reversal"] else INK),
                     _p(r["site"], 7), amount(r["due"]), amount(r["paid"]), _p(balance_text(r["balance"]), 7.5, align=TA_RIGHT)])
    body.append([_p(end, 7.5), "", _p("Closing balance", 8, bold=True), "", _p(inr(totals["due"]), 7.5, bold=True, align=TA_RIGHT),
                 _p(inr(totals["paid"]), 7.5, bold=True, align=TA_RIGHT), _p(balance_text(totals["closing"]), 8, bold=True, align=TA_RIGHT)])
    table = Table(body, colWidths=[w * width for w in (0.10, 0.17, 0.23, 0.12, 0.12, 0.12, 0.14)], repeatRows=1)
    style = [("BACKGROUND", (0, 0), (-1, 0), INK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 1), (-1, -2), 0.4, LINE),
             ("BACKGROUND", (0, 1), (-1, 1), SOFT), ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f1f5f9")), ("LINEABOVE", (0, -1), (-1, -1), 1, INK),
             ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]
    style += [("BACKGROUND", (0, i + 2), (-1, i + 2), colors.HexColor("#fff1f2")) for i, r in enumerate(rows) if r["reversal"]]
    table.setStyle(TableStyle(style))
    note = _p("Balance: payable = amount due to the party; advance = amount paid ahead of dues.", 7, MUTED)
    doc.build([head, to, Spacer(1, 8), strip, Spacer(1, 10), table, Spacer(1, 6), note], onFirstPage=_footer, onLaterPages=_footer)
    out.seek(0)
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", party.get("name") or "party").strip("_")[:60]
    filename = f"Statement_{name}_{start or 'start'}_to_{end}.pdf"
    return StreamingResponse(out, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{filename}"',
                                                                        "X-Statement-Closing": str(totals["closing"]), "Access-Control-Expose-Headers": "Content-Disposition, X-Statement-Closing"})
