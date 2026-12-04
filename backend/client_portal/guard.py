"""Wall 3 and 4: every page is looked at before it goes to a client.
Our staff who are not the client's are written "Other staff" (the amount stays); internal columns (remarks, who made / checked,
Checking, phone, PAN, bank, photos) are taken out; a site outside the client's is a leak (except inside a site transfer line)."""
import re

from deps import raw_db

OTHER = "Other staff"
HIDDEN = re.compile(r"remark|narration|\bnote|^note|created_by|entered_by|made_by|maker|updated_by|edited|check(ed|er|ing)|verif|reject|approv|flag|opinion|photo|attach"
                    r"|image|url|phone|mobile|^pan$|\bpan\b|aadh|account_no|account_number|ifsc|upi|history", re.IGNORECASE)
TRANSFER_TITLES = ("Site transfer", "Wallet se wallet transfer")
TRANSFER_FIELDS = {"transfer_kharcha", "transfer_income"}
UUIDS = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.IGNORECASE)
PII = [(re.compile(r"(?<![\w/])(?:\+?91[\s-]?)?[6-9]\d{9}(?![\w/])"), "••••"), (re.compile(r"(?<![\w/])\d{4}\s?\d{4}\s?\d{4}(?![\w/])"), "••••"),
       (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "••••"), (re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"), "••••")]


def norm(text):
    return " ".join(str(text or "").lower().split())


def names_re(names, shortest=3):
    words = sorted({n.strip() for n in names if n and len(n.strip()) >= shortest}, key=len, reverse=True)
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(w) for w in words) + r")(?!\w)", re.IGNORECASE) if words else None


def hidden(text):
    return bool(text) and bool(HIDDEN.search(str(text)))


class Lens:
    """What one client may not see: our other sites, and the names of our people who are not the client's."""

    def __init__(self, own_sites, outside, staff, opened):
        self.own, self.opened = set(own_sites), set(opened)
        self.out_ids = {s["id"] for s in outside}
        self.out_exact = {norm(s["name"]) for s in outside if s.get("name")}
        self.out_re = names_re([s["name"] for s in outside], shortest=8)
        self.staff_re = names_re(staff)


async def lens_for(cid, client_id, own_sites, opened):
    sites, users, parties, wallets = await raw_db.sites.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1}).to_list(None), \
        await raw_db.users.distinct("name", {"company_id": cid}), \
        await raw_db.parties.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "party_type": 1, "client_company_id": 1}).to_list(None), \
        await raw_db.roznamcha_wallets.find({"company_id": cid, "wallet_type": {"$ne": "OFFICE"}}, {"_id": 0, "name": 1, "owner_name": 1, "owner_id": 1}).to_list(None)
    own = set(own_sites)
    mine = {p["id"] for p in parties if p.get("client_company_id") == client_id}
    shown = {norm(p["name"]) for p in parties if p["id"] in mine} | {norm(s["name"]) for s in sites if s["id"] in own}
    people = set(users) | {p["name"] for p in parties if p.get("party_type") == "staff" and p["id"] not in mine}
    people |= {n for w in wallets if w.get("owner_id") not in mine for n in (w.get("name"), w.get("owner_name")) if n}
    shown |= {norm(s["name"]) for s in sites}  # a site wallet's owner is the site itself, not a person
    return Lens(own, [s for s in sites if s["id"] not in own], [n for n in people if norm(n) not in shown], opened)


def scrub(section, lens, transfer_ok=False):
    """(clean page, leaks). A leak = a site outside the client's in a place that is not a transfer line."""
    leaks = []

    def text(value, allow_out):
        if not isinstance(value, str) or not value:
            return value
        if not allow_out and (norm(value) in lens.out_exact or (lens.out_re and lens.out_re.search(value))):
            leaks.append(value[:120])
        if lens.out_ids and {m.lower() for m in UUIDS.findall(value)} & lens.out_ids:
            leaks.append("site id")
        value = lens.staff_re.sub(OTHER, value) if lens.staff_re else value
        for pattern, mask in PII:
            value = pattern.sub(mask, value)
        return value

    def link(value):
        if not isinstance(value, dict) or value.get("report") not in lens.opened:
            return None
        params = value.get("params") or {}
        if any({m.lower() for m in UUIDS.findall(str(v))} & lens.out_ids for v in params.values()):
            return None
        return {**value, "title": text(value.get("title"), True)}

    def table(node, allow):
        allow = allow or str(node.get("title") or "").startswith(TRANSFER_TITLES)
        cols = [c for c in node.get("columns") or [] if not hidden(c.get("key")) and not hidden(c.get("label"))]
        keep = {c["key"] for c in cols}

        def row(r):
            if not isinstance(r, dict):
                return r
            out = {k: walk(v, allow) for k, v in r.items() if k in keep}
            if r.get("_open") and link(r["_open"]):
                out["_open"] = link(r["_open"])
            return out
        return {**{k: walk(v, False) for k, v in node.items() if k not in ("columns", "rows", "total")},
                "columns": [{**c, "label": text(c.get("label"), True)} for c in cols], "rows": [row(r) for r in node.get("rows") or []],
                "total": row(node["total"]) if node.get("total") else node.get("total")}

    def walk(node, allow=False):
        if isinstance(node, str):
            return text(node, allow)
        if isinstance(node, list):
            return [walk(x, allow) for x in node]
        if not isinstance(node, dict):
            return node
        if node.get("type") == "table":
            return table(node, allow or transfer_ok)
        if node.get("type") == "facts":
            node = {**node, "items": [i for i in node.get("items") or [] if not hidden(i[0])]}
        out = {}
        for k, v in node.items():
            if k in ("_open", "open"):
                found = link(v)
                if found:
                    out[k] = found
            elif k not in ("sources",):
                out[k] = walk(v, allow)
        return out

    return walk(section, transfer_ok), leaks
