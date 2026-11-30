"""Universal Report for the app: the website's own book maker (/api/universal-report), passed through untouched.
A book is prepared first, then read chapter by chapter, exactly as on the website. The pages are already in the pipeline's block words."""
from fastapi import HTTPException

from . import kit
from .kit import F, b, cols

BASE = "/api/universal-report"
UNITS = [{"id": "auto", "name": "Auto"}, {"id": "cr", "name": "Cr"}, {"id": "lakh", "name": "Lakh"}, {"id": "exact", "name": "Exact"}]
POSITIONS = [{"id": "DUE", "name": "Due"}, {"id": "ADVANCE", "name": "Advance"}, {"id": "SETTLED", "name": "Settled"}]
# The pickers of the builder, and the global list each one is filled from (the website sends all names at once; the app reads them 50 at a time).
PICKERS = {"site_ids": "sites", "card_site_ids": "sites", "party_types": "party-types", "party_ids": "parties", "category_ids": "item-categories", "item_ids": "items"}
EMPTY = {"site_ids": [], "party_types": [], "party_ids": [], "category_ids": [], "item_ids": [], "positions": [], "due_above": None, "unpaid_days": None,
         "date_from": None, "date_to": None, "include_idle": False, "compare": "none", "compare_from": None, "compare_to": None, "unit": "auto", "sections": [],
         "order": [], "card_site_ids": []}


async def options(reader):
    """What the builder offers: books, chapters, comparison, units, the default period, the saved views and the kept monthly books."""
    data = await reader.send("GET", f"{BASE}/options")
    return {"company": data["company"], "books": data["books"], "chapters": data["chapters"], "compare": data["compare"], "units": UNITS, "positions": POSITIONS,
            "period": data["period"], "views": data["views"], "usual_order": data["usual_order"], "monthly": data["monthly"], "party_types": data["party_types"],
            "pickers": PICKERS, "empty_state": EMPTY}


async def estimate(reader, state):
    return await reader.send("POST", f"{BASE}/estimate", body=state)


async def start(reader, state):
    return await reader.send("POST", f"{BASE}/jobs", body=state)


async def book(reader, job_id):
    return await reader.send("GET", f"{BASE}/jobs/{job_id}")


async def outline(reader, job_id):
    return {"chapters": await reader.send("GET", f"{BASE}/jobs/{job_id}/outline")}


async def chapter(reader, job_id, key):
    return await reader.send("GET", f"{BASE}/jobs/{job_id}/sections/{key}")


async def page(reader, job_id, key, index):
    return await reader.send("GET", f"{BASE}/jobs/{job_id}/sections/{key}/page", {"index": index})


async def make_file(reader, job_id, fmt):
    return await reader.send("POST", f"{BASE}/jobs/{job_id}/files/{fmt}", body={})


async def file(reader, job_id, fmt):
    return await reader.file(f"{BASE}/jobs/{job_id}/files/{fmt}")


async def cover(ask):
    """The Universal Report's first page in the app: what can be prepared (books, chapters), the saved views and the kept monthly books."""
    if any(ask[f["key"]] not in (None, "", [], False, f["default"]) for f in ask.spec["filters"]):
        raise HTTPException(400, "Universal Report filters go with the book: send them to POST /universal/books, not here.")
    data = await options(ask.reader)
    title = {c["key"]: c["title"] for c in data["chapters"]}
    books = [{"book": k["title"], "chapters": len(k["sections"]), "names": ", ".join(title.get(key, key) for key in k["sections"]), "_book": k["key"], "_sections": k["sections"]}
             for k in data["books"]]
    views = [{"name": v["name"], "by": v.get("saved_by") or "", "saved": (v.get("saved_at") or "")[:10] or None, "_view": v["id"]} for v in data["views"]]
    kept = [{"month": k["month"], "period": k["period"], "prepared": k["prepared"], "_job": k["id"]} for k in data["monthly"]["books"]]
    ask.period = kit.period_words(data["period"]["from"], data["period"]["to"])
    return b.section("universal-report", "Universal Report", "Ek hi book me poori company. Pehle book banti hai, phir chapter-chapter padhi jaati hai.", [
        b.tiles([b.tile("Books", len(books), "count", "navy"), b.tile("Chapters", len(data["chapters"]), "count", "teal"),
                 b.tile("Saved views", len(views), "count", "purple"), b.tile("Monthly books kept", len(kept), "count", "gold")]),
        b.table("Books", cols(("book", "Book"), ("chapters", "Chapters", "count"), ("names", "Chapters in it")), books),
        b.table("Chapters", cols(("title", "Chapter"), ("about", "What it has"), ("pages_of", "One page per")), data["chapters"]),
        b.table("Saved views", cols(("name", "View"), ("by", "Saved by"), ("saved", "Saved on", "date")), views) if views else b.note("No saved views yet. Views are saved on the website."),
        b.table("Monthly books (kept)", cols(("month", "Month", "month"), ("period", "Period"), ("prepared", "Prepared")), kept) if kept else None,
        b.note("Book banane ke liye: POST /universal/books (filters = book ka state). Dekho 01-PIPELINE.md, 'Universal Report'.")])


SITES_ALL = "haan — saari sites ek saath"
REPORTS = [
    {"id": "universal-report", "group": "universal-report", "name": "Universal Report (paanchon books)", "website": "/universal-report", "rights": [], "boss": True, "read": cover,
     "door": "universal", "source": [f"{BASE}/options", f"{BASE}/estimate", f"{BASE}/jobs", f"{BASE}/jobs/{{id}}", f"{BASE}/jobs/{{id}}/outline", f"{BASE}/jobs/{{id}}/sections/{{key}}",
                                     f"{BASE}/jobs/{{id}}/sections/{{key}}/page", f"{BASE}/jobs/{{id}}/files/{{pdf|xlsx}}"],
     "filters": [F("site_ids", "Sites", "multi", "sites", web=SITES_ALL), F("party_types", "Individual types", "multi", "party-types", web="haan — saare types, ginti ke saath"),
                 F("party_ids", "Individuals", "multi", "parties", web="haan — saare individuals ek saath"),
                 F("category_ids", "Item categories", "multi", "item-categories", web="haan — saari categories"), F("item_ids", "Items", "multi", "items", web="haan — saare items"),
                 F("positions", "Due / Advance / Settled", "multi", choices=POSITIONS), F("due_above", "Due above (₹)", "number"), F("unpaid_days", "Not paid for N days", "number"),
                 F("date_from", "From", "date"), F("date_to", "To", "date"), F("include_idle", "Include sites with no activity", "flag"),
                 F("compare", "Comparison", "choice", choices=[{"id": "none", "name": "None"}, {"id": "month", "name": "one month earlier"}, {"id": "quarter", "name": "three months earlier"},
                                                              {"id": "year", "name": "one year earlier"}, {"id": "custom", "name": "chosen dates"}], default="none"),
                 F("compare_from", "Comparison From", "date"), F("compare_to", "Comparison To", "date"), F("unit", "Amount unit", "choice", choices=UNITS, default="auto"),
                 F("sections", "Chapters", "multi", about="Book ke chapters (`/universal/options` ke `books[].sections` / `chapters[].key`). Khaali = saare 14.", web="haan — saare 14 chapters"),
                 F("order", "Chapter order", "multi", about="Chapters ka apna kram. Khaali = company ka usual order.", web="haan — saare 14 chapters"),
                 F("card_site_ids", "Site cards (Current Status)", "multi", "sites", "Current Status chapter me kin sites ke card chhapen. Khaali = har site.", web=SITES_ALL)],
     "levels": ["Book", "Chapter", "Page (site / party / item / head / card)"],
     "meaning": "Ek hi book me poori company: 14 chapters, 5 tarah ki book (Whole-company, Finance, Site, Stock, Party). Website ka apna book-maker; pipeline use bina chhue paas karta hai.",
     "intent": "Mahine ya kisi bhi period ki poori report ek jagah padhna aur PDF / Excel bhejna.",
     "understand": "Yeh report `/reports/...` se nahi, `/universal/...` darwaze se chalti hai (`door: universal`): pehle book banti hai (POST), phir `status: done` hone par outline, chapter aur page padhe jaate hain. "
                   "Filters query me nahi, book ke `state` (JSON body) me jaate hain; `empty_state` se shuru karo. Har chapter / page pehle se pipeline ke block shabdon me hai. "
                   "Website par bane saved views `views[].state` ke saath aate hain: wahi state bhej kar book banao. App se view save / delete nahi hota. "
                   "Ek user ki 3 books rakhi jaati hain; chauthi banane par sabse purani hat jaati hai (website par bani book bhi). Ek company me ek samay par 2 books ban sakti hain.",
     "errors": "Book taiyaar nahi: 409 'The book is not ready yet'. Book hat chuki: 404 'This book is no longer kept. Prepare it again.' Do books pehle se ban rahi hain: 429. "
               "Galat filter: 400 website ke apne shabdon me. `job.status = failed` ho to `job.error` dikhao. Report check: books, chapters, saved views aur monthly books ki ginti = website."},
]


async def check(run, reader):
    section, c = await run("universal-report", {}), kit.checked
    site = await reader.send("GET", f"{BASE}/options")
    tables = {x["title"]: x for x in section["blocks"] if x["type"] == "table"}
    return [c("Books: pipeline = website", len(tables["Books"]["rows"]), len(site["books"])), c("Chapters: pipeline = website", len(tables["Chapters"]["rows"]), len(site["chapters"])),
            c("Chapters of every book added: pipeline = website", sum(r["chapters"] for r in tables["Books"]["rows"]), sum(len(k["sections"]) for k in site["books"])),
            c("Saved views: pipeline = website", len(tables["Saved views"]["rows"]) if "Saved views" in tables else 0, len(site["views"])),
            c("Monthly books kept: pipeline = website", len(tables["Monthly books (kept)"]["rows"]) if "Monthly books (kept)" in tables else 0, len(site["monthly"]["books"]))]


CHECKS = {"universal-report": check}
