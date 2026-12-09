"""T5: the CA's Tally Day Book (XML) as a second check against double entry. Each entry about to go is matched with the
vouchers already in Tally on the same date, amount and party; a match stays out of the file until the CA says
'Ye alag hai, bhejo' (or 'Haan, Tally me pehle se hai', which writes it in the register as in Tally). SitePe's own vouchers
(GUID sitepe-…) are not matched: the register already knows them. Only date, amount, party and ledger names are kept."""
import re
from collections import defaultdict
from datetime import datetime, timezone

from fastapi import HTTPException

from deps import db, create_audit_log

from .tally_list import BAD, LIMIT, clean, decode, whole

MAX = 30000
VOUCHER = re.compile(r"<VOUCHER\b[^>]*>(.*?)</VOUCHER>", re.S)
ENTRY = re.compile(r"<(ALLLEDGERENTRIES|LEDGERENTRIES)\.LIST\b[^>]*>(.*?)</\1\.LIST>", re.S)
FIELD = {k: re.compile(rf"<{k}>(.*?)</{k}>", re.S) for k in ("DATE", "GUID", "VOUCHERTYPENAME", "VOUCHERNUMBER", "PARTYLEDGERNAME", "LEDGERNAME", "AMOUNT",
                                                            "ISCANCELLED", "ISDELETED", "ISOPTIONAL")}


def first(kind, body):
    found = FIELD[kind].search(body)
    return clean(found.group(1)) if found else ""


def paise(value):
    try:
        return round(float(value.replace(",", "")) * 100)
    except ValueError:
        return 0


def parse(raw: bytes):
    out = []
    for body in VOUCHER.findall(BAD.sub("", decode(raw))):
        day, guid = first("DATE", body), first("GUID", body)
        if not re.fullmatch(r"\d{8}", day) or guid.lower().startswith("sitepe-") or "yes" in (first("ISCANCELLED", body) + first("ISDELETED", body) + first("ISOPTIONAL", body)).lower():
            continue
        lines = [(first("LEDGERNAME", e), paise(first("AMOUNT", e))) for _, e in ENTRY.findall(body)]
        party = first("PARTYLEDGERNAME", body)
        totals = {sum(x for _, x in lines if x > 0), -sum(x for _, x in lines if x < 0), *(abs(x) for n, x in lines if party and n.lower() == party.lower())}
        out.append({"date": f"{day[:4]}-{day[4:6]}-{day[6:]}", "type": first("VOUCHERTYPENAME", body)[:60], "number": first("VOUCHERNUMBER", body)[:60],
                    "party": party[:200], "names": sorted({n.lower()[:200] for n, _ in lines if n} | ({party.lower()[:200]} if party else set())),
                    "totals": sorted(t for t in totals if t)})
    return out


async def load(cid):
    return await db.ca_tally_daybooks.find_one({"company_id": cid}, {"_id": 0}) or None


async def save(user, file_name, raw):
    if len(raw) > LIMIT:
        raise HTTPException(413, "Day Book file 15 MB se badi hai: chhota period export kijiye")
    whole(raw, "Day Book")
    found = parse(raw)
    if not found:
        raise HTTPException(400, "Is file me koi Tally voucher nahi mila. Tally me Day Book kholkar Alt+E (Export) › XML chuniye.")
    if len(found) > MAX:
        raise HTTPException(400, f"Is file me {MAX:,} se zyada voucher hain: chhota period export kijiye")
    cid, at = user["company_id"], datetime.now(timezone.utc).isoformat()
    days = [v["date"] for v in found]
    doc = {"company_id": cid, "vouchers": found, "count": len(found), "date_from": min(days), "date_to": max(days), "file_name": (file_name or "")[:120],
           "uploaded_by": user["id"], "uploaded_by_name": user.get("name") or "", "uploaded_at": at}
    await db.ca_tally_daybooks.update_one({"company_id": cid}, {"$set": doc}, upsert=True)
    await create_audit_log(cid, "audit_book", "tally_daybook", "upload", user["id"], user.get("name", ""),
                           after_data={k: doc[k] for k in ("file_name", "count", "date_from", "date_to")})
    return {"message": "Day Book saved", **{k: doc[k] for k in ("count", "date_from", "date_to")}}


def view(doc):
    return doc and {k: doc.get(k) for k in ("file_name", "count", "date_from", "date_to", "uploaded_at", "uploaded_by_name")}


async def match(maker, fingerprint):
    """Marks 'maybe_dup' on the entries about to go that look like a voucher already in Tally; returns the list for the CA."""
    from .tally import paise as own_paise
    book = await load(maker.cid)
    fresh = [v for v in maker.vouchers if v["tally_state"] == "new"]
    if not book or not fresh:
        return [], view(book)
    by_day = defaultdict(list)
    for t in book["vouchers"]:
        by_day[t["date"]].append(t)
    said = {d["entry_key"]: d async for d in db.ca_tally_dup_ok.find({"company_id": maker.cid, "entry_key": {"$in": [v["id"] for v in fresh]}}, {"_id": 0})}
    out = []
    for v in fresh:
        total = sum(own_paise(x) for _, x in v["pairs"] if x > 0)
        party = v["party"] and maker.ledgers[v["party"]]["name"].lower()
        hit = next((t for t in by_day.get(v["date"], []) if total in t["totals"] and (not party or party in t["names"])), None)
        if not hit:
            continue
        ok = said.get(v["id"])
        sent = bool(ok and ok["fingerprint"] == fingerprint(v))
        if not sent:
            v["tally_state"] = "maybe_dup"
        out.append({"entry_key": v["id"], "section": v.get("section") or v["head"], "date": v["date"], "number": v["number"], "amount": total / 100,
                    "party": party and maker.ledgers[v["party"]]["name"] or "", "send_anyway": sent, "matched_on": "tareekh + rakam + party" if party else "tareekh + rakam",
                    "tally": {"type": hit["type"], "number": hit["number"], "party": hit["party"]}})
    return out[:300], view(book)


async def decide(maker, entry_key, action, actor, fingerprint, entry_row):
    """send = 'Ye alag hai, bhejo'; in_tally = 'Haan, Tally me pehle se hai' (written in the register); undo = take back a 'send'."""
    v = next((x for x in maker.vouchers if x["id"] == entry_key), None)
    if not v:
        raise HTTPException(404, "Ye entry is period me nahi mili: page refresh kijiye")
    cid, at = maker.cid, datetime.now(timezone.utc).isoformat()
    if action == "undo":   # kept for the record; without a fingerprint it no longer lets the entry go
        await db.ca_tally_dup_ok.update_one({"company_id": cid, "entry_key": entry_key}, {"$set": {"fingerprint": None, "undone_by": actor["name"], "undone_at": at}})
    elif action == "send":
        await db.ca_tally_dup_ok.update_one({"company_id": cid, "entry_key": entry_key},
                                            {"$set": {"company_id": cid, "entry_key": entry_key, "fingerprint": fingerprint(v), "by": actor["name"], "at": at}}, upsert=True)
    else:
        if v.get("tally_state") not in ("maybe_dup", "new"):
            raise HTTPException(409, "Ye entry register me pehle se hai")
        row = entry_row(maker, v, {"id": None, "number": 0}, at)
        await db.ca_tally_register.update_one({"company_id": cid, "voucher_id": row["voucher_id"], "state": {"$nin": ["in_file", "in_tally", "reversed"]}},
                                              {"$set": {**row, "state": "in_tally", "found_in_daybook": True, "marked_by": actor["name"]}}, upsert=True)
    await create_audit_log(cid, "audit_book", "tally_daybook", f"match_{action}", actor["id"], actor["name"], after_data={"entry_key": entry_key, "action": action})
    return {"message": {"send": "Ye entry agle batch me jaayegi", "in_tally": "Register me 'Tally mein gayi' likha gaya", "undo": "Wapas liya"}[action]}
