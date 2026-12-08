"""Dues & Advance Book as files: the PDF book and the Excel file, written from the very same book() the screen shows.

A file is made in the background (the screen shows the step) and kept in this module's own two collections:
one place per person and file type, written over by that person's next file. Business data is only read.
"""
import asyncio
import hashlib
import io
import logging
import uuid
from datetime import datetime, timedelta, timezone
from xml.sax.saxutils import escape

from fastapi import HTTPException
from reportlab.lib.colors import white
from reportlab.lib.pagesizes import A4
from reportlab.platypus import BaseDocTemplate, Frame, NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle

import dues_book
from business_commands.context import request_context
from control_sources import IST
from deps import raw_db
from universal_book import blocks as b
from universal_book import pdf as ub
from universal_book.filters import day_text
from universal_book.store import revision
from universal_book.xlsx import Pen

logger = logging.getLogger("dues_book")
JOBS, PARTS = raw_db.dues_book_files, raw_db.dues_book_file_parts
SLICE, AT_ONCE, STALE = 8_000_000, 4, timedelta(minutes=20)
FILES = {"pdf": "application/pdf", "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"}
GONE = "Yeh file ab rakhi nahi hai. Dobara banaiye."
MEANING = ["DUES = humein dena hai", "ADVANCE = unse lena hai (hamara paisa unke paas hai)", "SETTLED = hisaab barabar"]
LEGEND = "  ·  ".join(MEANING)
SHOWN = {"dues": "Sirf Dues", "advance": "Sirf Advance"}
TONE = {"DUES": ub.ROSE, "ADVANCE": ub.TEAL, "SETTLED": ub.SLATE}
SIZE, CHUNK, KEEP = 7.2, 200, 36   # an individual of up to KEEP lines is never split across two pages
running, indexed = set(), False


def money(value):
    return b.fmt(value, "money", "exact")


def people(count):
    return b.many(count, "individual")


def before_words(value):
    """"Pehle ka baaki" carries its side in words: minus = dues, plus = advance (the screen writes it the same way)."""
    return f"{money(abs(value))} {'dues' if value < 0 else 'advance'}" if b.half_up(value) else "—"


def period_words(period):
    return f"Shuru se {day_text(period['to'])} tak" if period["whole"] else f"{day_text(period['from'])} se {day_text(period['to'])} tak"


def named(chosen, rows, word):
    names = {r["id"]: r["name"] for r in rows}
    shown = [names.get(i, "?") for i in chosen[:3]]
    return f"{word}: " + ", ".join(shown) + (f" +{len(chosen) - 3} aur" if len(chosen) > 3 else "")


def scope_words(data, opts):
    """The filters that made this book, in one plain line."""
    chosen = data["filters"]
    out = [named(chosen["site_ids"], opts["sites"], "Sites") if chosen["site_ids"] else data["first_line"],
           named(chosen["party_types"], opts["party_types"], "Types") if chosen["party_types"] else "Sab types"]
    if chosen["party_ids"]:
        out.append(named(chosen["party_ids"], opts["parties"], "Individuals"))
    if chosen["show"] in SHOWN:
        out.append(SHOWN[chosen["show"]])
    if chosen["hide_settled"]:
        out.append("Settled chhupe hain")
    return " · ".join(out)


def meta_of(user, company, data, opts):
    now = datetime.now(IST)
    return {"title": "Dues & Advance Book", "company": company.get("name") or "", "address": company.get("address") or "", "scope": scope_words(data, opts),
            "period": {"text": period_words(data["period"])}, "as_of": data["as_of"], "as_of_text": day_text(data["as_of"]), "compare": None, "unit": "exact",
            "stable": True, "checks": None, "failed": [], "generated_at": now.strftime("%d %b %Y, %I:%M %p"), "generated_by": user.get("name") or "",
            "ref": "DAB-" + hashlib.sha256(f"{user['company_id']}|{data['filters']}|{now.isoformat()}".encode()).hexdigest()[:8].upper()}


# ── PDF ──────────────────────────────────────────────────────────────────────

def type_columns(ranged, lender=False):
    """Jama and the lender split are sirf jaankari, after the two sums (Phase 2.7c)."""
    return [b.col("label", "Individual type"), b.col("count", "Individuals", "count"), *([b.col("before_text", "Pehle ka baaki")] if ranged else []),
            b.col("billed", "Bill bana", "money"), b.col("paid", "Payment hua", "money"), b.col("dues", "Dues (dena hai)", "money"), b.col("advance", "Advance (lena hai)", "money"),
            b.col("jama", "Jama (lena hai)", "money"), *([b.col("principal_due", "Mool baaki", "money"), b.col("interest_due", "Byaaj baaki", "money")] if lender else [])]


def loan_of(row, key):
    """A lender line's mool / byaaj baaki; '—' (None) on a line that is not a due."""
    return row[key] if row["status"] == "DUES" and key in row else None


def total_row(label, total, bold=False):
    return {"principal_due": None, "interest_due": None, "label": label, **total, "before_text": before_words(total["before"]), "_total": bold}


def saar(data):
    total, ranged = data["summary"], not data["period"]["whole"]
    tiles = b.tiles([b.tile("Kul Dues · humein dena hai", total["dues"], "money", "rose", f"{people(total['dues_count'])} ko"),
                     b.tile("Kul Advance · unse lena hai", total["advance"], "money", "teal", f"{people(total['advance_count'])} ke paas"),
                     b.tile("Kitne individuals par dues", total["dues_count"], "count", "navy", f"kul {people(total['count'])} me se"),
                     b.tile("Settled · hisaab barabar", total["settled_count"], "count", "slate", "individuals")])
    unread = [b.note(f"{people(len(data['unread']))} ki ledger padhi nahi ja saki, isliye woh is book me nahi: " + "; ".join(f"{r['party_name']} ({r['reason']})" for r in data["unread"]))] if data["unread"] else []
    rows = [total_row(kind["label"], kind["total"]) for kind in data["types"]]
    return [b.bullets(MEANING), *unread, tiles, b.table("Type-wise", type_columns(ranged, "principal_due" in total), rows, total=total_row("Kul jod", total)) if rows else b.note("In filters me koi individual nahi mila.")]


def segments(kind, ranged, width):
    """An individual is one bold line with its sites under it. Tables of about CHUNK lines, each with its own heading row.
    A type holding jama gets the Jama column; the lender type gets Mool baaki and Byaaj baaki (sirf jaankari, Phase 2.7c)."""
    jama, lender = kind["total"].get("jama", 0) > 0, "principal_due" in kind["total"]
    head = ["Individual / site", *(["Pehle ka baaki"] if ranged else []), "Bill bana", "Payment hua", *(["Jama (lena hai)"] if jama else []),
            *(["Mool baaki", "Byaaj baaki"] if lender else []), "Baaki", "Status"]
    numbers = len(head) - 2
    each = min(76, (width - 52 - 130) / numbers)
    widths = [width - each * numbers - 52, *[each] * numbers, 52]
    base = [("FONT", (0, 0), (-1, 0), ub.BOLD, SIZE), ("TEXTCOLOR", (0, 0), (-1, 0), white), ("BACKGROUND", (0, 0), (-1, 0), ub.TEAL),
            ("FONT", (0, 1), (-1, -1), ub.REG, SIZE), ("TEXTCOLOR", (0, 1), (-1, -1), ub.INK), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.6), ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("LINEBELOW", (0, 1), (-1, -1), 0.3, ub.LINE), ("BOX", (0, 0), (-1, -1), 0.8, ub.FRAME), ("ALIGN", (1, 0), (-1, -1), "RIGHT")]

    def line(name, face, row):
        side = [*([money(row["jama"]) if row["jama"] else "—"] if jama else []),
                *([money(v) if v is not None else "—" for v in (loan_of(row, "principal_due"), loan_of(row, "interest_due"))] if lender else [])]
        return [ub.fit(name, face, SIZE, widths[0] - 10), *([before_words(row["before"])] if ranged else []), money(row["billed"]), money(row["paid"]), *side,
                money(row["baaki"]), row["status"]]

    chunks = [([head], [])]
    for party in kind["parties"]:
        if len(chunks[-1][0]) > 1 and len(chunks[-1][0]) + 1 + len(party["sites"]) > CHUNK:
            chunks.append(([head], []))
        rows, styles = chunks[-1]
        top = len(rows)
        rows.append(line(party["name"], ub.BOLD, party))
        styles += [("FONTNAME", (0, top), (-1, top), ub.BOLD), ("BACKGROUND", (0, top), (-1, top), ub.SUBTOTAL), ("TEXTCOLOR", (-2, top), (-1, top), TONE[party["status"]])]
        for site in party["sites"]:
            styles.append(("TEXTCOLOR", (-2, len(rows)), (-1, len(rows)), TONE[site["status"]]))
            rows.append(line("    – " + site["site_name"], ub.REG, site))
        if len(rows) - top <= KEEP:
            styles.append(("NOSPLIT", (0, top), (-1, len(rows) - 1)))
    out = []
    for rows, styles in chunks:
        if len(rows) > 1:
            grid = Table(rows, colWidths=widths, repeatRows=1)
            grid.setStyle(TableStyle(base + styles))
            out += [grid, Spacer(1, 5)]
    return out


class Cover(ub.Dark):
    """The Universal Book cover, with the three meanings on it."""

    def draw(self):
        super().draw()
        self.centre(self.height * 0.5 - 34, LEGEND, ub.REG, 7.4, ub.GOLD)


def mark(run, key, title):
    return ub.Mark(lambda _: run.page.setdefault("marks", []).append((key, title, 0)))


def pdf_of(meta, data):
    """(pdf bytes, number of pages)."""
    run, out, inner = ub.Run(meta), io.BytesIO(), ub.FW - 2 * ub.PAD
    run.used = LEGEND   # printed under the head of every page
    ranged, total = not data["period"]["whole"], data["summary"]
    doc = BaseDocTemplate(out, pagesize=A4, leftMargin=0, rightMargin=0, topMargin=0, bottomMargin=0, title=f"{meta['title']} · {meta['company']}", author=meta["company"])
    doc.addPageTemplates([PageTemplate("dark", [Frame(0, 0, ub.W, ub.H, 0, 0, 0, 0)], onPage=ub.paint_dark(run)),
                          PageTemplate("body", [Frame(ub.FX + ub.PAD, ub.FY + ub.PAD, inner, ub.FH - 2 * ub.PAD, 0, 0, 0, 0)], onPage=ub.paint_body(run))])
    story = [Cover(run), NextPageTemplate("body"), PageBreak(), mark(run, "saar", "Saar"), ub.Title("Saar"),
             Paragraph(escape(f"{meta['scope']} · {meta['period']['text']}"), ub.NOTE), *ub.flow(saar(data), "exact", inner)]
    for kind in data["types"]:
        counts = kind["total"]
        words = f"{people(counts['count'])} · {counts['dues_count']} par dues · {counts['advance_count']} ke paas advance · {counts['settled_count']} settled"
        story += [PageBreak(), mark(run, f"type-{kind['type']}", kind["label"]), ub.Title(kind["label"]), Paragraph(escape(words), ub.NOTE), Spacer(1, 3),
                  *segments(kind, ranged, inner), *ub.flow([b.table(f"{kind['label']} ka jod", type_columns(ranged, "principal_due" in counts), [total_row(kind["label"], counts, True)])], "exact", inner)]
    last = [b.table("Kul jod", type_columns(ranged, "principal_due" in total), [total_row("Kul jod", total, True)]), b.heading("Kya ginta hai"),
            b.note("Wahi jo us individual ki ledger ginti hai. Is book ka apna koi alag niyam nahi."),
            b.facts([("Bill bana:", ", ".join(data["basis"]["billed"])), ("Payment hua:", ", ".join(data["basis"]["paid"])),
                     ("Sirf jaankari:", " · ".join(data["basis"]["info"]))]),
            b.note("Ledger ke note: " + " · ".join(data["notes"])) if data["notes"] else None]
    story += [PageBreak(), mark(run, "end", "Kul jod aur kya ginta hai"), ub.Title("Kul jod aur kya ginta hai"), *ub.flow([x for x in last if x], "exact", inner)]
    doc.build(story, canvasmaker=ub.canvas_of(run))
    return out.getvalue(), run.total


# ── Excel ────────────────────────────────────────────────────────────────────

def xlsx_of(meta, data):
    """Three sheets: Saar, Individual-wise (one line per individual), Site-wise (one line per individual x site). Whole rupees are shown; the cell keeps the ledger's paise."""
    pen, ranged, total = Pen(), not data["period"]["whole"], data["summary"]
    early = ["Pehle ka baaki (− dues, + advance)"] if ranged else []

    def figures(sheet, at, row):
        for offset, key in enumerate([*(["before"] if ranged else []), "billed", "paid", "baaki"]):
            sheet.put(at + offset, row[key], "count")
        sheet.put(at + len(early) + 3, row["status"])
        for offset, value in enumerate((row.get("jama") or None, loan_of(row, "principal_due"), loan_of(row, "interest_due")), at + len(early) + 4):
            sheet.put(offset, value, "count")    # Phase 2.7c: sirf jaankari, after Status so the old columns keep their place

    sheet = pen.sheet("Saar")
    sheet.line([meta["title"]], pen.title)
    for name, text in (("Company", meta["company"]), ("Filter", meta["scope"]), ("Tareekh", meta["period"]["text"]), ("Bani", f"{meta['generated_at']} · {meta['generated_by']}"),
                       ("Reference", meta["ref"]), *(m.split(" = ") for m in MEANING), ("Rakam", "Poore rupaye")):
        sheet.put(0, name, bold=True)
        sheet.put(1, text)
        sheet.row += 1
    sheet.row += 1
    sheet.line(["Individual type", "Individuals", *early, "Bill bana", "Payment hua", "Dues (dena hai)", "Advance (lena hai)", "Dues wale", "Advance wale", "Settled",
                "Jama (wapas lena hai)", "Lender mool baaki", "Lender byaaj baaki"], pen.head)
    for label, row, bold in [*((kind["label"], kind["total"], False) for kind in data["types"]), ("Kul jod", total, True)]:
        sheet.put(0, label, bold=bold)
        for at, key in enumerate(["count", *(["before"] if ranged else []), "billed", "paid", "dues", "advance", "dues_count", "advance_count", "settled_count",
                                  "jama", "principal_due", "interest_due"], 1):
            sheet.put(at, row.get(key), "count", bold)
        sheet.row += 1
    if data["unread"]:
        sheet.row += 1
        sheet.line(["Ledger padhi nahi ja saki (is book me nahi):"], pen.bold)
        for row in data["unread"]:
            sheet.line([row["party_name"], row["reason"]])
    sheet.done()

    sheet = pen.sheet("Individual-wise")
    sheet.line(["Individual type", "Individual", "Phone", "Sites", *early, "Bill bana", "Payment hua", "Baaki", "Status", "Jama (wapas lena hai)", "Lender mool baaki", "Lender byaaj baaki"], pen.head)
    for kind in data["types"]:
        for party in kind["parties"]:
            sheet.line([kind["label"], party["name"], party["phone"]])
            sheet.row -= 1
            sheet.put(3, len(party["sites"]), "count")
            figures(sheet, 4, party)
            sheet.row += 1
    sheet.done(freeze=True)

    sheet = pen.sheet("Site-wise")
    sheet.line(["Individual type", "Individual", "Site", *early, "Bill bana", "Payment hua", "Baaki", "Status", "Jama (wapas lena hai)", "Lender mool baaki", "Lender byaaj baaki"], pen.head)
    for kind in data["types"]:
        for party in kind["parties"]:
            for site in party["sites"]:
                sheet.line([kind["label"], party["name"], site["site_name"]])
                sheet.row -= 1
                figures(sheet, 3, site)
                sheet.row += 1
    sheet.done(freeze=True)
    pen.book.close()
    return pen.out.getvalue()


# ── Jobs ─────────────────────────────────────────────────────────────────────

def now():
    return datetime.now(timezone.utc)


def aware(moment):
    return moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)


async def ready():
    global indexed
    if not indexed:
        await asyncio.gather(JOBS.create_index([("company_id", 1), ("user_id", 1), ("fmt", 1)], unique=True), JOBS.create_index("id"),
                             PARTS.create_index([("place", 1), ("index", 1)], unique=True))
        indexed = True


def place_of(job):
    return f"{job['user_id']}:{job['fmt']}"


async def put(job, data):
    batch, cuts = str(uuid.uuid4()), range(0, max(len(data), 1), SLICE)
    for index, at in enumerate(cuts):
        key = {"place": place_of(job), "index": index}
        await PARTS.replace_one(key, {**key, "job_id": job["id"], "company_id": job["company_id"], "batch": batch, "of": len(cuts), "data": data[at:at + SLICE], "written": now()}, upsert=True)


async def get(job):
    rows = await PARTS.find({"place": place_of(job), "job_id": job["id"], "company_id": job["company_id"]}, {"_id": 0, "data": 1, "batch": 1, "of": 1}).sort("index", 1).to_list(None)
    rows = [row for row in rows if row["batch"] == rows[0]["batch"]]
    if not rows or len(rows) != rows[0]["of"]:
        raise HTTPException(404, GONE)
    return b"".join(row["data"] for row in rows)


async def note(job, **changes):
    await JOBS.update_one({"id": job["id"]}, {"$set": {**changes, "updated": now()}})


def public(job):
    return {key: job.get(key) for key in ("id", "fmt", "status", "step", "error", "pages", "size", "name", "individuals")}


async def make(job, user, filters):
    fmt = job["fmt"]
    try:
        request_context.set({"path": "/api/dues-advance-book", "method": "GET", "company_id": job["company_id"], "read_revision": await revision(job["company_id"])})
        data, opts = await dues_book.book(user, **filters), await dues_book.options(user)
        company = await raw_db.companies.find_one({"id": job["company_id"]}, {"_id": 0, "name": 1, "address": 1}) or {}
        meta = meta_of(user, company, data, opts)
        await note(job, step="PDF book chhap rahi hai" if fmt == "pdf" else "Excel file likhi ja rahi hai", individuals=data["summary"]["count"])
        if fmt == "pdf":
            content, pages = await asyncio.to_thread(pdf_of, meta, data)
        else:
            content, pages = await asyncio.to_thread(xlsx_of, meta, data), None
        await put(job, content)
        firm = "".join(c if c.isalnum() else "-" for c in meta["company"]).strip("-") or "company"
        await note(job, status="done", step="", size=len(content), pages=pages, name=f"Dues-Advance-Book-{firm}-{data['as_of']}.{fmt}")
    except HTTPException as error:
        await note(job, status="failed", error=str(error.detail))
    except Exception:
        logger.exception("dues book file %s failed", job["id"])
        await note(job, status="failed", error="File nahi ban saki. Dobara koshish karein.")


async def start(user, fmt, filters):
    if fmt not in FILES:
        raise HTTPException(404, "Unknown file type")
    dues_book.check(**filters)
    await ready()
    mine = {"company_id": user["company_id"], "user_id": user["id"], "fmt": fmt}
    busy = await JOBS.count_documents({"company_id": user["company_id"], "status": "running", "updated": {"$gt": now() - STALE}, "$nor": [mine]})
    if busy >= AT_ONCE:
        raise HTTPException(429, "Is company ki kuch files pehle se ban rahi hain. Thodi der me dobara koshish karein.")
    job = {"id": str(uuid.uuid4()), **mine, "user_name": user.get("name") or "", "filters": filters, "status": "running", "step": "Ledger ke figures padhe ja rahe hain",
           "error": "", "pages": None, "size": 0, "name": "", "individuals": None, "created": now(), "updated": now()}
    await JOBS.replace_one(mine, dict(job), upsert=True)
    task = asyncio.create_task(make(job, user, filters))
    running.add(task)
    task.add_done_callback(running.discard)
    return public(job)


async def find(user, job_id):
    job = await JOBS.find_one({"id": job_id, "company_id": user["company_id"], "user_id": user["id"]}, {"_id": 0})
    if not job:
        raise HTTPException(404, GONE)
    if job["status"] == "running" and aware(job["updated"]) <= now() - STALE:
        job.update(status="failed", error="File banna beech me ruk gaya. Dobara banaiye.")
        await note(job, status="failed", error=job["error"])
    return job


async def file_of(user, job_id):
    job = await find(user, job_id)
    if job["status"] != "done":
        raise HTTPException(409, "Yeh file abhi taiyar nahi hai")
    return await get(job), FILES[job["fmt"]], job["name"]
