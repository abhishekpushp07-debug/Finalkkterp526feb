"""Guide 5.0 / App Phase 1: Masters on the phone (see, search, add, change, band / chalu, delete) through the website's own addresses, as the
signed-in person: the website's rights, checks, refusal words and company / site separation; history says "App se". A change, band / chalu or
delete is refused when anyone changed that master after the phone read it (stamp). Nothing is saved offline; nothing is calculated here."""
import functools
import hashlib
import json
import re
from pathlib import Path

from fastapi import HTTPException

from .create import KEY, refusal
from .inner import fail

CHANGED = "Kisi ne badal diya — dobara kholiye"
GONE = "Yeh master ab list me nahi hai — list dobara kholiye"


def M(key, name, step, base, coll, place, website, rows, paging="all", one=None, change=True, delete=False, status=False, search=None,
      filters=(), fixed=None, keep=None, owner_only=False, need=(), words=None):
    """One master. rows = the website answer's list key; paging: all (the website sends the whole list) | cursor | page; one = the website's
    own address for one row; fixed = values the website's own screen always sends (Services = item categories of kind 'service');
    keep = which rows of the website list belong here; need = masters that must exist first (the website's order bar)."""
    return {"key": key, "name": name, "step": step, "base": base, "coll": coll, "place": place, "website": website, "rows": rows,
            "paging": paging, "one": one, "change": change, "delete": delete, "status": status, "search": search, "filters": list(filters),
            "fixed": fixed or {}, "keep": keep, "owner_only": owner_only, "need": list(need), "words": words or ("name", "code")}


DATA = "Settings → Data Masters"
KINDS = {m["key"]: m for m in (
    M("unit", "Units", 1, "/api/masters/units", "units", f"{DATA} → Units", "/settings/masters (tab Units)", "units", delete=True, search="search",
      filters=("unit_type", "category_id", "include_inactive"), words=("name", "symbol")),
    M("item-category", "Item Categories", 2, "/api/masters/item-categories", "item_categories", f"{DATA} → Item Categories",
      "/settings/masters (tab Item Categories)", "categories", delete=True, status=True, filters=("parent_id", "include_inactive"),
      keep=lambda r: r.get("kind") != "service", need=("unit",)),
    M("service", "Services", 2, "/api/masters/item-categories", "item_categories", f"{DATA} → Services", "/settings/masters (tab Services)",
      "categories", delete=True, status=True, fixed={"kind": "service"}, keep=lambda r: r.get("kind") == "service", need=("unit",)),
    M("item", "Items", 3, "/api/items", "items", "Settings → Items", "/settings/items", "data", paging="cursor", status=True, search="search",
      filters=("category_id", "sort_by", "sort_dir"), need=("item-category",)),
    M("party", "Parties", 4, "/api/parties", "parties", "Settings → Parties", "/settings/parties", "data", paging="cursor", one="/api/parties/{id}",
      status=True, search="search", filters=("party_type", "status", "sort_by", "sort_dir"), need=("item",)),
    M("kharch-category", "Kharch Categories", 0, "/api/masters/expense-categories", "expense_categories", f"{DATA} → Expense Categories",
      "/settings/masters (tab Expense Categories)", "categories", delete=True, status=True, filters=("include_inactive",)),
    M("vehicle", "Vehicles", 0, "/api/masters/vehicles", "vehicles", f"{DATA} → Vehicles", "/settings/masters (tab Vehicles)", "vehicles",
      delete=True, status=True, search="search", filters=("vehicle_type", "owner_type"), words=("vehicle_no", "vehicle_type")),
    M("labour-category", "Labour Categories", 0, "/api/masters/labour-categories", "labour_categories", f"{DATA} → Labour",
      "/settings/masters (tab Labour)", "categories", delete=True, status=True),
    M("equipment", "Equipment", 0, "/api/masters/equipment", "equipment", f"{DATA} → Equipment", "/settings/masters (tab Equipment)", "equipment",
      delete=True, status=True, filters=("equipment_type", "site_id")),
    M("hsn-code", "HSN Codes", 0, "/api/masters/hsn-codes", "hsn_codes", f"{DATA} → HSN Codes", "/settings/masters (tab HSN Codes)", "hsn_codes",
      delete=True, search="search", words=("code", "description")),
    M("bg-purpose", "BG Purposes", 0, "/api/masters/bg-purposes", "bg_purposes", f"{DATA} → BG Purposes", "/settings/masters (tab BG Purposes)",
      "purposes", delete=True, words=("name",)),
    M("site-work", "Site Works", 0, "/api/masters/site-works", "site_works", f"{DATA} → Site Works", "/settings/masters (tab Site Works)",
      "works", delete=True, filters=("site_id",), need=("site", "unit")),
    M("client-company", "Client Companies", 0, "/api/client-portal/clients", "client_companies", f"{DATA} → Client Companies (Owner)",
      "/settings/masters (tab Client Companies)", "clients", owner_only=True, words=("name", "portal_name")),
    M("project", "Projects", 0, "/api/projects", "projects", "Settings → Projects", "/settings/projects", "projects", paging="page", status=True,
      search="search"),
    M("site", "Sites", 0, "/api/sites", "sites", "Settings → Sites", "/settings/sites", "sites", paging="page", status=True, search="search",
      filters=("project_id", "status", "include_inactive"), need=("project",)),
    M("bank-account", "Bank Master (company accounts)", 0, "/api/bank-accounts", "bank_accounts", "Settings → Bank Accounts", "/settings/banks",
      "accounts", paging="page", status=True, words=("bank_name", "account_name")),
    M("site-party", "Site ↔ Party links", 0, "/api/masters/site-party-mappings", "site_party_mappings", "Settings → Parties → Sites",
      "/settings/parties (party → sites)", "mappings", change=False, delete=True, filters=("site_id", "party_id"), need=("site", "party"),
      words=("site_name", "party_name")),
)}
ORDER = ["unit", "item-category", "service", "item", "party"]   # Masters ka kram: each step opens after the one before it has a master


def kind_of(key):
    kind = KINDS.get(key)
    if not kind:
        raise HTTPException(404, "No such master")
    return kind


@functools.lru_cache(maxsize=1)
def _policies():
    """access_control/route_policies.json by method + address with its {names} blanked (the website's own route names do not matter here)."""
    raw = json.loads((Path(__file__).resolve().parents[1] / "access_control" / "route_policies.json").read_text())
    return {re.sub(r"\{[^}]+\}", "{}", key): value for key, value in raw.items()}


def right(user, method, path):
    """The website's own right for this address (access_control/route_policies.json): None = no right needed beyond sign-in."""
    policy = _policies().get(re.sub(r"\{[^}]+\}", "{}", f"{method} {path}"))
    if not policy or not policy.get("permission"):
        return None, True
    keys = set(user.get("permission_keys") or [])
    names = [policy.get("permission"), *(policy.get("legacy_permissions") or [])]
    ok = bool(user.get("is_owner") or user.get("is_super_admin") or any(n in keys for n in names if n))
    return policy.get("permission"), ok


def paths(kind):
    base = kind["base"]
    one = f"{base}/{{id}}"
    out = {"see": ("GET", base), "add": ("POST", base)}
    if kind["change"]:
        out["change"] = ("PUT", one)
    if kind["delete"]:
        out["delete"] = ("DELETE", one)
    if kind["status"]:
        out["status"] = ("PATCH", f"{one}/status")
    return out


def can(user, kind):
    if kind["owner_only"] and not (user.get("is_owner") or user.get("is_super_admin")):
        return {action: False for action in paths(kind)}
    return {action: right(user, method, path)[1] for action, (method, path) in paths(kind).items()}


def write_paths():
    """Every master save address a linked phone may reach through this door (writes.allowed)."""
    out = []
    for kind in KINDS.values():
        for action, (method, path) in paths(kind).items():
            if action != "see":
                out.append((method, re.compile(re.sub(r"\{[a-z_]+\}", "[^/]+", path))))
    return out + [("POST", re.compile(r"/api/parties/[^/]+/bank-accounts"))]


def public(user, kind, schemas):
    method, path = paths(kind)["add"]
    return {"key": kind["key"], "name": kind["name"], "step": kind["step"], "need": kind["need"], "website_place": kind["place"],
            "website": kind["website"], "paging": kind["paging"], "search": bool(kind["search"]) or kind["paging"] == "all",
            "filters": kind["filters"], "can": can(user, kind), "fixed": kind["fixed"], "right": {a: right(user, m, p)[0] for a, (m, p) in paths(kind).items()},
            "fields": schemas.get(f"{method} {path}") or [], "delete_means": "delete" if kind["delete"] else ("band" if kind["status"] else None)}


def catalog(user, schemas):
    return {"order": ORDER, "masters": [public(user, k, schemas) for k in KINDS.values()],
            "rules": {"conflict": CHANGED, "offline": False, "history": "App se", "lock": "Emergency Lock / Unlink: every master call is refused at once"}}


def stamp(doc):
    """The master's own saved form, as one short code: any change by anyone after the phone read it gives another code."""
    doc = {k: v for k, v in (doc or {}).items() if k != "_id"}
    return hashlib.sha256(json.dumps(doc, sort_keys=True, default=str).encode()).hexdigest()[:24]


async def stamps(kind, user, ids):
    from deps import raw_db
    docs = await raw_db[kind["coll"]].find({"company_id": user["company_id"], "id": {"$in": list(ids)}}).to_list(len(ids) or 1)
    return {d["id"]: stamp(d) for d in docs}


def _own_sites(user, key):
    """Site <-> Party links of a site-limited person: only his own sites (None = every site)."""
    if key != "site-party":
        return None
    from transaction_queries import site_scope
    return (site_scope(user).get("site_id") or {}).get("$in")


def _site_ok(user, key, site_id):
    sites = _own_sites(user, key)
    if sites is not None and site_id not in sites:
        raise HTTPException(403, "You don't have access to this site")


def _match(row, words, q):
    q = q.lower()
    return any(q in str(row.get(w) or "").lower() for w in words)


async def rows(reader, user, key, query):
    """One page of a master's list, the website's own rows and order, each with its `stamp`."""
    kind = kind_of(key)
    if kind["owner_only"] and not (user.get("is_owner") or user.get("is_super_admin")):
        raise HTTPException(403, "Yeh master sirf Owner ke liye hai")
    limit = max(1, min(int(query.get("limit") or 50), 200))
    q = (query.get("q") or "").strip()
    params = {f: query.get(f) for f in kind["filters"] if query.get(f) not in (None, "")}
    if params.get("site_id"):
        _site_ok(user, key, params["site_id"])
    if kind["search"] and q:
        params[kind["search"]] = q
    cursor = query.get("cursor") or ""
    if kind["paging"] == "cursor":
        data = await reader.get(kind["base"], {**params, "limit": limit, **({"cursor": cursor} if cursor else {})})
        found, page = data.get(kind["rows"]) or [], data.get("page") or {}
        nxt, total = page.get("next_cursor"), page.get("total_count")
    elif kind["paging"] == "page":
        number = int(cursor or 1)
        data = await reader.get(kind["base"], {**params, "page": number, "limit": limit})
        found, total = data.get(kind["rows"]) or [], data.get("total")
        nxt = str(number + 1) if total is not None and number * limit < total else None
    else:
        data = await reader.get(kind["base"], params)
        everything = [r for r in (data.get(kind["rows"]) or []) if not kind["keep"] or kind["keep"](r)]
        if (sites := _own_sites(user, key)) is not None:   # a site-limited person sees only his own sites' links
            everything = [r for r in everything if r.get("site_id") in sites]
        if q and not kind["search"]:
            everything = [r for r in everything if _match(r, kind["words"], q)]
        start = int(cursor or 0)
        found, total = everything[start:start + limit], len(everything)
        nxt = str(start + limit) if start + limit < total else None
    if kind["keep"] and kind["paging"] != "all":
        found = [r for r in found if kind["keep"](r)]

    marks = await stamps(kind, user, [r["id"] for r in found if r.get("id")])
    return {"master": key, "rows": [{**r, "stamp": marks.get(r.get("id"))} for r in found], "next": nxt, "total": total,
            "can": can(user, kind)}


async def _current(kind, user, row_id):
    from deps import raw_db
    doc = await raw_db[kind["coll"]].find_one({"company_id": user["company_id"], "id": row_id})
    if not doc or doc.get("status") == "deleted":
        raise HTTPException(404, GONE)
    return doc


def _key(save_key):
    if not save_key or not KEY.match(save_key):
        raise HTTPException(400, "Idempotency-Key header: one new key per change (8-100 letters / digits), sent again unchanged on a retry")
    return save_key


def _answer(response, message):
    if response.status_code == 200:
        return {"ok": True, "message": message, "result": response.json()}
    out = refusal(response)
    out.pop("preview", None)
    return out


async def add(reader, user, key, values, save_key):
    kind = kind_of(key)
    method, path = paths(kind)["add"]
    if kind["owner_only"] and not (user.get("is_owner") or user.get("is_super_admin")):
        raise HTTPException(403, "Yeh master sirf Owner ke liye hai")
    if key == "site-party":
        _site_ok(user, key, (values or {}).get("site_id"))
    response = await reader.write(method, path, {**(values or {}), **kind["fixed"]}, key=f"app:master:{key}:{_key(save_key)}")
    return _answer(response, f"{kind['name']}: naya jud gaya")


async def _guarded(reader, user, key, row_id, action, seen, save_key, body=None):
    kind = kind_of(key)
    if action not in paths(kind):
        words = {"change": "badalna", "delete": "delete", "status": "band / chalu"}[action]
        raise HTTPException(405, f"{kind['name']} me {words} website par bhi nahi hota" + (" — 'Band karo' kijiye" if action == "delete" and kind["status"] else ""))
    if kind["owner_only"] and not (user.get("is_owner") or user.get("is_super_admin")):
        raise HTTPException(403, "Yeh master sirf Owner ke liye hai")
    doc = await _current(kind, user, row_id)
    if key == "site-party":
        _site_ok(user, key, doc.get("site_id"))
    if not seen or stamp(doc) != seen:
        raise HTTPException(409, CHANGED)
    method, path = paths(kind)[action]
    path = re.sub(r"\{[a-z_]+\}", row_id, path)
    response = await reader.write(method, path, body if body is not None else ({} if method != "DELETE" else None),
                                  key=f"app:master:{key}:{action}:{_key(save_key)}")
    done = {"change": "badal gaya", "delete": "delete ho gaya", "status": "ka status badal gaya"}[action]
    return _answer(response, f"{kind['name']}: {done}")


async def change(reader, user, key, row_id, values, seen, save_key):
    kind = kind_of(key)
    return await _guarded(reader, user, key, row_id, "change", seen, save_key, {**(values or {}), **kind["fixed"]})


async def delete(reader, user, key, row_id, seen, save_key):
    return await _guarded(reader, user, key, row_id, "delete", seen, save_key)


async def toggle(reader, user, key, row_id, seen, save_key):
    return await _guarded(reader, user, key, row_id, "status", seen, save_key, {})


async def party_banks(reader, user, party_id):
    """A party's own bank accounts (Parties → party → Bank accounts), account numbers as the website shows them."""
    return await reader.get(f"/api/parties/{party_id}/bank-accounts")


async def add_party_bank(reader, user, party_id, values, save_key):
    response = await reader.write("POST", f"/api/parties/{party_id}/bank-accounts", values or {}, key=f"app:master:party-bank:{_key(save_key)}")
    return _answer(response, "Party ka bank account jud gaya")


def raise_for(response):
    fail(response)
