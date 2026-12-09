"""T3 + T4 Tally register: each voucher that goes into a file is written down, so no entry ever goes to Tally twice.
A download is a numbered batch (only entries never sent, plus the corrections the CA asked for); the same batch always gives the
same file; one batch is open at a time; the CA confirms the import with Tally's own Created / Errors count, or cancels the batch.
T4: an entry changed / cancelled / taken out of Audit after it went to Tally comes in the Sudhaar list. The CA picks
'Ulta + naya voucher' (an exact opposite voucher with a new GUID, and the entry as it is now with a new GUID) or
'Maine Tally me khud theek kiya'. A voucher in Tally is never altered or deleted from here."""
import hashlib
import io
import uuid
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone

from bson import Binary
from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from deps import db, create_audit_log
from supplier_settlement import money

LIVE = ("in_file", "in_tally")
COUNTED = ("in_file", "in_tally", "reversed")
REVERSE = {"Payment": "Receipt", "Receipt": "Payment", "Purchase": "Journal", "Sales": "Journal", "Journal": "Journal", "Contra": "Contra"}
WHY = {"badli": "Bhejne ke baad badli", "skip": "Bhejne ke baad badli: ab file me nahi ja sakti", "cancel": "Bhejne ke baad cancel hui / is period me nahi",
       "hatayi": "In Audit se hatayi",
       "door": "Is period me nahi mili; pakka cancel nahi (bahut door ki tareekh?) — Tally se milaan karein"}
MAX_ZIP = 8 * 1024 * 1024
# A batch is written in steps; each step is finished (or undone) on the next look, so no half batch ever stays (review R-BUG-130):
# preparing -> open (register rows first, then visible) | open -> confirming -> imported | open -> cancelling -> cancelled.
HALF = ("preparing", "confirming", "cancelling")
STALE_S = 120


def now():
    return datetime.now(timezone.utc).isoformat()


async def ensure_indexes():
    """At server start (not on a request)."""
    await db.ca_tally_register.create_index([("company_id", 1), ("voucher_id", 1)], unique=True, name="tally_register_voucher")
    await db.ca_tally_register.create_index([("company_id", 1), ("batch_id", 1)], name="tally_register_batch")
    await db.ca_tally_register.create_index([("company_id", 1), ("entry_key", 1)], name="tally_register_entry")
    await db.ca_tally_register.create_index([("company_id", 1), ("reversal_batch", 1)], name="tally_register_reversal_batch")
    await db.ca_tally_register.create_index([("company_id", 1), ("batches", 1)], name="tally_register_batches")
    await db.ca_tally_register.create_index([("company_id", 1), ("kind", 1), ("date", 1)], name="tally_register_period")
    await db.ca_tally_register.create_index([("company_id", 1), ("kind", 1), ("state", 1), ("resolution", 1), ("date", 1)], name="tally_register_queued")
    await db.ca_tally_batches.create_index([("company_id", 1), ("number", 1)], unique=True, name="tally_batch_number")
    await db.ca_tally_batches.create_index([("company_id", 1)], unique=True, name="tally_one_open_batch", partialFilterExpression={"state": "open"})
    await db.ca_tally_batches.create_index([("company_id", 1), ("state", 1)], name="tally_batch_state")


async def heal(cid):
    """Finishes a batch step that stopped half way (server stop / lost answer): a half-made batch is undone (its entries are
    'Nahi bheji' again), a decided import / cancel is completed. Safe to run any number of times."""
    async for b in db.ca_tally_batches.find({"company_id": cid, "state": {"$in": list(HALF)}}, {"_id": 0, "file": 0}):
        if b["state"] == "confirming":
            await _finish_confirm(cid, b)
        elif b["state"] == "cancelling":
            await _finish_cancel(cid, b, b.get("cancelled_by") or "system (adhoora batch)")
        elif (datetime.now(timezone.utc) - datetime.fromisoformat(b["created_at"])).total_seconds() > STALE_S:
            await _discard(cid, b)


async def _finish_cancel(cid, b, by):
    at = now()
    freed = await release(cid, b["id"], at)
    await db.ca_tally_batches.update_one({"company_id": cid, "id": b["id"], "state": {"$in": ["preparing", "cancelling"]}},
                                         {"$set": {"state": "cancelled", "cancelled_at": b.get("cancelled_at") or at, "cancelled_by": by}})
    return freed


async def _discard(cid, b):
    """Pocket 10: a batch that never opened (creation failed / stopped) gives back its number and never shows in history."""
    await release(cid, b["id"], now())
    await db.ca_tally_batches.update_one({"company_id": cid, "id": b["id"], "state": "preparing"},
                                         {"$set": {"state": "failed", "number": f"failed-{b['number']}-{b['id'][:8]}", "failed_number": b["number"], "failed_at": now()}})


async def _finish_confirm(cid, b):
    at = b.get("imported_at") or now()
    await db.ca_tally_register.update_many({"company_id": cid, "batch_id": b["id"], "state": "in_file"}, {"$set": {"state": "in_tally", "updated_at": at}})
    await db.ca_tally_register.update_many({"company_id": cid, "reversal_batch": b["id"], "state": "in_tally"},
                                           {"$set": {"state": "reversed", "resolution": "reversed", "updated_at": at}})
    for row in b.get("new_ledgers") or []:   # made in Tally now: never made again (also added to the CA's uploaded Tally list)
        await db.ca_tally_ledgers.update_one({"company_id": cid, "key": row["key"]}, {"$set": {"id": f"{cid}:{row['key']}", "decision": "tally", "updated_at": at}}, upsert=True)
        await db.ca_tally_lists.update_one({"company_id": cid, "ledgers.name": {"$ne": row["name"]}},
                                           {"$push": {"ledgers": {"name": row["name"], "parent": row["group"], "added_by_batch": b["number"]}}})
    await db.ca_tally_batches.update_one({"company_id": cid, "id": b["id"], "state": "confirming"}, {"$set": {"state": "imported"}})


def fingerprint(v):
    from .tally import paise
    raw = "|".join([v["type"], v["date"], *sorted(f"{key}:{paise(value)}" for key, value in v["pairs"])])
    return hashlib.sha256(raw.encode()).hexdigest()[:24]


def shape(kind, day, entries):
    from .tally import paise
    return kind, day, sorted((str(name).strip().lower(), paise(value)) for name, value in entries)


def same(maker, top, v):
    """Pocket 8: the voucher in Tally is this entry as it is now: same type, date, Tally ledger names and amounts as were sent
    (a ledger renamed or mapped again, a deduction split, a deposit switch: all count as a change)."""
    return shape(top["type"], top["date"], top["sent"]["entries"]) == shape(v["type"], v["date"], now_of(maker, v)["entries"])


def summary(b):
    return {k: b.get(k) for k in ("id", "number", "state", "created_at", "by", "date_from", "date_to", "vouchers", "masters", "reversals", "debit", "credit", "file_name",
                                  "imported_at", "imported_by", "tally_created", "tally_altered", "tally_errors", "cancelled_at", "cancelled_by", "attempts")}


def limits(user):
    """The dates and sites a batch must lie inside for this person: a CA's shared period / sites; a normal person's own sites."""
    from transaction_queries import site_scope as sites_of
    from .lens import of_any
    shared = of_any(user)
    if shared:
        return shared["date_from"] or "", shared["date_to"] or "", shared["site_ids"] or None
    return "", "9999-12-31", sites_of(user, None).get("site_id", {}).get("$in")


def fits(b, bounds):
    start, end, sites = bounds
    return bool(b) and b["date_from"] >= start and b["date_to"] <= end and (not sites or (bool(b.get("site_ids")) and set(b["site_ids"]) <= set(sites)))


async def batch_for(user, batch_id, state=None):
    """A batch of this company that lies inside what this person may see (else: not found)."""
    b = await db.ca_tally_batches.find_one({"company_id": user["company_id"], "id": batch_id, **({"state": state} if state else {})}, {"_id": 0})
    return b if fits(b, limits(user)) else None


def inside(maker, d):
    """Pocket 9: a sent voucher is seen and decided only inside this view (period + sites) and this person's share."""
    start, end, allowed = limits(maker.user)
    sites = maker.book.sites
    return (max(start, maker.start) <= d["date"] <= min(end, maker.end) and (not sites or d.get("site_id") in sites)
            and (not allowed or d.get("site_id") in allowed))


def site_scope(maker):
    sites = maker.book.sites
    return {"site_id": {"$in": sites}} if sites else {}


async def entry_docs(maker):
    """Register rows of the entries of this view: those whose voucher is here now, and those sent with a date in this period."""
    keys = [v["id"] for v in maker.vouchers]
    here = {"date": {"$gte": maker.start, "$lte": maker.end}, **site_scope(maker)}
    found = defaultdict(list)
    async for d in db.ca_tally_register.find({"company_id": maker.cid, "kind": "entry", "$or": [{"entry_key": {"$in": keys}}, here]}, {"_id": 0}):
        found[d["entry_key"]].append(d)
    return found


def latest(docs):
    live = [d for d in docs if d["state"] in LIVE]
    return max(live, key=lambda d: d["rev"]) if live else None


def now_of(maker, v):
    return v and {"date": v["date"], "amount": v["amount"], "entries": [[maker.ledgers[key]["name"], float(value)] for key, value in v["pairs"]]}


async def mark(maker):
    """Each voucher gets its register state and the GUID it would go with; returns the strip counts, the open batch and the Sudhaar list."""
    await heal(maker.cid)
    found = await entry_docs(maker)
    current = {v["id"]: v for v in maker.vouchers}
    for v in maker.vouchers:
        docs, top = found.get(v["id"], []), latest(found.get(v["id"], []))
        if not top:
            rev = max((d["rev"] for d in docs if d["state"] in COUNTED), default=0) + 1
            v["tally_state"], v["guid"], v["rev"] = "new", v["id"] if rev == 1 else f"{v['id']}-v{rev}", rev
        elif top["state"] == "in_file":
            v["tally_state"] = "in_file"
        elif top.get("resolution") == "reverse":
            v["tally_state"], v["guid"], v["rev"] = "queued", f"{v['id']}-v{top['rev'] + 1}", top["rev"] + 1
        else:
            v["tally_state"] = "in_tally" if same(maker, top, v) else "changed"
    from . import tally_daybook as td
    maybe, daybook = await td.match(maker, fingerprint)   # T5: looks like a voucher already in Tally -> out of the file until the CA says
    fixes = []
    for key, docs in found.items():
        top = latest(docs)
        if not top or top["state"] != "in_tally" or not inside(maker, top):
            continue
        v, why = current.get(key), why_of(maker, current, key, top)
        if why:
            sent = top["sent"]
            if why == "queued":
                maker.extra_types.add(REVERSE[top["type"]])
            fixes.append({"voucher_id": top["voucher_id"], "entry_key": key, "why": why, "why_text": WHY.get(why, "Agle batch me ulta + naya jaayega"),
                          "section": section_label(top), "date": top["date"], "number": sent.get("number") or "", "party": sent.get("party") or "",
                          "batch_no": top["batch_no"], "sent": {"date": top["date"], "amount": top["amount"], "entries": sent["entries"]}, "now": now_of(maker, v),
                          "reason": maker.skip_reason.get(key, ""), "in_open_batch": bool(top.get("reversal_batch"))})
    fixes.sort(key=lambda x: (x["why"] == "queued", x["date"], x["number"]))
    await keep_drift(maker.cid, found, {f["voucher_id"]: f["why"] for f in fixes if f["why"] != "queued"})
    queued = await queued_docs(maker)
    flipping = {d["entry_key"] for d in queued}
    for v in maker.vouchers:   # pocket 9: a replacement goes only in the same batch as the ulta of its old voucher
        if v["tally_state"] == "queued" and v["id"] not in flipping:
            v["tally_state"] = "waiting"
    count = lambda s: sum(v["tally_state"] == s for v in maker.vouchers)  # noqa: E731
    checks = preflight(maker, [v for v in maker.vouchers if v["tally_state"] in ("new", "queued")], queued)
    bounds = limits(maker.user)   # a CA with a shared period / site sees only the batches inside it
    open_batch = await db.ca_tally_batches.find_one({"company_id": maker.cid, "state": "open"}, {"_id": 0, "file": 0})
    other_open = bool(open_batch) and not fits(open_batch, bounds)
    open_batch = None if other_open else open_batch
    recent = (await history(maker.user, 1, ""))["rows"]
    return {"new": count("new"), "in_file": count("in_file"), "in_tally": count("in_tally"), "waiting": count("waiting"), "changed": sum(f["why"] != "queued" for f in fixes),
            "queued": sum(f["why"] == "queued" for f in fixes), "corrections": fixes[:300],
            "maybe_dup": count("maybe_dup"), "maybe": maybe, "daybook": daybook, "preflight": checks,
            "open_batch": summary(open_batch) if open_batch else None, "other_open": other_open, "batches": [summary(b) for b in recent]}


def why_of(maker, current, key, top):
    """Where a sent voucher stands against today's data: None = same as in Tally, else queued / badli / skip / hatayi / cancel."""
    v, outcome = current.get(key), maker.outcome.get(key)
    if top.get("resolution") == "reverse":
        return "queued"
    if v:
        return None if same(maker, top, v) else "badli"
    if outcome in ("by_hand", "before_start") or top["fingerprint"] == "gone":
        return None   # the CA enters this section by hand now / already settled by hand
    return "skip" if outcome == "skipped" else "hatayi" if key in maker.not_audit else "cancel"


async def keep_drift(cid, found, drift):
    """Pocket 8: a sent voucher that changed / was cancelled says so in batch history too (written only when it differs)."""
    for docs in found.values():
        top = latest(docs)
        if top and top["state"] == "in_tally" and top.get("drift") != drift.get(top["voucher_id"]):
            await db.ca_tally_register.update_one({"company_id": cid, "voucher_id": top["voucher_id"], "state": "in_tally"},
                                                  {"$set": {"drift": drift.get(top["voucher_id"])}})


def bounds_query(user):
    """fits() as a Mongo query, so history pages are counted and cut in the database (pocket 10)."""
    start, end, sites = limits(user)
    q = {"date_from": {"$gte": start}, "date_to": {"$lte": end}}
    if sites:
        q.update({"site_ids.0": {"$exists": True}, "site_ids": {"$not": {"$elemMatch": {"$nin": list(sites)}}}})
    return q


async def history(user, page=1, q="", per=10):
    """Pocket 10: every batch of this company inside what this person may see, newest first, a page at a time; search by number or name."""
    import re
    query = {"company_id": user["company_id"], "state": {"$nin": ["preparing", "failed"]}, **bounds_query(user)}
    q = (q or "").strip()[:40]
    if q:
        query["$or"] = [{"number": int(q)}] if q.isdigit() else [{"by": {"$regex": re.escape(q), "$options": "i"}}, {"file_name": {"$regex": re.escape(q), "$options": "i"}}]
    total = await db.ca_tally_batches.count_documents(query)
    page = max(1, min(int(page or 1), max(1, -(-total // per))))
    rows = await db.ca_tally_batches.find(query, {"_id": 0, "file": 0}).sort("number", -1).skip((page - 1) * per).limit(per).to_list(per)
    return {"rows": [summary(b) for b in rows], "total": total, "page": page, "pages": max(1, -(-total // per)), "q": q}


def reversal_of(maker, d):
    """The exact opposite of what was sent: every line's debit / credit turned over, a new GUID, on the date of the sent voucher."""
    from .tally import text, voucher_xml
    sent, kind = d["sent"], REVERSE[d["type"]]
    number = text(f"{sent.get('number') or ''}/ULTA".lstrip("/"), 40)
    words = text(f"ULTA (reversal) of SitePe voucher {sent.get('number') or ''} dt {d['date']} · {sent.get('narration') or ''}", 240)
    entries = [(name, -value) for name, value in sent["entries"]]
    guid = f"{d['voucher_id']}-ulta"
    return guid, kind, entries, voucher_xml(guid, maker.vtype(kind), d["date"], number, sent.get("reference") or "", sent.get("party"), words, entries)


def read_me(maker, firm, number, vouchers, masters, reversals):
    from .tally import paise
    debit = sum(paise(x) for v in vouchers for _, x in v["pairs"] if x > 0) / 100
    fix = [f"Sudhaar: {reversals} ulta voucher (pehle bheje voucher ka bilkul ulta, nayi GUID ke saath). Tally me pehle wala voucher badla ya mita nahi jaata.", ""] if reversals else []
    return "\r\n".join([
        "PEHLE YE PADHIYE",
        "1. Backup lein: Tally company ka backup lijiye, ya pehle copy company me import kijiye.",
        "2. Tally me Import > Configuration me \"Overwrite voucher when a voucher with same GUID exists = Yes\" rakhein.",
        "   (Galti se yahi file dobara import ho jaaye to voucher do baar nahi banega.)",
        "3. Pehle Masters, phir Vouchers: TallyPrime Alt+O (Import) > Masters > 1_Tally_Masters.xml, phir Alt+O > Transactions > 2_Tally_Vouchers.xml.",
        "   (Tally ERP 9: Gateway of Tally > Import of Data > Masters, phir Vouchers.)",
        f"4. App me import pakka karein: Tally jo 'Created' aur 'Errors' dikhaye, SitePe me Batch No. {number} par 'Tally me import ho gaya' dabakar wahi number likhiye.",
        "   Import nahi kiya to SitePe me 'Batch radd karo' dabaiye; ye entries agle batch me aayengi.", "",
        f"SitePe se Tally · {firm} · Batch No. {number}", f"Entries ki tareekh: {maker.start} se {maker.end}",
        f"Is file me {len(vouchers) + reversals} voucher ({len(vouchers)} entry, debit {debit:.2f} = credit {debit:.2f}) aur {masters} naya ledger hai.", "", *fix,
        "Ye batch dobara download karne par bilkul yahi file milegi. Is batch ki entry kisi naye batch me nahi aayegi."])


async def queued_docs(maker):
    """Corrections asked for (ulta + naya) that go in the next batch: only those of this view's period and sites, inside what this person
    may see (pocket 9: an April batch never carries a March ulta, owner's or CA's)."""
    start, end, allowed = limits(maker.user)
    sites = maker.book.sites or allowed   # the sites picked for this view (always inside the allowed ones), else all allowed
    return await db.ca_tally_register.find({"company_id": maker.cid, "kind": "entry", "state": "in_tally", "resolution": "reverse", "reversal_batch": None,
                                            "date": {"$gte": max(start, maker.start), "$lte": min(end, maker.end)}, **({"site_id": {"$in": sites}} if sites else {})},
                                           {"_id": 0}).to_list(None)


def preflight(maker, fresh, queued):
    """T6: every voucher of the next file checked once more; any fault stops the file with the reason."""
    from .tally import paise
    out, books = [], maker.settings["books_from"]
    if any(sum(paise(x) for _, x in v["pairs"]) for v in fresh):
        out.append("Kisi voucher me debit aur credit barabar nahi")
    early = [v["number"] or v["date"] for v in fresh if books and v["date"] < books] + [d["sent"].get("number") or d["date"] for d in queued if books and d["date"] < books]
    if early:
        out.append(f"{len(early)} voucher Tally ki Books beginning ({books}) se pehle ke hain: " + ", ".join(early[:5]))
    numbers = Counter((maker.vtype(v["type"]), v["number"]) for v in fresh if v["number"])
    numbers.update((maker.vtype(REVERSE[d["type"]]), f"{d['sent'].get('number') or ''}/ULTA".lstrip("/")[:40]) for d in queued)
    twice = sorted(f"{kind} {n}" for (kind, n), c in numbers.items() if c > 1)
    if twice:
        out.append(f"{len(twice)} voucher number file me do baar hain: " + ", ".join(twice[:5]) + ". SitePe me number theek kijiye.")
    return out


def sent_of(maker, v):
    """What goes to Tally for this voucher, by its Tally names (kept on the register row: an ulta voucher reverses exactly this)."""
    return {"type": maker.vtype(v["type"]), "number": v["number"], "reference": v["reference"], "narration": v["narration"],
            "party": maker.ledgers[v["party"]]["name"] if v["party"] else None, "entries": [[maker.ledgers[key]["name"], float(value)] for key, value in v["pairs"]]}


def send_of(row):
    """Pocket 3 (plan 10 Dec): what this batch carried, kept per batch, so a later resend never changes an old batch's details."""
    return {"batch_id": row["batch_id"], "batch_no": row["batch_no"], "date": row["date"], "amount": row["amount"], "type": row["type"], "sent": row["sent"],
            "section": row.get("section"), "title": row.get("title")}


def entry_row(maker, v, batch, now_at):
    from .tally import TITLES
    return {"company_id": maker.cid, "voucher_id": v["guid"], "entry_key": v["id"], "kind": "entry", "rev": v["rev"], "head": v["head"], "title": TITLES[v["head"]],
            "entry_id": v["entry_id"], "date": v["date"], "site_id": v.get("site_id"), "type": v["type"], "amount": v["amount"], "fingerprint": fingerprint(v),
            "section": v.get("section"), "state": "in_file", "batch_id": batch["id"], "batch_no": batch["number"], "resolution": None, "reversal_batch": None,
            "sent": sent_of(maker, v), "updated_at": now_at}


async def create(maker, actor, backup_ok=False):
    """A new numbered batch: the entries never sent, and the corrections asked for (refused while another batch is open)."""
    cid = maker.cid
    if not backup_ok:
        raise HTTPException(400, "Pehle tick kijiye: 'Maine Tally ka backup le liya hai / pehle copy company me try karunga'")
    await heal(cid)
    if await db.ca_tally_batches.find_one({"company_id": cid, "state": {"$in": ["open", *HALF]}}, {"_id": 0, "number": 1}):
        raise HTTPException(409, "Ek batch pehle se khula hai: pehle 'Tally me import ho gaya' ya 'Batch radd karo' kijiye")
    await mark(maker)
    queued = await queued_docs(maker)
    maker.extra_types.update(REVERSE[d["type"]] for d in queued)
    fresh = [v for v in maker.vouchers if v["tally_state"] in ("new", "queued")]
    blocked = maker.gate() + maker.problems() + preflight(maker, fresh, queued)
    if blocked:
        raise HTTPException(409, blocked[0])
    if not fresh and not queued:
        raise HTTPException(409, "Is period me Tally ke liye koi nayi entry ya sudhaar nahi (sab pehle bheji ja chuki hain ya faisle me hain)")
    used = {key for v in fresh for key, _ in v["pairs"]}
    new_ledgers = sorted(k for k in used if maker.ledgers[k]["state"] == "new")
    last = await db.ca_tally_batches.find_one({"company_id": cid, "number": {"$type": "number"}}, {"_id": 0, "number": 1}, sort=[("number", -1)])
    number = (last or {}).get("number", 0) + 1
    firm = (await db.companies.find_one({"id": cid}, {"_id": 0, "name": 1}) or {}).get("name") or ""
    flips = [(d, *reversal_of(maker, d)) for d in queued]
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as box:
        box.writestr("0_Read_me_first.txt", read_me(maker, firm, number, fresh, len(new_ledgers), len(flips)))
        box.writestr("1_Tally_Masters.xml", maker.masters_xml(set(new_ledgers)))
        box.writestr("2_Tally_Vouchers.xml", maker.vouchers_xml(fresh, "".join(x[4] for x in flips)))
    blob = out.getvalue()
    if len(blob) > MAX_ZIP:
        raise HTTPException(413, "Ye batch bahut bada hai: chhota period chuniye")
    from .tally import paise
    debit = money((sum(paise(x) for v in fresh for _, x in v["pairs"] if x > 0) + sum(paise(x) for f in flips for _, x in f[3] if x > 0)) / 100)
    at = now()
    batch = {"id": str(uuid.uuid4()), "company_id": cid, "number": number, "state": "preparing", "created_at": at, "by": actor["name"], "by_id": actor["id"],
             "date_from": maker.start, "date_to": maker.end, "site_ids": maker.book.sites or [], "vouchers": len(fresh) + len(flips), "reversals": len(flips),
             "masters": len(new_ledgers), "backup_ok_by": actor["name"], "new_ledgers": [{"key": k, "name": maker.ledgers[k]["name"], "group": maker.ledgers[k]["group"]} for k in new_ledgers],
             "debit": debit, "credit": debit, "file_name": f"SitePe_Tally_Batch_{number:04d}.zip", "file": Binary(blob), "attempts": []}
    rows = [entry_row(maker, v, batch, at) for v in fresh]
    rows += [{"company_id": cid, "voucher_id": guid, "entry_key": d["entry_key"], "kind": "reversal", "rev": d["rev"], "of": d["voucher_id"], "head": d["head"],
              "title": d.get("title"), "entry_id": d["entry_id"], "date": d["date"], "site_id": d.get("site_id"), "type": kind, "amount": d["amount"], "fingerprint": "",
              "state": "in_file", "batch_id": batch["id"], "batch_no": number, "section": d.get("section"),
              "sent": {"type": maker.vtype(kind), "number": f"{d['sent'].get('number') or ''}/ULTA".lstrip("/")[:40], "party": d["sent"].get("party"),
                       "reference": d["sent"].get("reference") or "", "entries": [[n, float(x)] for n, x in entries]},
              "updated_at": at} for d, guid, kind, entries, _ in flips]
    try:
        await db.ca_tally_batches.insert_one(dict(batch))
    except DuplicateKeyError:
        raise HTTPException(409, "Abhi kisi aur ne batch banaya: page refresh kijiye") from None
    try:
        for row in rows:   # a voucher id already live in the register can never be written again
            await db.ca_tally_register.update_one({"company_id": cid, "voucher_id": row["voucher_id"], "state": {"$nin": list(COUNTED)}},
                                                  {"$set": row, "$addToSet": {"batches": batch["id"]}, "$push": {"sends": send_of(row)}}, upsert=True)   # H2: every batch it was in
        if flips:
            await db.ca_tally_register.update_many({"company_id": cid, "voucher_id": {"$in": [d["voucher_id"] for d, *_ in flips]}, "reversal_batch": None},
                                                   {"$set": {"reversal_batch": batch["id"]}})
        # Only now, with every register row written, the batch can be seen, downloaded and confirmed.
        shown = await db.ca_tally_batches.update_one({"company_id": cid, "id": batch["id"], "state": "preparing"}, {"$set": {"state": "open"}})
        if not shown.modified_count:
            raise DuplicateKeyError("batch no longer preparing")
    except DuplicateKeyError:
        await _discard(cid, batch)
        raise HTTPException(409, "Ek entry pehle hi bheji ja chuki hai ya abhi kisi aur ne batch banaya: page refresh karke dobara kijiye") from None
    except BaseException:
        await _discard(cid, batch)   # any stop half way: undone at once (and by heal() if this process itself stopped); the number is free again
        raise
    batch["state"] = "open"
    await create_audit_log(cid, "audit_book", "tally_batch", "create", actor["id"], actor["name"],
                           after_data={k: batch[k] for k in ("number", "vouchers", "reversals", "masters", "date_from", "date_to")})
    return summary(batch)


async def release(cid, batch_id, at):
    freed = await db.ca_tally_register.update_many({"company_id": cid, "batch_id": batch_id, "state": "in_file"}, {"$set": {"state": "released", "updated_at": at}})
    await db.ca_tally_register.update_many({"company_id": cid, "reversal_batch": batch_id}, {"$set": {"reversal_batch": None, "updated_at": at}})
    return freed.modified_count


async def file_of(user, batch_id, backup_ok=False):
    if not backup_ok:
        raise HTTPException(400, "Pehle tick kijiye: 'Maine Tally ka backup le liya hai / pehle copy company me try karunga'")
    await heal(user["company_id"])
    b = await batch_for(user, batch_id)
    if not b or b["state"] not in ("open", "imported"):
        raise HTTPException(404, "Ye batch nahi mila ya radd ho chuka hai")
    return bytes(b["file"]), b["file_name"]


async def confirm(actor, batch_id, created, errors, altered=0):
    """Tally's Created / Altered / Errors for the vouchers file. Created + Altered equal to the batch and no error = its entries are in Tally
    (Altered: a re-import after a part import, 'overwrite same GUID' on); else the batch stays open with the difference."""
    cid = actor["company_id"]
    await heal(cid)
    b = await batch_for(actor, batch_id, "open")
    if not b:
        raise HTTPException(409, "Sirf khula batch pakka hota hai")
    attempt = {"at": now(), "by": actor["name"], "created": created, "altered": altered, "errors": errors}
    if created + altered != b["vouchers"] or errors:
        await db.ca_tally_batches.update_one({"id": batch_id}, {"$push": {"attempts": attempt}})
        await create_audit_log(cid, "audit_book", "tally_batch", "confirm_mismatch", actor["id"], actor["name"], after_data={"number": b["number"], **attempt})
        return {"ok": False, "message": f"Batch me {b['vouchers']} voucher hain; Tally ne Created {created}, Altered {altered}, Errors {errors} bataya. Batch khula hai: Tally ka import report dekhiye, "
                                         "ya import nahi hua to 'Batch radd karo'.", "batch": summary({**b, "attempts": b["attempts"] + [attempt]})}
    decided = {"state": "confirming", "imported_at": attempt["at"], "imported_by": actor["name"], "tally_created": created, "tally_altered": altered, "tally_errors": errors}
    done = await db.ca_tally_batches.update_one({"company_id": cid, "id": batch_id, "state": "open"}, {"$set": decided})
    if not done.modified_count:
        raise HTTPException(409, "Ye batch abhi badla gaya: page refresh kijiye")
    await _finish_confirm(cid, {**b, **decided})   # if this stops half way, heal() finishes it on the next look
    await create_audit_log(cid, "audit_book", "tally_batch", "imported", actor["id"], actor["name"], after_data={"number": b["number"], **attempt})
    return {"ok": True, "message": f"Batch No. {b['number']}: {created + altered} voucher Tally me gaye", "batch": summary({**b, "state": "imported"})}


async def cancel(actor, batch_id):
    cid = actor["company_id"]
    await heal(cid)
    b = await batch_for(actor, batch_id, "open")
    if not b:
        raise HTTPException(409, "Sirf khula batch radd hota hai")
    at = now()
    decided = {"state": "cancelling", "cancelled_at": at, "cancelled_by": actor["name"]}
    done = await db.ca_tally_batches.update_one({"company_id": cid, "id": batch_id, "state": "open"}, {"$set": decided})
    if not done.modified_count:
        raise HTTPException(409, "Ye batch abhi badla gaya: page refresh kijiye")
    freed = await _finish_cancel(cid, {**b, **decided}, actor["name"])   # if this stops half way, heal() finishes it
    await create_audit_log(cid, "audit_book", "tally_batch", "cancel", actor["id"], actor["name"], after_data={"number": b["number"], "entries_freed": freed})
    return {"message": f"Batch No. {b['number']} radd hua: {freed} voucher phir se 'Nahi bheji'"}


async def correct(maker, voucher_id, action, actor):
    """T4: the CA's choice for one Sudhaar item: reverse (ulta + naya in the next batch), manual (fixed in Tally by hand), undo (take back a reverse)."""
    cid = maker.cid
    d = await db.ca_tally_register.find_one({"company_id": cid, "voucher_id": voucher_id, "kind": "entry", "state": "in_tally"}, {"_id": 0})
    if not d or not inside(maker, d):   # pocket 9: only a sent voucher of the period and sites this person is looking at
        raise HTTPException(404, "Ye sudhaar nahi mila: page refresh kijiye")
    if d.get("reversal_batch"):
        raise HTTPException(409, "Iska ulta voucher khule batch me hai: pehle batch pakka ya radd kijiye")
    at, current = now(), next((v for v in maker.vouchers if v["id"] == d["entry_key"]), None)
    if action == "reverse":
        change = {"resolution": "reverse", "resolution_at": at, "resolution_by": actor["name"]}
    elif action == "manual":   # pocket 8: what is in Tally now is the entry as it is today, so a later ulta reverses the right lines
        change = {"resolution": "manual", "fingerprint": fingerprint(current) if current else "gone", "resolution_at": at, "resolution_by": actor["name"],
                  "manual_from": d["fingerprint"], "manual_sent_before": d["sent"], "drift": None}
        if current:
            change.update({"type": current["type"], "date": current["date"], "amount": current["amount"], "site_id": current.get("site_id"), "sent": sent_of(maker, current)})
    elif d.get("resolution") == "reverse":
        change = {"resolution": None, "resolution_at": at, "resolution_by": actor["name"]}
    else:
        raise HTTPException(409, "Wapas lene ko kuch nahi")
    await db.ca_tally_register.update_one({"company_id": cid, "voucher_id": voucher_id, "state": "in_tally", "reversal_batch": None}, {"$set": {**change, "updated_at": at}})
    await create_audit_log(cid, "audit_book", "tally_correction", action, actor["id"], actor["name"],
                           before_data={"voucher_id": voucher_id, "resolution": d.get("resolution")}, after_data={"voucher_id": voucher_id, "resolution": change["resolution"]})
    words = {"reverse": "Agle batch me ulta voucher + naya voucher jaayega", "manual": "Theek: Tally me khud theek kiya, aage nahi dikhega", "undo": "Wapas liya"}
    return {"message": words[action]}


LEGACY = "Purana batch — bheja tab ki details save nahi thi"
ENTRY_COLS = [("date", "Tareekh (bheja tab)"), ("section", "Section"), ("number", "Number (bheja tab)"), ("party", "Party (bheja tab)"), ("amount", "Rakam (bheja tab)"),
              ("voucher_id", "Voucher ID"), ("type", "Voucher type"), ("today", "Aaj ki haalat")]


def section_label(row):
    """Pocket 10: a tax voucher shows under its Tally section 'TDS / Tax jama aur refund', the rest under their Book heading."""
    from .tally_settings import LABELS
    return LABELS["tax_paid"] if row.get("section") == "tax_paid" else row.get("title") or row["head"]


def standing(row, newest, why=None, now=None):
    """H2: where one voucher of a batch stands today (pocket 3: `why` is worked out from today's data, never a stored flag)."""
    if row["kind"] == "reversal":
        return f"Ulta voucher (pehle ka {row.get('of') or ''})" + ("" if row["state"] in COUNTED else " · batch radd, Tally me nahi")
    if row["state"] == "in_file":
        return "File me hai (batch khula)"
    if row["state"] not in COUNTED:
        return "Batch radd hua: Tally me nahi gaya"
    if row["state"] == "reversed":
        return "Tally me gaya, phir ulta kiya" + (f" · naya voucher {newest['voucher_id']}" if newest and newest["voucher_id"] != row["voucher_id"] else "")
    if row.get("resolution") == "reverse":
        return "Tally me hai · ulta voucher agle batch me"
    if why not in WHY:
        return "Tally me hai"
    today = f" (aaj: {now['date']} · ₹{now['amount']:,.2f})" if why == "badli" and now else ""
    return f"Tally me hai · {WHY[why]}{today}: Sudhaar list me dekhiye"


async def entries_of(user, batch_id):
    """H2: every voucher of one old batch: date, section, number, party, amount, voucher ID and where it stands today."""
    b = await batch_for(user, batch_id)
    if not b:
        raise HTTPException(404, "Ye batch nahi mila (ya aapke period / site me nahi hai)")
    cid = user["company_id"]
    rows = await db.ca_tally_register.find({"company_id": cid, "$or": [{"batch_id": batch_id}, {"batches": batch_id}]}, {"_id": 0}).sort([("date", 1), ("voucher_id", 1)]).to_list(None)
    newest = {}
    async for d in db.ca_tally_register.find({"company_id": cid, "kind": "entry", "entry_key": {"$in": list({r["entry_key"] for r in rows})}, "state": {"$in": list(COUNTED)}},
                                             {"_id": 0, "entry_key": 1, "voucher_id": 1, "rev": 1, "batch_id": 1, "batch_no": 1}):
        if d["rev"] >= newest.get(d["entry_key"], {"rev": -1})["rev"]:
            newest[d["entry_key"]] = d
    whys, nows = await today_of(user, b, rows)
    out = []
    for r in rows:
        snap = next((s for s in r.get("sends") or [] if s["batch_id"] == batch_id), None)   # what THIS batch carried
        if snap is None and r["batch_id"] != batch_id:   # R-BUG-161: an old send kept no details; today's row belongs to a later batch
            out.append({"date": "", "section": "", "number": "", "party": "", "amount": "", "voucher_id": r["voucher_id"], "type": "", "kind": r["kind"],
                        "state": r["state"], "today_why": None, "legacy": True,
                        "today": f"{LEGACY} · yahi voucher Batch No. {r['batch_no']} me gaya · {standing(r, newest.get(r['entry_key']))}"})
            continue
        snap = snap or r
        sent, why, now_v = snap.get("sent") or {}, whys.get(r["voucher_id"]), nows.get(r["voucher_id"])
        top = newest.get(r["entry_key"])
        today = standing(r, top, why, now_v)
        if why == "cancel" and top and top["voucher_id"] != r["voucher_id"] and top.get("batch_id") != batch_id:
            today = f"Doosre batch me gaya (Batch No. {top.get('batch_no')})"   # plan 10 Dec: moved, not cancelled
        section = section_label({**r, "section": snap["section"], "title": snap.get("title") or r.get("title")}) if "section" in snap else section_label(r)
        out.append({"date": snap["date"], "section": section, "number": sent.get("number") or "", "party": sent.get("party") or "",
                    "amount": money(snap.get("amount") or 0), "voucher_id": r["voucher_id"], "type": sent.get("type") or snap.get("type") or "",
                    "kind": r["kind"], "state": r["state"], "today_why": why,
                    "today": today if r["batch_id"] == batch_id else f"Ye batch radd hua; yahi voucher Batch No. {r['batch_no']} me gaya · {today}"})
    return {"batch": summary(b), "columns": [{"key": k, "label": label} for k, label in ENTRY_COLS], "rows": out}


async def today_of(user, b, rows):
    """Pocket 3: each voucher of the batch still in Tally, checked against today's data of the batch's own period and sites."""
    sent = [r for r in rows if r["kind"] == "entry" and r["state"] == "in_tally"]
    if not sent:
        return {}, {}
    from .tally import Maker
    maker = await Maker(user, b["date_from"], b["date_to"], b.get("site_ids") or None).load()
    current = {v["id"]: v for v in maker.vouchers}
    whys = {r["voucher_id"]: why_of(maker, current, r["entry_key"], r) for r in sent}
    nows = {r["voucher_id"]: now_of(maker, current.get(r["entry_key"])) for r in sent if whys[r["voucher_id"]] == "badli"}
    gone = [r for r in sent if whys[r["voucher_id"]] == "cancel"]
    wide = await wider(user, b) if gone else None
    if wide:   # R-BUG-147: a voucher whose date / site moved outside the batch's own period is changed, not cancelled
        found = {v["id"]: v for v in wide.vouchers}
        for r in gone:
            v = found.get(r["entry_key"])
            if v:
                whys[r["voucher_id"]] = None if same(wide, r, v) else "badli"
                nows[r["voucher_id"]] = now_of(wide, v)
    still = [r for r in gone if whys[r["voucher_id"]] == "cancel"]
    if still:   # R-BUG-147: moved more than a year away — once more over all the dates this person may see
        full = await wider(user, b, everything=True)
        found = {v["id"]: v for v in full.vouchers} if full else {}
        for r in still:
            v = found.get(r["entry_key"])
            if v:
                whys[r["voucher_id"]] = None if same(full, r, v) else "badli"
                nows[r["voucher_id"]] = now_of(full, v)
            elif full is None:
                whys[r["voucher_id"]] = "door"   # too much to read: never claim a cancel we could not prove
    return whys, nows


async def wider(user, b, everything=False):
    """Today's Tally entries a year either side of the batch's period (or every date) inside what this person may see; None when too many."""
    from datetime import date, timedelta
    from control_sources import today_ist
    from .lens import apply, of_any
    from .tally import Maker
    lens = of_any(user)
    start = (date.fromisoformat(b["date_from"]) - timedelta(days=365)).isoformat()
    end = min((date.fromisoformat(b["date_to"]) + timedelta(days=365)).isoformat(), today_ist())
    if everything:
        start, end = "2000-01-01", today_ist()
    if lens:
        start, end = max(start, lens["date_from"] or start), min(end, lens["date_to"] or end)
    try:
        start, end, sites = apply(lens, start, end, None)
        return await Maker(user, start, end, sites).load()
    except HTTPException:
        return None


def entries_xlsx(page):
    from openpyxl import Workbook
    book = Workbook()
    sheet = book.active
    sheet.title = f"Batch {page['batch']['number']}"
    sheet.append([label for _, label in ENTRY_COLS])
    for r in page["rows"]:
        sheet.append([r[k] if isinstance(r[k], (int, float)) else ("'" + r[k] if str(r[k])[:1] in "=+-@" and r[k] else r[k]) for k, _ in ENTRY_COLS])
    out = io.BytesIO()
    book.save(out)
    return out.getvalue(), f"Tally-Batch-{page['batch']['number']}-entries.xlsx"
