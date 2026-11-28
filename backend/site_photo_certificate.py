"""Delete certificate of an inactive site's photos: one line per photo, as Excel or PDF. Read from the register, which is kept for ever."""
import io
from datetime import datetime, timedelta

from deps import raw_db

WORDS = {"deleted": "Deleted for ever", "blanked": "Blanked (built-in storage cannot delete)", "missing": "Was not in storage any more",
         "pending": "Waiting", "failed": "Could NOT be deleted", "held": "Held: owner to decide", "kept_shared": "Kept: also on another site",
         "kept": "Kept"}
HEAD = ["#", "Entry type", "Entry no.", "Entry date", "Party", "File name", "Size (bytes)", "Fingerprint (SHA-256)", "Uploaded",
        "Result", "When", "Deleted from", "Note"]


def ist(stamp):
    try:
        return (datetime.fromisoformat(stamp) + timedelta(hours=5, minutes=30)).strftime("%d %b %Y %I:%M %p") if stamp else ""
    except (TypeError, ValueError):
        return str(stamp or "")


async def facts(company_id, site_id):
    from employee_activity import ENTRY_LABELS
    site = await raw_db.sites.find_one({"company_id": company_id, "id": site_id}, {"_id": 0, "name": 1, "status": 1, "inactivated_at": 1})
    company = await raw_db.companies.find_one({"id": company_id}, {"_id": 0, "name": 1, "code": 1})
    plan = await raw_db.site_photo_plans.find_one({"_id": site_id, "company_id": company_id}, {"_id": 0}) or {}
    rows = await raw_db.photo_purge_register.find({"company_id": company_id, "site_id": site_id}, {"_id": 0}).sort(
        [("module", 1), ("entry_date", 1), ("entry_no", 1), ("name", 1)]).to_list(None)
    lines = [[i, ENTRY_LABELS.get(r["module"]) or r["module"].replace("_", " ").title(), r.get("entry_no") or "", str(r.get("entry_date") or "")[:10],
              r.get("party") or "", (r.get("name") or "") + (" (taken off earlier)" if r.get("removed_earlier") else ""), r.get("size") or 0,
              r.get("sha256") or "", ist(r.get("uploaded_at")), WORDS.get(r["status"], r["status"]), ist(r.get("done_at")),
              "; ".join(f"{p['place']} = {p['result']}" for p in r.get("places") or []), r.get("last_error") or r.get("hold_reason") or ""]
             for i, r in enumerate(rows, 1)]
    gone = [r for r in rows if r["status"] in ("deleted", "blanked", "missing")]
    run = plan.get("last_run") or {}
    top = [["Company", f"{(company or {}).get('name')} ({(company or {}).get('code')})"], ["Site", (site or {}).get("name")],
           ["Site inactive since", ist((site or {}).get("inactivated_at"))], ["7-day count started", ist(plan.get("started_at"))],
           ["Started by", plan.get("started_by_name")], ["Delete finished", ist(plan.get("done_at"))],
           ["Photos and documents gone for ever", f"{len(gone)} files · {sum(r.get('size') or 0 for r in gone):,} bytes"],
           ["Of these, only blanked", sum(1 for r in gone if r["status"] == "blanked")],
           ["Could not be deleted", sum(1 for r in rows if r["status"] == "failed")],
           ["Kept or held", sum(1 for r in rows if r["status"] in ("held", "kept", "kept_shared"))],
           ["Entries before = after", ("Yes" if run.get("equal") else "No") + f": {run.get('entries', 0):,} entries of {run.get('kinds', 0)} kinds, every one unchanged" if run else "Not run yet"],
           ["Note", "Built-in storage cannot delete a file: it is written over with an empty note, so the photo cannot be read again. "
                    "A copy someone downloaded to a phone or computer is outside the app."]]
    return (site or {}).get("name") or "site", top, lines


def xlsx(top, lines):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    book, bold = Workbook(), Font(bold=True)
    sheet = book.active
    sheet.title = "Delete certificate"
    sheet.append(["Photo delete certificate"])
    sheet["A1"].font = Font(bold=True, size=14)
    for row in top:
        sheet.append(row)
        sheet.cell(row=sheet.max_row, column=1).font = bold
    sheet.append([])
    sheet.append(HEAD)
    for cell in sheet[sheet.max_row]:
        cell.font = bold
    for line in lines:
        sheet.append(line)
    for column, width in zip("ABCDEFGHIJKLM", (34, 22, 20, 12, 24, 34, 14, 66, 20, 34, 20, 60, 40)):
        sheet.column_dimensions[column].width = width
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()


def pdf(top, lines):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    styles, out = getSampleStyleSheet(), io.BytesIO()
    small = styles["BodyText"].clone("small", fontSize=6.5, leading=8)
    text = lambda value: Paragraph(str(value if value is not None else "").replace("&", "&amp;").replace("<", "&lt;"), small)
    doc = SimpleDocTemplate(out, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24, title="Photo delete certificate")
    head = Table([[text(a), text(b)] for a, b in top], colWidths=[170, 620])
    head.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey), ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke)]))
    cols = ["#", "Entry", "Entry no.", "Date", "Party", "File", "Bytes", "Fingerprint", "Result", "When", "Deleted from"]
    body = [[text(c) for c in cols]] + [[text(v) for v in (l[0], l[1], l[2], l[3], l[4], l[5], f"{l[6]:,}", l[7][:16], l[9], l[10], l[11])] for l in lines]
    table = Table(body, colWidths=[20, 62, 78, 46, 80, 110, 42, 70, 90, 70, 122], repeatRows=1)
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.lightgrey), ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
                               ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    doc.build([Paragraph("Photo delete certificate", styles["Title"]), head, Spacer(1, 10), table])
    return out.getvalue()
