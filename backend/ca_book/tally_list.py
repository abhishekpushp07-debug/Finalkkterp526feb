"""T2: the CA's own Tally masters (ledgers, groups, voucher types) read from a Tally XML export, so every SitePe ledger is matched
to an exact Tally name and no stray ledger is made. Only names and parents are kept; the file itself is not stored.
Read with plain patterns (no XML parser), so a Tally file with odd characters still reads and no entity can expand."""
import html
import re
from datetime import datetime, timezone
from xml.parsers import expat

from fastapi import HTTPException

from deps import db, create_audit_log

LIMIT = 15 * 1024 * 1024
BLOCK = {kind: re.compile(rf"<{kind}\b[^>]*?\bNAME=\"([^\"]*)\"[^>]*?(?:/>|>(.*?)</{kind}>)", re.S) for kind in ("LEDGER", "GROUP", "VOUCHERTYPE")}
PARENT = re.compile(r"<PARENT>(.*?)</PARENT>", re.S)
BAD = re.compile(r"&#(?:[0-8]|1[0-9]|2[0-9]|3[01]);|[\x00-\x08\x0b\x0c\x0e-\x1f]")
# Voucher types every Tally company has; SitePe uses these six.
TYPES = ("Payment", "Receipt", "Journal", "Purchase", "Sales", "Contra")


def decode(raw: bytes) -> str:
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return raw.decode("utf-16")
    if len(raw) > 1 and raw[1:2] == b"\x00":   # UTF-16 LE without the mark (Tally's "Unicode" export)
        return raw.decode("utf-16-le", errors="replace")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252", errors="replace")


DTD = re.compile(r"<!DOCTYPE|<!ENTITY", re.I)
DECL = re.compile(r"^\s*<\?xml[^>]*\?>")


def whole(raw: bytes, what):
    """Pocket 11: the whole file must be one complete, well-formed XML document before anything is read from it, so a cut or broken
    file never replaces the last good upload. A DOCTYPE / ENTITY is refused (nothing can expand)."""
    text = BAD.sub("", decode(raw))
    if DTD.search(text):
        raise HTTPException(400, f"Is {what} file me DOCTYPE / ENTITY hai: Tally ka seedha XML export chahiye. Pichhli file waise hi hai.")
    try:
        expat.ParserCreate().Parse(DECL.sub("", text, count=1), True)
    except expat.ExpatError as e:
        raise HTTPException(400, f"Ye {what} XML file poori ya sahi nahi hai (line {e.lineno}): Tally se dobara export kijiye. Pichhli file waise hi hai.") from None


def clean(value):
    return re.sub(r"\s+", " ", html.unescape(value or "")).strip()


def parse(raw: bytes) -> dict:
    text = BAD.sub("", decode(raw))
    out = {}
    for kind, key in (("LEDGER", "ledgers"), ("GROUP", "groups"), ("VOUCHERTYPE", "voucher_types")):
        seen = {}
        for name, body in BLOCK[kind].findall(text):
            name = clean(name)
            parent = PARENT.search(body or "")
            if name and name.lower() not in seen:
                seen[name.lower()] = {"name": name[:200], "parent": clean(parent.group(1))[:200] if parent else ""}
        out[key] = list(seen.values())
    return out


async def load(cid):
    return await db.ca_tally_lists.find_one({"company_id": cid}, {"_id": 0}) or None


async def save(user, file_name, raw):
    if len(raw) > LIMIT:
        raise HTTPException(413, "Tally file 15 MB se badi hai. Sirf Masters (ledgers) export kijiye.")
    whole(raw, "Tally list")
    found = parse(raw)
    if not found["ledgers"]:
        raise HTTPException(400, "Is file me koi Tally ledger nahi mila. Tally me Alt+E (Export) › Masters › XML chun kar file banaiye.")
    if len(found["ledgers"]) > 50000:
        raise HTTPException(400, "Is file me 50,000 se zyada ledger hain")
    cid, now = user["company_id"], datetime.now(timezone.utc).isoformat()
    doc = {"company_id": cid, **found, "file_name": (file_name or "")[:120], "uploaded_by": user["id"], "uploaded_by_name": user.get("name") or "", "uploaded_at": now}
    await db.ca_tally_lists.update_one({"company_id": cid}, {"$set": doc}, upsert=True)
    counts = {k: len(found[k]) for k in found}
    await create_audit_log(cid, "audit_book", "tally_list", "upload", user["id"], user.get("name", ""), after_data={"file_name": doc["file_name"], **counts})
    return {"message": "Tally list saved", **counts}
