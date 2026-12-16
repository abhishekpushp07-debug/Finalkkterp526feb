"""The seven Kharch heads every company starts with (owner choice), as the company's first save will make them: fixed ids, so the
Daily Kharch / Wallet Spend form can offer them before that save (R-BUG-491) and the save makes exactly those (nothing is saved by a view)."""
from uuid import NAMESPACE_URL, uuid5

from deps import db


def only(name: str) -> dict:
    from daily_kharch import PAYMENT, name_key
    return {"individual_only": True, "show_in_wallet": True, "show_in_daily_kharch": False} if name_key(name) == name_key(PAYMENT) else {}


async def unmade_defaults(cid: str) -> tuple[list[dict], list[dict]]:
    """(owner-made heads to adopt, defaults not made yet)."""
    from daily_kharch import DEFAULTS, name_key, stamp
    rows = await db.expense_categories.find({"company_id": cid}, {"_id": 0, "id": 1, "name": 1, "kharch_default": 1}).to_list(None)
    ids, by_key, now, adopt, make = {r["id"] for r in rows}, {name_key(r.get("name")): r for r in rows}, stamp(), [], []
    for name in DEFAULTS:
        did, found = str(uuid5(NAMESPACE_URL, f"sitepe:{cid}:kharch:{name_key(name)}")), by_key.get(name_key(name))
        if did in ids or (found and found.get("kharch_default")):
            continue
        (adopt if found else make).append(found or {"id": did, "company_id": cid, "name": name, "name_key": name_key(name), "code": None, "parent_id": None,
               "is_reimbursable": False, "requires_approval": False, "gl_code": None, "status": "active", "show_in_wallet": True, "show_in_daily_kharch": True,
               "individual_only": False, "kharch_default": True, "created_by": "system", "created_at": now, "updated_at": now, **only(name)})
    return adopt, make
