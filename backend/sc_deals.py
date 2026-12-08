"""Contractor deals (owner 2026-12-07, C2). A deal = one contractor at one site with its own name ("Painting", "Poori building").
It holds stages: each stage is a Subcontract on one Site Work with any pay mix (Fixed + milestones, Kaam rate, Haazri rate).
One contractor may have many deals, also on the same work; one work appears once inside a deal. kind "auto" = made by itself
for an entry written without a deal (C4). Only the Owner / Super Admin make or change a deal. Nothing used is deleted
(Band instead); every change keeps its reason in the deal's history and in History."""
from uuid import uuid4

from fastapi import HTTPException
from pymongo.errors import DuplicateKeyError

from deps import create_audit_log, db
from labour_deals import deal_maker, reason_of
from labour_register import clean, contractor, stamp
from master_changes import GONE

PUBLIC = {"_id": 0, "name_key": 0, "live_key": 0}
KINDS = ("deal", "auto")
FIRST = "Deal 1"
AUTO = "Bina deal (rate list)"


def key_of(name):
    return " ".join((name or "").lower().split())


def need_boss(user):
    if not deal_maker(user):
        raise HTTPException(403, "Deal banane / badalne ka haq nahi (Role Access: 'Deal aur Subcontract banana / badalna')")


def name_of(text):
    name = clean(text, 60, "Deal ka naam")
    if len(name) < 2:
        raise HTTPException(400, "Deal ka naam likhiye (jaise Painting, Poori building)")
    return name


def happened(user, action, reason="", changes=None):
    return {"at": stamp(), "by": user["id"], "by_name": user.get("name", ""), "action": action, "reason": reason, "changes": changes or {}}


def doc_of(cid, site, party, name, kind, by, note=None):
    now = stamp()
    return {"id": str(uuid4()), "company_id": cid, "site_id": site["id"], "site_name": site.get("name"), "party_id": party["id"], "party_name": party.get("name"),
            "name": name, "name_key": key_of(name), "note": note, "kind": kind, "status": "active", "history": [by], "created_at": now,
            "created_by": by["by"], "created_by_name": by["by_name"], "updated_at": now, "live_key": f"{site['id']}:{party['id']}:{key_of(name)}"}


async def load(user, deal_id, cid=None):
    from transaction_queries import assert_site_access
    deal = await db.sc_deals.find_one({"company_id": cid or user["company_id"], "id": deal_id, "status": GONE}, {"_id": 0})
    if not deal:
        raise HTTPException(404, "Deal nahi mila")
    if user:
        assert_site_access(user, deal["site_id"])
    return deal


async def create(user, body):
    from material_movements import valid_site
    need_boss(user)
    cid = user["company_id"]
    site, party = await valid_site(user, body.site_id), await contractor(cid, body.party_id)
    doc = doc_of(cid, site, party, name_of(body.name), "deal", happened(user, "Deal bana"), clean(body.note, 300, "Note") or None)
    try:
        await db.sc_deals.insert_one(dict(doc))
    except DuplicateKeyError:
        raise HTTPException(409, f"{party['name']} ka '{doc['name']}' naam ka deal is site par pehle se hai; doosra naam rakhiye") from None
    await create_audit_log(cid, "sc_deal", doc["id"], "create", user["id"], user.get("name", ""), after_data=doc)
    return {k: v for k, v in doc.items() if k not in PUBLIC}


async def save(user, before, after, event, unset=()):
    after = {**after, "history": [*(before.get("history") or []), event], "updated_at": stamp(), "updated_by": user["id"]}
    for key in unset:
        after.pop(key, None)
    change = {"$set": {k: v for k, v in after.items() if k not in ("id", "_id")}, **({"$unset": {k: "" for k in unset}} if unset else {})}
    try:
        done = await db.sc_deals.update_one({"company_id": user["company_id"], "id": before["id"], "updated_at": before.get("updated_at")}, change)
    except DuplicateKeyError:
        raise HTTPException(409, "Is contractor ka is naam ka deal is site par pehle se hai; doosra naam rakhiye") from None
    if not done.matched_count:
        raise HTTPException(409, "Deal abhi kisi aur ne badla hai; list dobara khol kar phir kariye")
    await create_audit_log(user["company_id"], "sc_deal", before["id"], "update", user["id"], user.get("name", ""), before_data=before, after_data=after)
    return {k: v for k, v in after.items() if k not in PUBLIC}


async def edit(user, deal_id, body):
    """Name, note, Band / Chalu; always with a reason. An auto deal given a name becomes a normal deal (C4 'Fix deals')."""
    need_boss(user)
    before = await load(user, deal_id)
    reason, sent, after, changes = reason_of(body.reason), body.model_fields_set, dict(before), {}
    if "name" in sent and body.name is not None:
        after.update(name=name_of(body.name), kind="deal")
        after.update(name_key=key_of(after["name"]), live_key=f"{before['site_id']}:{before['party_id']}:{key_of(after['name'])}")
    if "note" in sent:
        after["note"] = clean(body.note, 300, "Note") or None
    if "status" in sent and body.status:
        if body.status not in ("active", "closed"):
            raise HTTPException(400, "Haal: active ya closed")
        after["status"] = body.status
    for key in ("name", "note", "status", "kind"):
        if after.get(key) != before.get(key):
            changes[key] = {"from": before.get(key), "to": after.get(key)}
    if not changes:
        raise HTTPException(400, "Kuch nahi badla")
    words = "Deal band" if changes.get("status", {}).get("to") == "closed" else "Deal chalu" if "status" in changes else "Deal badla"
    return await save(user, before, after, happened(user, words, reason, changes))


async def delete(user, deal_id, reason_text):
    need_boss(user)
    before = await load(user, deal_id)
    reason = reason_of(reason_text)
    if await db.subcontracts.count_documents({"company_id": user["company_id"], "deal_id": deal_id, "status": GONE}):
        raise HTTPException(409, "Is deal me stage hain; pehle stage hataiye ya deal Band kariye")
    if await db.labour_register.count_documents({"company_id": user["company_id"], "sc_deal_id": deal_id, "status": "active"}):
        raise HTTPException(409, "Is deal me entries hain; pehle unhe doosre deal me daaliye ya deal Band kariye")
    if await db.payments.find_one({"company_id": user["company_id"], "sc_deal_id": deal_id}, {"_id": 1}) or \
            await db.bills.find_one({"company_id": user["company_id"], "sc_deal_id": deal_id}, {"_id": 1}):
        raise HTTPException(409, "Is deal ke ledger me bill / payment hain; delete nahi hota, Band kariye")
    now = stamp()
    after = {**before, "status": "deleted", "deleted_at": now, "deleted_by": user["id"], "deleted_by_name": user.get("name", ""), "delete_reason": reason}
    await save(user, before, after, happened(user, "Deal delete", reason), unset=("live_key",))
    return {"message": "Deal delete ho gaya · History me sab hai"}


async def for_stage(user, body, site, party):
    """The deal a new stage goes into: the chosen one (same site + contractor, Chalu), or the contractor's first deal at the site."""
    cid = user["company_id"]
    if body.deal_id:
        deal = await load(user, body.deal_id)
        if (deal["site_id"], deal["party_id"]) != (site["id"], party["id"]):
            raise HTTPException(409, "Yeh deal is site / contractor ka nahi hai")
        if deal["status"] != "active":
            raise HTTPException(409, f"Deal '{deal['name']}' band hai; pehle chalu kariye")
        return deal
    found = await db.sc_deals.find_one({"company_id": cid, "site_id": site["id"], "party_id": party["id"], "status": "active", "kind": "deal"},
                                       {"_id": 0}, sort=[("created_at", 1)])
    return found or await first_deal(cid, site, party, happened(user, "Deal bana (pehla stage ke saath)"))


async def first_deal(cid, site, party, by, kind="deal", name=FIRST):
    doc = doc_of(cid, site, party, name, kind, by)
    try:
        await db.sc_deals.insert_one(dict(doc))
    except DuplicateKeyError:
        return await db.sc_deals.find_one({"company_id": cid, "live_key": doc["live_key"]}, {"_id": 0})
    await create_audit_log(cid, "sc_deal", doc["id"], "create", by["by"], by["by_name"], after_data=doc)
    return doc


async def auto_deal(cid, site, party, by):
    """C4: the contractor's open automatic deal at the site, for an entry written without a deal (priced from his rate list).
    Listed under "Fix deals" until the Owner names it (it becomes a normal deal) or moves its entries."""
    found = await db.sc_deals.find_one({"company_id": cid, "site_id": site["id"], "party_id": party["id"], "status": "active", "kind": "auto"},
                                       {"_id": 0}, sort=[("created_at", 1)])
    if found:
        return found
    for n in range(1, 30):
        doc = doc_of(cid, site, party, AUTO if n == 1 else f"{AUTO} {n}", "auto", by)
        try:
            await db.sc_deals.insert_one(dict(doc))
        except DuplicateKeyError:
            same = await db.sc_deals.find_one({"company_id": cid, "live_key": doc["live_key"]}, {"_id": 0})
            if same and same["status"] == "active" and same["kind"] == "auto":
                return same
            continue
        await create_audit_log(cid, "sc_deal", doc["id"], "create", by["by"], by["by_name"], after_data=doc)
        return doc
    raise HTTPException(409, "Apne aap wala deal nahi ban saka; Subcontract tab me purane band deal dekhiye")


async def entry_totals(cid, deals, money_view=True):
    """Per deal: its entries (rate-list ones = written without a stage), so a deal without stages still shows its work."""
    from rejected_rule import COUNTS
    from supplier_settlement import money
    ids = [d["id"] for d in deals]
    out = {i: {"count": 0, "amount": 0.0, "rate_list": 0, "rate_list_amount": 0.0, "unbilled": 0, "unbilled_amount": 0.0} for i in ids}
    async for e in db.labour_register.find({"company_id": cid, "sc_deal_id": {"$in": ids}, "status": "active", **COUNTS},
                                           {"_id": 0, "sc_deal_id": 1, "subcontract_id": 1, "total_amount": 1, "bill_id": 1}):
        t, amount = out[e["sc_deal_id"]], e.get("total_amount") or 0
        t["count"] += 1
        t["amount"] = money(t["amount"] + amount)
        if not e.get("subcontract_id"):
            t["rate_list"] += 1
            t["rate_list_amount"] = money(t["rate_list_amount"] + amount)
        if not e.get("bill_id"):
            t["unbilled"] += 1
            t["unbilled_amount"] = money(t["unbilled_amount"] + amount)
    if not money_view:
        for t in out.values():
            for k in ("amount", "rate_list_amount", "unbilled_amount"):
                t.pop(k)
    return out


async def move_entries(user, deal_id, body):
    """C4 "Fix deals": rate-list entries (no stage, no bill yet) go to another deal of the same contractor at the same site.
    Amounts stay; only the deal changes (its ledger), with the reason in History."""
    need_boss(user)
    cid, reason = user["company_id"], reason_of(body.reason)
    deal, target = await load(user, deal_id), await load(user, body.to_deal_id)
    if target["id"] == deal["id"] or (target["site_id"], target["party_id"]) != (deal["site_id"], deal["party_id"]):
        raise HTTPException(409, "Entries isi site ke isi contractor ke doosre deal me hi jaati hain")
    if target["status"] != "active":
        raise HTTPException(409, f"Deal '{target['name']}' band hai; pehle chalu kariye")
    ids = list(dict.fromkeys(body.entry_ids))
    if not ids or len(ids) > 2000:
        raise HTTPException(400, "1 se 2000 entries chuniye")
    query = {"company_id": cid, "id": {"$in": ids}, "sc_deal_id": deal["id"], "subcontract_id": {"$in": [None, ""]}, "status": "active", "bill_id": {"$in": [None, ""]}}
    found = await db.labour_register.find(query, {"_id": 0, "id": 1, "entry_no": 1}).to_list(len(ids))
    if len(found) != len(ids):
        raise HTTPException(409, "Kuch entries is deal ki rate-list entries nahi hain, bill ban chuka hai ya cancel hain; list dobara kholiye")
    now = stamp()
    move = {"at": now, "by": user["id"], "by_name": user.get("name", ""), "from_deal": deal["name"], "to_deal": target["name"], "reason": reason}
    moved = 0
    for e in found:      # one claim per entry: one billed or moved meanwhile by someone else is left out, never counted
        done = await db.labour_register.update_one({**query, "id": e["id"]}, {"$set": {"sc_deal_id": target["id"], "updated_at": now}, "$push": {"deal_moves": move}})
        if done.modified_count:
            moved += 1
            await create_audit_log(cid, "labour_register", e["id"], "update", user["id"], user.get("name", ""),
                                   before_data={"sc_deal_id": deal["id"], "deal": deal["name"]}, after_data={"sc_deal_id": target["id"], "deal": target["name"], "reason": reason})
    if not moved:
        raise HTTPException(409, "Entries abhi kisi aur ne badal di; list dobara kholiye")
    return {"message": f"{moved} entry '{target['name']}' me chali gayi · history me likha hai", "moved": moved}


async def names_for(user, site_id, party_id):
    """C5: the contractor's deals at a site for the Payment / wallet form (names only; Band ones still take old dues)."""
    from transaction_queries import assert_site_access
    assert_site_access(user, site_id)
    return await db.sc_deals.find({"company_id": user["company_id"], "site_id": site_id, "party_id": party_id, "status": {"$in": ["active", "closed"]}},
                                  {"_id": 0, "id": 1, "name": 1, "status": 1, "kind": 1}).sort([("status", 1), ("created_at", 1)]).to_list(500)


async def of_sites(cid, site_ids=None, party_id=None):
    query = {"company_id": cid, "status": GONE, **({"site_id": {"$in": list(site_ids)}} if site_ids is not None else {}), **({"party_id": party_id} if party_id else {})}
    return await db.sc_deals.find(query, PUBLIC).sort("created_at", 1).to_list(5000)


async def migrate():
    """Once: every stage made before deals joins its contractor's 'Deal 1' at that site; its entries and bills learn the deal."""
    from deps import raw_db
    system = {"by": "system", "by_name": "System (deal layer, 2026-12-07)", "at": stamp(), "action": "Deal bana (purane subcontracts)", "reason": "", "changes": {}}
    async for t in raw_db.subcontracts.find({"deal_id": {"$exists": False}}, {"_id": 0, "id": 1, "company_id": 1, "site_id": 1, "site_name": 1, "party_id": 1,
                                                                               "party_name": 1, "work_id": 1, "status": 1}):
        if t.get("status") == "deleted":      # a deleted stage needs no deal
            await raw_db.subcontracts.update_one({"company_id": t["company_id"], "id": t["id"], "deal_id": {"$exists": False}}, {"$set": {"deal_id": None}})
            continue
        site, party = {"id": t["site_id"], "name": t.get("site_name")}, {"id": t["party_id"], "name": t.get("party_name")}
        deal = await raw_db.sc_deals.find_one({"company_id": t["company_id"], "live_key": f"{site['id']}:{party['id']}:{key_of(FIRST)}"}, {"_id": 0})
        if not deal:
            deal = doc_of(t["company_id"], site, party, FIRST, "deal", system)
            try:
                await raw_db.sc_deals.insert_one(dict(deal))
            except DuplicateKeyError:
                deal = await raw_db.sc_deals.find_one({"company_id": t["company_id"], "live_key": deal["live_key"]}, {"_id": 0})
        await raw_db.subcontracts.update_one({"company_id": t["company_id"], "id": t["id"], "deal_id": {"$exists": False}},
                                             {"$set": {"deal_id": deal["id"], "live_key": f"{deal['id']}:{t['work_id']}"}})
        await raw_db.labour_register.update_many({"company_id": t["company_id"], "subcontract_id": t["id"], "sc_deal_id": {"$exists": False}}, {"$set": {"sc_deal_id": deal["id"]}})
    async for d in raw_db.sc_deals.find({"created_by": "system", "status": "active", "kind": "deal"}, {"_id": 0, "id": 1, "company_id": 1}):     # a "Deal 1" made only for deleted stages
        if not await in_use(raw_db, d):
            await raw_db.sc_deals.update_one({"company_id": d["company_id"], "id": d["id"]}, {"$set": {"status": "deleted", "delete_reason": WRONG}, "$unset": {"live_key": ""}})
    await deal_of_bills(raw_db)
    await restore_wrongly_removed(raw_db)
    await auto_of_old_entries(raw_db)


WRONG = "Sirf delete hue stage the"


async def in_use(raw, deal):
    key = {"company_id": deal["company_id"]}
    return bool(await raw.subcontracts.find_one({**key, "deal_id": deal["id"], "status": GONE}, {"_id": 1})
                or await raw.labour_register.find_one({**key, "sc_deal_id": deal["id"]}, {"_id": 1})
                or await raw.bills.find_one({**key, "sc_deal_id": deal["id"]}, {"_id": 1})
                or await raw.payments.find_one({**key, "sc_deal_id": deal["id"]}, {"_id": 1}))


async def restore_wrongly_removed(raw):
    """Repair (2026-12-07): the clean-up above once also removed deals that have entries / bills but no stage (every automatic
    "Bina deal (rate list)"), on the second start. They come back, same id, with a history line; a name taken meanwhile gets a number."""
    async for d in raw.sc_deals.find({"status": "deleted", "delete_reason": WRONG}, {"_id": 0}):
        if d.get("kind") != "auto" and not await in_use(raw, d):
            continue
        back = {"at": stamp(), "by": "system", "by_name": "System (repair 2026-12-07)", "action": "Deal wapas chalu (galti se hat gaya tha)", "reason": "", "changes": {}}
        base = AUTO if d.get("kind") == "auto" else d["name"]
        for name in [d["name"], *(f"{base} {n}" for n in range(2, 40))]:
            try:
                await raw.sc_deals.update_one({"company_id": d["company_id"], "id": d["id"], "status": "deleted"},
                                              {"$set": {"status": "active", "name": name, "name_key": key_of(name), "updated_at": back["at"],
                                                        "live_key": f"{d['site_id']}:{d['party_id']}:{key_of(name)}"},
                                               "$unset": {"delete_reason": ""}, "$push": {"history": back}})
                break
            except DuplicateKeyError:
                continue


async def auto_of_old_entries(raw):
    """Once (C4): an entry written without a deal (no stage, no old-deal part) joins its contractor's automatic deal at the
    site; a register bill made only from one deal's entries carries that deal. Amounts untouched."""
    system = {"by": "system", "by_name": "System (bina deal entries, 2026-12-07)", "at": stamp(), "action": "Deal bana apne aap (purani entries)", "reason": "", "changes": {}}
    loose = {"sc_deal_id": {"$exists": False}, "subcontract_id": {"$in": [None, ""]}, "deal_part_id": {"$in": [None, ""]}, "status": {"$in": ["active", "cancelled"]}}
    groups = await raw.labour_register.aggregate([{"$match": loose}, {"$group": {"_id": {"c": "$company_id", "s": "$site_id", "p": "$party_id"},
                                                                                   "site_name": {"$first": "$site_name"}, "party_name": {"$first": "$party_name"}}}]).to_list(None)
    for g in groups:
        key = g["_id"]
        site, party = {"id": key["s"], "name": g.get("site_name")}, {"id": key["p"], "name": g.get("party_name")}
        deal = await raw.sc_deals.find_one({"company_id": key["c"], "site_id": key["s"], "party_id": key["p"], "status": "active", "kind": "auto"}, {"_id": 0})
        if not deal:
            deal = doc_of(key["c"], site, party, AUTO, "auto", system)
            try:
                await raw.sc_deals.insert_one(dict(deal))
            except DuplicateKeyError:
                deal = await raw.sc_deals.find_one({"company_id": key["c"], "live_key": deal["live_key"]}, {"_id": 0})
        await raw.labour_register.update_many({**loose, "company_id": key["c"], "site_id": key["s"], "party_id": key["p"]}, {"$set": {"sc_deal_id": deal["id"]}})
    async for b in raw.bills.find({"source": "labour_register", "sc_deal_id": {"$exists": False}}, {"_id": 0, "id": 1, "company_id": 1, "register_entry_ids": 1}):
        deals = {e.get("sc_deal_id") for e in await raw.labour_register.find({"company_id": b["company_id"], "id": {"$in": b.get("register_entry_ids") or []}},
                                                                              {"_id": 0, "sc_deal_id": 1}).to_list(None)}
        await raw.bills.update_one({"company_id": b["company_id"], "id": b["id"], "sc_deal_id": {"$exists": False}}, {"$set": {"sc_deal_id": deals.pop() if len(deals) == 1 else None}})


async def deal_of_bills(raw):
    """A bill whose every part is in one deal carries that deal (sc_deal_id); a bill without it is split by share (per-deal ledger)."""
    async for b in raw.bills.find({"subcontract_ids.0": {"$exists": True}, "sc_deal_id": {"$exists": False}},
                                  {"_id": 0, "id": 1, "company_id": 1, "subcontract_ids": 1, "register_refs": 1}):
        deals = {t["deal_id"] for t in await raw.subcontracts.find({"company_id": b["company_id"], "id": {"$in": b["subcontract_ids"]}}, {"_id": 0, "deal_id": 1}).to_list(None)}
        whole = len(deals) == 1 and all(r.get("theka_id") for r in b.get("register_refs") or [])
        await raw.bills.update_one({"company_id": b["company_id"], "id": b["id"], "sc_deal_id": {"$exists": False}}, {"$set": {"sc_deal_id": deals.pop() if whole else None}})


async def ensure_indexes():
    await db.sc_deals.create_index([("company_id", 1), ("id", 1)], unique=True, name="sc_deal_id")
    await db.sc_deals.create_index([("company_id", 1), ("site_id", 1), ("party_id", 1)], name="sc_deal_site_party")
    await db.sc_deals.create_index([("company_id", 1), ("live_key", 1)], unique=True, name="sc_deal_live_name", partialFilterExpression={"live_key": {"$exists": True}})
    await db.subcontracts.create_index([("company_id", 1), ("deal_id", 1)], name="subcontract_deal")
    await migrate()
