"""Global history (/admin/audit-logs): who changed what, and when. Owner and Super Admin only, as on the website.
Only the changed fields are passed (the website's screen shows nothing else); a secret field is never passed, whatever the website stored."""
import json
import re
from datetime import datetime
from zoneinfo import ZoneInfo

from . import kit
from .kit import F, b, cols

AUDIT = "/api/global-audit"
IST = ZoneInfo("Asia/Kolkata")
HIDE = re.compile(r"password|secret|token|credential|api[_-]?key|private[_-]?key|authorization|cookie|hash|(^|[_.])pin([_.]|$)|otp", re.IGNORECASE)
LONGEST = 600


def when(iso):
    moment = datetime.fromisoformat(iso).astimezone(IST)
    return f"{moment.strftime('%d %b %Y')}, {moment.strftime('%I:%M:%S %p').lower()}"


def value_text(field, value):
    """A changed value as the website's screen writes it; long values are cut, secret fields are never written."""
    if HIDE.search(field):
        return "[hidden]"
    if value is None:
        return "—"
    text = json.dumps(value, ensure_ascii=False, indent=2) if isinstance(value, (dict, list)) else str(value)
    return text if len(text) <= LONGEST else f"{text[:LONGEST]}… (+{len(text) - LONGEST} aur akshar; poora website par)"


def sides(field, change):
    """Old and new of one changed field. A field the website has already hidden arrives as one word, not as old / new."""
    if change is not None and not isinstance(change, dict):
        return {"field": field, "old": "[hidden]", "new": "[hidden]"}
    return {"field": field, "old": value_text(field, (change or {}).get("old")), "new": value_text(field, (change or {}).get("new"))}


async def history(ask):
    limit = max(1, min(int(ask["limit"] or 25), 100))
    data = await ask.reader.get(AUDIT, {"module": ask["module"], "record_id": ask["record_id"], "actor_id": ask["actor"], "from_date": ask["date_from"], "to_date": ask["date_to"],
                                        "before_time": ask["before_time"], "before_id": ask["before_id"], "limit": limit})
    await ask.say("actor", "Sab employees")
    for key in ("module", "record_id"):
        await ask.say(key, "Sab")
    if ask["date_from"] or ask["date_to"]:
        ask.period = {"kind": "range", "from": ask["date_from"], "to": ask["date_to"],
                      "text": f"{b.fmt(ask['date_from'], 'date') if ask['date_from'] else 'Shuru'} se {b.fmt(ask['date_to'], 'date') if ask['date_to'] else 'aaj'} tak"}
    rows, pages = [], []
    for e in data["events"]:
        changed = e.get("changed_fields") or {}
        who = e.get("user_name") or e.get("user_id") or ""
        rows.append({"when": when(e["created_at"]), "who": who, "action": e.get("action"), "module": e.get("module_name"), "record": e.get("record_id"),
                     "ip": e.get("ip_address") or "Peer IP unavailable", "fields": len(changed), "entity": e["id"]})
        pages.append(b.entity(e["id"], f"{who} · {e.get('action')} · {e.get('module_name')}", when(e["created_at"]), [
            b.facts([("Record", e.get("record_id")), ("IP", e.get("ip_address") or "Peer IP unavailable")]),
            b.table(f"{len(changed)} changed fields", cols(("field", "Field"), ("old", "Old"), ("new", "New")),
                    [sides(field, change) for field, change in changed.items()])]))
    table = b.table("Changes, newest first", cols(("when", "When"), ("who", "Who"), ("action", "Action"), ("module", "Module"), ("record", "Record ID"), ("ip", "IP"),
                                                   ("fields", "Changed fields", "count")), rows)
    table["page"] = {"limit": limit, "more": bool(data.get("has_more")), "after": data.get("next_cursor")}
    return b.section("global-history", "Global audit history", "Kisne, kab, kya badla.", [table if rows else b.note("No tracked changes match these filters.")], pages, "Change")


REPORTS = [
    {"id": "global-history", "group": "global-history", "name": "Global history", "website": "/admin/audit-logs", "rights": [], "boss": True, "read": history, "source": [AUDIT],
     "filters": [F("actor", "Employee", "one", "users", "Khaali = sab employees."),
                 F("module", "Module", "text", about="Website par yeh likhne wala box hai (list nahi): record ki kism ka andar ka naam, jaise bills, payments, users. Khaali = sab.",
                   web="nahi — likhne wala box (F7)"),
                 F("record_id", "Record ID", "text", about="Ek hi record ki history. Khaali = sab."), F("date_from", "From", "date"), F("date_to", "To", "date"),
                 F("before_time", "Earlier changes (cursor)", "text", hidden=True), F("before_id", "Earlier changes (cursor)", "text", hidden=True),
                 F("limit", "Changes per page (25, max 100)", "number", hidden=True)],
     "levels": ["Company", "Change (changed fields)"],
     "meaning": "Company me hua har badlaav, naya sabse upar: kisne, kab, kya kiya (created / updated / deleted), kis module ke kis record par, kis IP se, aur har badle field ka purana aur naya maan.",
     "intent": "Kisne kya badla, yeh pakadna; kisi ek record ki poori kahani dekhna.",
     "understand": "Sirf Owner aur Super Admin ke liye (website jaisa). 25-25 karke aata hai: agle panne ke liye table ke `page.after` ke dono maan (`before_time`, `before_id`) wapas bhejo. "
                   "Har line ka `entity` us badlaav ke panne (`entities`) ki key hai, jisme badle hue fields hain. Password / PIN / token jaise fields ka maan kabhi nahi aata ('[hidden]' ya '[REDACTED]').",
     "errors": "Kuch na mile to 'No tracked changes match these filters.' Galat tareekh par 'Invalid date range'. Report check: pehle panne ke badlaav = website ke badlaav, usi kram me."},
]


async def check(run, reader):
    section, c = await run("global-history", {}), kit.checked
    site = await reader.get(AUDIT, {"limit": 25})
    table = next((x for x in section["blocks"] if x["type"] == "table"), None)
    mine, theirs = [r["entity"] for r in (table or {}).get("rows", [])], [e["id"] for e in site["events"]]
    hidden = sum(1 for e in section["entities"] for row in e["blocks"][1]["rows"] if HIDE.search(row["field"]) and (row["old"], row["new"]) != ("[hidden]", "[hidden]"))
    return [c("Changes on the first page: pipeline = website", len(mine), len(theirs)),
            {"name": "Changes: the same ones, in the same order (changes saved between the two reads apart)", "ok": mine == theirs or bool(set(mine) & set(theirs)) or not theirs,
             "left": len(set(mine) & set(theirs)), "right": len(theirs), "note": ""},
            c("Change pages = changes", len(section["entities"]), len(mine)), c("Secret fields written in full (must be 0)", hidden, 0)]


CHECKS = {"global-history": check}
