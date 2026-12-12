"""Global lists for the app's filters. Each list is the website's own list address, read as the signed-in person, 50 names at a time with search."""
from fastapi import HTTPException

DEFAULT, MOST = 50, 200


def _site(r):
    return {"id": r["id"], "name": r["name"], "inactive": r.get("status") == "inactive", "office": bool(r.get("is_office"))}


def _party(r):
    return {"id": r["id"], "name": r["name"], "type": r.get("party_type") or "other", "inactive": r.get("status") not in (None, "", "active")}


def _item(r):
    return {"id": r["id"], "name": r["name"], "unit": r.get("unit") or "", "category_id": r.get("category_id")}


def _bank(r):
    return {"id": r["id"], "name": " · ".join(x for x in (r.get("bank_name"), r.get("account_name")) if x), "kind": "bank",
            "inactive": r.get("status") not in (None, "", "active")}


def _wallet(r):
    return {"id": r["id"], "name": r["name"], "kind": "cash", "wallet_type": r.get("wallet_type"), "inactive": not r.get("active", True)}


# key: (name on screen, website address, rows key, how it pages, row maker, extra filters {ours: website's}, fixed params)
LISTS = {
    "sites": ("Sites", "/api/sites", "sites", "page", _site, {}, {}),
    "party-types": ("Individual types", "/api/party-types", "party_types", None,
                    lambda r: {"id": r["code"], "name": r.get("label") or r["code"], "inactive": not r.get("is_active", True)}, {}, {}),
    "parties": ("Individuals", "/api/parties", "data", "cursor", _party, {"type": "party_type"}, {}),
    "items": ("Items", "/api/items", "data", "cursor", _item, {"category_id": "category_id"}, {}),
    "item-categories": ("Item categories", "/api/masters/item-categories", "categories", None, lambda r: {"id": r["id"], "name": r["name"]}, {}, {}),
    "budget-heads": ("Budget heads", "/api/budget/categories", "categories", None,
                     lambda r: {"id": r["id"], "name": r["name"], "site_id": r.get("site_id"), "type": r.get("category_type")}, {}, {}),
    "bank-accounts": ("Bank accounts", "/api/bank-accounts", "accounts", "page", _bank, {}, {}),
    "cash-wallets": ("Cash wallets", "/api/roznamcha/wallets", "wallets", None, _wallet, {}, {}),
    "salary-staff": ("Salary staff", "/api/salary-v2/dropdown/staff", "staff", None,
                     lambda r: {"id": r["id"], "name": r["name"], "designation": r.get("designation") or ""}, {"site": "site_id"}, {}),
    "users": ("Staff / users", "/api/access-control/users", "users", "cursor",
              lambda r: {"id": r["id"], "name": r["name"], "owner": bool(r.get("is_owner")), "inactive": r.get("status") != "approved"}, {}, {}),
    # The pick-lists of the three source books: the website's own box (25 names, searched by the first letters of the name).
    "bank-book-banks": ("Bank accounts (Bank Book)", "/api/source-reports/bank-book/options", "banks", "prefix",
                        lambda r: {"id": r["id"], "name": r["bank_name"], "inactive": r.get("status") not in (None, "", "active")}, {}, {}),
    "loan-interest-loans": ("Loans (Loan & Interest)", "/api/source-reports/loan-interest/options", "loans", "prefix", lambda r: {"id": r["id"], "name": r["loan_name"]}, {}, {}),
    "site-cost-sites": ("Sites (Site Cost)", "/api/source-reports/site-cost/options", "sites", "prefix", lambda r: {"id": r["id"], "name": r["name"]}, {}, {}),
    "pc-officers": ("Govt officers (PC)", "/api/pc/officers", "officers", None,
                    lambda r: {"id": r["id"], "name": r["name"], "inactive": r.get("status") not in (None, "", "active")}, {}, {"include_inactive": "true"}),
    "income-sources": ("Other income sources", "/api/detailed-reports/filter-options/income-sources", "sources", None, lambda r: {"id": r, "name": r}, {}, {}),
    "modules": ("Modules (entry types)", "/api/checking/pending", "types", None, lambda r: {"id": r["key"], "name": r["label"]}, {}, {"light": "true"}),
}


OWN_SEARCH = {"sites"}   # paged website lists that search by themselves
CAP = {"users": 100}   # a website list that gives fewer names at a time than the pipeline's most


def index():
    return [{"key": key, "name": spec[0], "filters": sorted(spec[5]), "search": True} for key, spec in LISTS.items()]


def _limit(value, most=MOST):
    try:
        number = int(value or DEFAULT)
    except ValueError:
        raise HTTPException(400, "limit must be a number") from None
    return max(1, min(number, most))


async def read(reader, key, query):
    if key not in LISTS:
        raise HTTPException(404, "No such list")
    name, path, rows_key, paging, make, extra, fixed = LISTS[key]
    unknown = set(query) - {"search", "limit", "after", *extra}
    if unknown:
        raise HTTPException(400, f"Unknown list filter: {', '.join(sorted(unknown))}")
    search, limit, after = (query.get("search") or "").strip(), _limit(query.get("limit"), CAP.get(key, MOST)), query.get("after") or ""
    params = {**fixed, **{theirs: query.get(ours) for ours, theirs in extra.items()}}
    if paging == "cursor":
        body = await reader.get(path, {**params, "search": search, "limit": limit, "cursor": after})
        page = body.get("page") or {}
        nxt = page.get("next_cursor") or body.get("next_cursor")
        rows, total = body[rows_key], page.get("total_count")
    elif paging == "prefix":
        body = await reader.get(path, {**params, "search": search})
        rows, total, nxt = body[rows_key], None, None
        items = [make(r) for r in rows]
        return {"list": key, "name": name, "items": items, "total": None if body.get("has_more") else len(items), "next": None, "limit": 25, "search": search,
                "more_by_search": bool(body.get("has_more"))}
    elif paging == "page" and search and key not in OWN_SEARCH:
        # This website list has no search of its own: the whole list is read and searched here.
        rows, total, nxt = await _whole(reader, path, params, rows_key, search, limit, after)
    elif paging == "page":
        number = int(after) if after.isdigit() else 1
        body = await reader.get(path, {**params, "search": search, "page": number, "limit": limit})
        rows, total = body[rows_key], body.get("total")
        nxt = str(number + 1) if number * limit < (total or 0) else None
    else:
        body = await reader.get(path, params)
        rows, total, nxt = _cut(_found(body[rows_key], search), limit, after)
    items = [make(r) for r in rows]
    return {"list": key, "name": name, "items": items, "total": total if total is not None else (None if nxt else len(items)), "next": nxt, "limit": limit, "search": search}


def _found(rows, search):
    word = search.lower()
    return [r for r in rows if not word or word in (r.lower() if isinstance(r, str) else str(r.get("name") or r.get("label") or r.get("bank_name") or "").lower())
            or (isinstance(r, dict) and word in str(r.get("account_name") or "").lower())]


def _cut(rows, limit, after):
    start = int(after) if str(after).isdigit() else 0
    return rows[start:start + limit], len(rows), (str(start + limit) if start + limit < len(rows) else None)


async def _whole(reader, path, params, rows_key, search, limit, after):
    rows, number = [], 1
    while True:
        body = await reader.get(path, {**params, "page": number, "limit": 500})
        rows += body[rows_key]
        if number * 500 >= (body.get("total") or 0):
            break
        number += 1
    return _cut(_found(rows, search), limit, after)
