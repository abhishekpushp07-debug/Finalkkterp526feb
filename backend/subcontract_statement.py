"""Subcontractor Statement PDF (owner 2026-12-03): the sheet the subcontractor is given. Read only; every figure is the website's own:
the S7 Subcontract report (subcontracts and their bills) and the verified /ledgers statement (opening -> closing, running balance).
Dates and sites are the report's filters. Never printed: Checking status, internal remarks, the Fixed plan (planned quantity, plan %,
kimat from the plan, baaki)."""
import io
import re
from datetime import UTC, datetime

from fastapi import HTTPException
from fastapi.responses import StreamingResponse
from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate, Spacer, Table, TableStyle

from access_control.report_export import inr
from bill_settlement_core import positions
from deps import db
from labour_deals import boss
from party_statement import (
    INK,
    LINE,
    MUTED,
    SOFT,
    _p,
    balance_text,
    statement_rows,
    statement_totals,
)
from subcontract_report import BILL_FIELDS, dec, period_of, report
from supplier_settlement import money

TOTAL_BG, REVERSAL_BG = colors.HexColor("#f1f5f9"), colors.HexColor("#fff1f2")


def amount(value):
    return inr(value) if value else "-"


def qty(value):
    return f"{round(value, 3):g}"


def grid(cols, rows, width, total=None, shade=()):
    """cols: (heading, share of width, right aligned). The total row is bold on a grey band."""
    body = [[_p(h, 7, colors.white, True, TA_RIGHT if right else None) for h, _, right in cols]]
    body += [[_p(v, 7.5, bold=row is total, align=TA_RIGHT if right else None) for v, (_, _, right) in zip(row, cols)] for row in rows + ([total] if total else [])]
    table = Table(body, colWidths=[share * width for _, share, _ in cols], repeatRows=1)
    style = [("BACKGROUND", (0, 0), (-1, 0), INK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINE),
             ("TOPPADDING", (0, 0), (-1, -1), 3.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5)]
    if total:
        style += [("BACKGROUND", (0, -1), (-1, -1), TOTAL_BG), ("LINEABOVE", (0, -1), (-1, -1), 1, INK)]
    table.setStyle(TableStyle(style + [("BACKGROUND", (0, i + 1), (-1, i + 1), REVERSAL_BG) for i in shade]))
    return table


def busy(t):
    """Shown: an open subcontract, or one with work, attendance or a bill / held retention in the period."""
    return (t["status"] == "active" or any(k["qty"] for k in t["kaam"]) or bool(t["haazri"])
            or any(t["money"][k] for k in ("billed_gross", "retention_held")))


def subcontract_table(c, width):
    rows = []
    for t in filter(busy, c["thekas"]):
        m = t["money"]
        done = "; ".join(f"{k['item_name']} {qty(k['qty'])} {k.get('unit') or ''}".strip() for k in t["kaam"] if k["qty"])
        days = "; ".join(f"{h['item_name']} {qty(h['days'])} days" + (f" + {qty(h['overtime'])} OT" if h["overtime"] else "") for h in t["haazri"] if h["days"] or h["overtime"])
        rows.append([f"{t['site_name']} · {t['work_name']}" + (" (closed)" if t["status"] == "closed" else ""), done or "-", days or "-", amount(t["kimat"]["fixed"]),
                     amount(m["billed_gross"]), amount(m["katauti"]), amount(m["gst"]), amount(m["bill_net"]), amount(m["retention_held"])])
    s = c["totals"]
    fixed = money(sum((dec(t["kimat"]["fixed"]) for t in filter(busy, c["thekas"])), dec(0)))
    total = ["Total", "", "", amount(fixed), amount(s["billed_gross"]), amount(s["katauti"]), amount(s["gst"]), amount(s["bill_net"]), amount(s["retention_held"])]
    cols = (("Site · Work", .18, False), ("Work done", .16, False), ("Attendance", .14, False), ("Fixed amount", .09, True), ("Billed", .09, True),
            ("Deductions", .1, True), ("GST", .06, True), ("Bill net", .09, True), ("Retention held", .09, True))
    return grid(cols, rows, width, total)


async def bill_table(cid, c, end, width):
    works = {}
    for t in c["thekas"]:
        for b in t["bills"]:
            if b["in_period"]:
                works.setdefault(b["id"], []).append(t["work_name"])
    if not works:
        return None
    bills = await db.bills.find({"company_id": cid, "id": {"$in": list(works)}}, BILL_FIELDS).sort([("bill_date", 1), ("bill_no", 1)]).to_list(None)
    held = await positions(cid, bills, end)
    rows, sums = [], {k: dec(0) for k in ("gross", "katauti", "gst", "net", "held")}
    for b in bills:
        t = b.get("sc_totals") or {}
        line = {"gross": dec(t.get("subtotal")), "katauti": dec(t.get("katauti_before")) + dec(t.get("katauti_after")), "gst": dec(b.get("gst_amount")),
                "net": dec(b.get("grand_total")), "held": dec(held.get(b["id"], {}).get("retention_held"))}
        for k in sums:
            sums[k] += line[k]
        rows.append([b.get("bill_no") or "", b["bill_date"], ", ".join(dict.fromkeys(works[b["id"]])), *(amount(money(line[k])) for k in sums)])
    cols = (("Bill no.", .15, False), ("Date", .1, False), ("Work", .25, False), ("Work + Fixed", .11, True), ("Deductions", .1, True), ("GST", .08, True),
            ("Bill net", .11, True), ("Retention held", .1, True))
    return grid(cols, rows, width, ["Total", "", f"{len(rows)} bills", *(amount(money(v)) for v in sums.values())])


def ledger_table(rows, totals, start, end, width):
    lines = [[start or "", "", "Opening balance", "", "", "", balance_text(totals["opening"])]]
    lines += [[r["date"], r["ref_no"], r["particulars"] + (" (reversal)" if r["reversal"] else ""), r["site"], amount(r["due"]), amount(r["paid"]), balance_text(r["balance"])] for r in rows]
    cols = (("Date", .1, False), ("Ref no.", .16, False), ("Particulars", .25, False), ("Site", .12, False), ("Bill (+)", .11, True), ("Paid (-)", .11, True), ("Balance", .15, True))
    return grid(cols, lines, width, [end, "", "Closing balance", "", amount(totals["due"]), amount(totals["paid"]), balance_text(totals["closing"])],
                shade=[i + 1 for i, r in enumerate(rows) if r["reversal"]])


def summary_strip(totals, summary, width):
    cash = money(summary.get("cash_paid_net") or 0)
    tiles = [("Total paid", amount(cash)), ("Bills (+)", amount(totals["due"])), ("Retention held", amount(money(summary.get("held_retention") or 0))),
             ("Closing balance", balance_text(totals["closing"]))]
    strip = Table([[[_p(k, 7, MUTED), _p(v, 11 if i == 0 else 10, bold=True)] for i, (k, v) in enumerate(tiles)]], colWidths=[width / 4] * 4)
    strip.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LINE), ("INNERGRID", (0, 0), (-1, -1), 0.6, LINE), ("BACKGROUND", (0, 0), (-1, -1), SOFT),
                               ("BACKGROUND", (0, 0), (0, 0), colors.HexColor("#ecfdf5")), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    other = money(totals["paid"] - cash)
    sum_line = (f"Opening {balance_text(totals['opening'])} + bills {amount(totals['due'])} - paid {amount(cash)}"
                + (f" - TDS / other adjustments {inr(other)}" if abs(other) >= 0.01 else "") + f" = closing {balance_text(totals['closing'])}.")
    part = [f"retention held {inr(summary.get('held_retention') or 0)}" if summary.get("held_retention") else "",
            f"payable now {inr(summary.get('payable_now') or 0)}" if summary.get("payable_now") else "",
            f"advance {inr(summary.get('unapplied_advance') or 0)}" if summary.get("unapplied_advance") else ""]
    split = "; ".join(p for p in part if p)
    return [strip, Spacer(1, 4), _p(sum_line, 7.5, MUTED)] + ([_p(f"Of this: {split}.", 7.5, MUTED)] if split else [])


def footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MUTED)
    canvas.drawString(14 * mm, 9 * mm, "Computer-generated statement. Payments are to the subcontractor, not split by subcontract. Reversals are shown as minus.")
    canvas.drawRightString(A4[0] - 14 * mm, 9 * mm, f"Page {doc.page}")
    canvas.restoreState()


async def statement_response(user, party_id, site_ids=None, date_from=None, date_to=None):
    if not (boss(user) or "operations.ledgers.view" in (user.get("permission_keys") or [])):
        raise HTTPException(403, "Statement me poora ledger hai: Ledger dekhne ki ijazat chahiye")
    from routers.transactions import get_party_ledger
    start, end = period_of(date_from, date_to)
    data = await report(user, site_ids, party_id, None, None, start, end)
    c = next((x for x in data["contractors"] if x["party_id"] == party_id), None)
    if not c:
        raise HTTPException(404, "In filters me is subcontractor ka koi subcontract nahi mila")
    ledger = await get_party_ledger(party_id, start, end, site_ids, include_links=False, user=user, page_size=10000)
    if ledger.get("entries_complete") is False:
        raise HTTPException(409, "Choose a shorter date range for a complete statement")
    cid = user["company_id"]
    company = await db.companies.find_one({"id": cid}, {"_id": 0, "name": 1, "phone": 1, "address": 1, "gstin": 1}) or {}
    party = await db.parties.find_one({"id": party_id, "company_id": cid}, {"_id": 0, "name": 1, "party_type": 1, "phone": 1, "gstin": 1, "address": 1}) or {}
    wanted = [s for s in (site_ids or "").split(",") if s.strip()]
    sites = [s["name"] for s in await db.sites.find({"company_id": cid, "id": {"$in": wanted}}, {"_id": 0, "name": 1}).to_list(len(wanted))] if wanted else []
    rows = statement_rows(ledger["entries"])
    totals = statement_totals(ledger["summary"].get("opening_balance") or 0, rows)
    width, out = A4[0] - 28 * mm, io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=12 * mm, bottomMargin=16 * mm,
                            title=f"Subcontractor Statement - {party.get('name') or c['party_name']}", author=company.get("name") or "")
    contact = " · ".join(x for x in (company.get("address"), company.get("phone") and f"Ph {company['phone']}", company.get("gstin") and f"GSTIN {company['gstin']}") if x)
    head = Table([[[_p(company.get("name") or "", 14, bold=True), _p(contact, 8, MUTED)],
                   [_p("SUBCONTRACTOR STATEMENT", 11, bold=True, align=TA_RIGHT), _p(f"{start or 'All recorded history'} to {end}", 8, MUTED, align=TA_RIGHT)]]],
                 colWidths=[width * 0.6, width * 0.4])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, 0), 1.2, INK), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    who = [x for x in (party.get("phone") and f"Ph {party['phone']}", party.get("gstin") and f"GSTIN {party['gstin']}") if x]
    to = Table([[[_p("Statement for", 7, MUTED), _p(party.get("name") or c["party_name"], 12, bold=True), _p(" · ".join(who), 8, MUTED), _p(party.get("address") or "", 8, MUTED)],
                 [_p("Sites", 7, MUTED, align=TA_RIGHT), _p(", ".join(sites) or "All sites", 8, align=TA_RIGHT),
                  _p(f"Generated {datetime.now(UTC).strftime('%d %b %Y')}", 7, MUTED, align=TA_RIGHT)]]], colWidths=[width * 0.6, width * 0.4])
    to.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("TOPPADDING", (0, 0), (-1, -1), 8)]))
    bills, shown = await bill_table(cid, c, end, width), list(filter(busy, c["thekas"]))
    title = lambda text: [Spacer(1, 12), _p(text, 9, bold=True), Spacer(1, 4)]
    story = [head, to, Spacer(1, 8), *summary_strip(totals, ledger["summary"], width),
             *title(f"Subcontracts ({len(shown)})"), subcontract_table(c, width),
             *([_p(f"{len(c['thekas']) - len(shown)} closed subcontracts with nothing in this period are not listed.", 7, MUTED)] if len(shown) < len(c["thekas"]) else []),
             *((title("Subcontract bills") + [bills]) if bills else []),
             *title("Ledger (every bill and payment, with running balance)"), ledger_table(rows, totals, start, end, width)]
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    out.seek(0)
    name = re.sub(r"[^A-Za-z0-9_-]+", "_", party.get("name") or c["party_name"] or "subcontractor").strip("_")[:60]
    return StreamingResponse(out, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="Subcontractor_Statement_{name}_{start or "start"}_to_{end}.pdf"',
        "X-Statement-Closing": str(totals["closing"]), "X-Statement-Paid": str(money(ledger["summary"].get("cash_paid_net") or 0)),
        "Access-Control-Expose-Headers": "Content-Disposition, X-Statement-Closing, X-Statement-Paid"})
