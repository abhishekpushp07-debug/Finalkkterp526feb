"""What a client opens: the ticked reports (and their own levels), read through the Android app's pipeline as the client's
site-limited reader, shaped for a client, then looked at by the guard. A leak stops the report for this client at once."""
import uuid
from datetime import timedelta

from fastapi import HTTPException

from deps import raw_db
from owner_app import GUIDE_VERSION, registry
from owner_app.inner import Reader

from . import guard, people, ready
from .store import clients, history, log, now, site_ids_of

A_MINUTE = 60
NOT_HERE = "Yeh report abhi uplabdh nahi."
BLOCKED = "Yeh page abhi nahi khul sakta."


def who(user):
    return user["client_portal"]


async def note(user, kind, **extra):
    c = who(user)
    await log.insert_one({"id": str(uuid.uuid4()), "company_id": user["company_id"], "client_id": c["client_id"], "session_id": c["session_id"],
                          "staff_name": c["staff_name"], "role": c.get("role") or "", "preview": c["preview"], "kind": kind, "at": now(), **extra})
    if kind == "alert" or (kind == "download" and not c["preview"]):
        words = {"alert": "Guard ne report roki", "download": "Download"}[kind]
        await history(user["company_id"], c["client_id"], words, user["id"], f"Client Portal · {c['staff_name'] or user['name']}",
                      report=registry.REPORTS.get(extra.get("report") or "", {}).get("name"), file=extra.get("file"), why=extra.get("why"))


async def me(user):
    c, cid = who(user), user["company_id"]
    client = await clients.find_one({"company_id": cid, "id": c["client_id"]}, {"_id": 0, "name": 1, "portal_name": 1, "portal.logo.id": 1})
    company = await raw_db.companies.find_one({"id": cid}, {"_id": 0, "name": 1})
    sites = await raw_db.sites.find({"company_id": cid, "id": {"$in": user["assigned_site_ids"]}}, {"_id": 0, "id": 1, "name": 1, "status": 1}).sort("name", 1).to_list(None)
    opened = ready.opened(c["ticks"])
    groups = []
    for key, name in registry.GROUPS:
        rows = [registry.public(spec, user) for spec in registry.REPORTS.values() if spec["group"] == key and spec["id"] in opened]
        rows = [{**r, "level_of": None if ready.READY.get(r["id"], {}).get("own") else r["level_of"],
                 "about": ready.READY.get(r["id"], {}).get("about") or r["about"], "paused": ready.top_of(r["id"]) in c["paused"] or r["id"] in c["paused"]}
                for r in rows if r["available"]]
        if rows:
            groups.append({"key": key, "name": name, "reports": rows})
    return {"portal_name": (client or {}).get("portal_name") or (client or {}).get("name"), "prepared_by": (company or {}).get("name") or "",
            "logo": bool(((client or {}).get("portal") or {}).get("logo")), "read_only": True, "live": True, "downloads": c["downloads"], "staff_name": c["staff_name"], "role": c.get("role") or "", "preview": c["preview"], "guide_version": GUIDE_VERSION,
            "summary": "current-status" in c["ticks"],   # Mahine ka saar (summary.py) comes from Current Status only
            "sites": [{"id": s["id"], "name": s["name"], "inactive": s.get("status") == "inactive"} for s in sites], "groups": groups}


def own_sites(user, query, key):
    """The client's dayra on every site filter: empty = all of the client's sites; anything else must be the client's."""
    mine = user["assigned_site_ids"]
    raw = query.get(key)
    if raw is None or raw == "":
        return {**query, key: ",".join(mine)} if key == "sites" else query
    chosen = [s for s in str(raw).split(",") if s]
    if not set(chosen) <= set(mine):
        raise HTTPException(403, "Yeh site aapki nahi hai")
    return query


async def pace(user):
    since = now() - timedelta(minutes=1)
    if await log.count_documents({"client_id": who(user)["client_id"], "kind": {"$in": ["report", "download"]}, "at": {"$gte": since}}) >= A_MINUTE:
        raise HTTPException(429, "Thoda ruk kar kholiye.", headers={"Retry-After": "30"})


async def pause(user, report_id, why):
    top = ready.top_of(report_id)
    await clients.update_one({"company_id": user["company_id"], "id": who(user)["client_id"]},
                             {"$set": {f"portal.paused.{top.replace('.', '~')}": {"at": now(), "why": why[:300], "report": report_id}}})


async def read(request, user, report_id, query, count=True):
    c = who(user)
    if report_id not in ready.opened(c["ticks"]) or report_id not in registry.REPORTS:
        raise HTTPException(404, NOT_HERE)
    top = ready.top_of(report_id)
    if top in c["paused"] or report_id in c["paused"]:
        raise HTTPException(423, NOT_HERE)
    if count:
        await pace(user)
    spec = registry.REPORTS[report_id]
    for f in spec["filters"]:
        if f["key"] in ("sites", "site") or f.get("list") in ("sites", "site-cost-sites"):
            query = own_sites(user, query, f["key"])
    query = ready.fixed(report_id, query)
    if report_id in ready.PARTY_REPORTS:
        query = await people.only_types(user, query, spec, Reader(request))
        if query is None:   # type left empty: a short page that asks for it (no read), never an error
            return {"report": {"id": spec["id"], "name": spec["name"], "group": spec["group"], "level_of": spec.get("child_of")},
                    "applied": {"filters": [], "period": None, "choices": {}}, "levels": spec["levels"], "title": spec["name"],
                    "blocks": [{"type": "note", "text": "Pehle Individual type chuniye: upar ki report me kisi type par tap kijiye."}]}
    wanted = {i for f in spec["filters"] if f.get("list") == "parties" for i in str(query.get(f["key"]) or "").split(",") if i}
    if wanted and not wanted <= await people.allowed_ids(user):   # an Individual with nothing on the client's sites is not the client's
        raise HTTPException(403, "Yeh individual aapki sites par nahi hai")
    section, ask = await registry.run(Reader(request), user, report_id, query)
    section = ready.shape(report_id, section)
    opened = ready.opened(c["ticks"])
    lens = await guard.lens_for(user["company_id"], c["client_id"], user["assigned_site_ids"], opened)
    transfer_ok = report_id == "current-status.entries" and query.get("field") in guard.TRANSFER_FIELDS
    choices = {k: [o for o in v if k != "party_types" or o["id"] not in people.OURS_ONLY] for k, v in ask.choices.items()}
    clean, leaks = guard.scrub({"section": section, "applied": {"filters": ask.words, "period": ask.period, "choices": choices}}, lens, transfer_ok)
    if leaks:
        await pause(user, report_id, f"Bahar ki site dikh rahi thi: {leaks[0]}")
        await note(user, "alert", report=report_id, why=leaks[0][:120], filters=query)
        raise HTTPException(409, BLOCKED)
    if count:
        await note(user, "report", report=report_id, filters={k: v for k, v in query.items() if k not in ("q",)})
    s = clean["section"]
    return {"report": {"id": spec["id"], "name": spec["name"], "group": spec["group"], "level_of": spec.get("child_of")},
            "applied": clean["applied"], "levels": spec["levels"], **{k: v for k, v in s.items() if k != "sources"}}


async def lists(user, key, query):
    """The client's own pick-lists: only its sites, only its own Individuals."""
    cid, mine, word = user["company_id"], user["assigned_site_ids"], (query.get("search") or "").strip().lower()
    if key in ("sites", "site-cost-sites"):
        rows = await raw_db.sites.find({"company_id": cid, "id": {"$in": mine}}, {"_id": 0, "id": 1, "name": 1, "status": 1}).sort("name", 1).to_list(None)
        items = [{"id": r["id"], "name": r["name"], "inactive": r.get("status") == "inactive"} for r in rows]
    elif key == "parties":   # Phase 2: from the client's sites, not from a tag
        rows = sorted(await people.pick_list(user, who(user)["client_id"]), key=lambda r: r["name"].lower())
        items = [{"id": r["id"], "name": r["name"], "type": r.get("party_type") or "other"} for r in rows]
    elif key == "party-types":
        codes = {r.get("party_type") for r in await people.site_parties(user) if r.get("party_type")} & set(await people.client_types(cid))
        rows = await raw_db.party_types.find({"company_id": cid, "code": {"$in": sorted(codes)}}, {"_id": 0, "code": 1, "name": 1, "label": 1, "sort_order": 1}).sort("sort_order", 1).to_list(100)
        items = [{"id": r["code"], "name": r.get("label") or r.get("name") or r["code"]} for r in rows]
    else:
        raise HTTPException(404, "Yeh list client ke liye nahi")
    items = [i for i in items if not word or word in i["name"].lower()]
    return {"list": key, "items": items, "total": len(items), "next": None}


async def statement(request, user, party_id, query):
    """The Subcontractor Statement PDF, only with the client's sites (website's own file)."""
    c = who(user)
    if not c["downloads"] or "subcontract.report" not in c["ticks"] or "subcontract.report" in c["paused"]:
        raise HTTPException(404, NOT_HERE)
    await pace(user)
    query = own_sites(user, {"sites": query.get("sites") or ""}, "sites") | {k: query.get(k) for k in ("date_from", "date_to")}
    await read(request, user, "subcontract.contractor", {"party": party_id, "sites": query["sites"], "date_to": query.get("date_to") or "",
                                                         "date_from": query.get("date_from") or ""}, count=False)   # the guard looks at the page first
    content, media, name = await Reader(request).file(f"/api/labour-register/subcontracts/statement/{party_id}",
                                                      {"site_ids": query["sites"], "date_from": query.get("date_from"), "date_to": query.get("date_to")})
    await look_at_pdf(user, content)
    await note(user, "download", report="subcontract.contractor", file="Subcontractor Statement PDF", filters={"party": party_id, **query})
    return content, media, name


async def look_at_pdf(user, content):
    """The website's own PDF cannot be rewritten, so the guard reads its text: a name of our other people or a site outside the
    client's stops the file (and the report) exactly like a page would."""
    from io import BytesIO

    from pypdf import PdfReader
    c = who(user)
    text = " ".join(" ".join((page.extract_text() or "").split()) for page in PdfReader(BytesIO(content)).pages)
    lens = await guard.lens_for(user["company_id"], c["client_id"], user["assigned_site_ids"], ready.opened(c["ticks"]))
    found = (lens.staff_re and lens.staff_re.search(text)) or (lens.out_re and lens.out_re.search(text))
    if found:
        await pause(user, "subcontract.contractor", f"Statement PDF me andar ka naam / bahar ki site: {found.group(0)}")
        await note(user, "alert", report="subcontract.contractor", why=f"Statement PDF: {found.group(0)}"[:120])
        raise HTTPException(409, BLOCKED)


async def sites_now(user):
    return await site_ids_of(user["company_id"], who(user)["client_id"])
