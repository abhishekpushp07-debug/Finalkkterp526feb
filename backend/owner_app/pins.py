"""5.6 (Owner: "Report Pin Karna"): each person pins up to MOST phone reports (and दिखाओ forms) to the top of Home; their own choice, not
business data (one row per person in owner_app_pins). A pin whose right is gone is hidden, not deleted, and comes back with the right;
a new list keeps hidden ones behind it only while all fit in MOST, so a pin that comes back is always shown (R-BUG-646); [] clears all."""
from datetime import UTC, datetime

from fastapi import HTTPException

from deps import raw_db

from . import first50, registry

PINS = raw_db.owner_app_pins
MOST = 8


def mine_now(user: dict, ids: list) -> list[str]:
    """The pins this person may open today, in pin order."""
    phone = {*first50.PHONE, *first50.FORMS}
    return [r for r in ids if r in phone and (spec := registry.REPORTS.get(r)) and spec.get("read") and registry.allowed(user, spec)]


async def stored(user: dict) -> list[str]:
    row = await PINS.find_one({"_id": f"{user['company_id']}:{user['id']}"}, {"_id": 0, "pins": 1}) or {}
    return (row.get("pins") or [])[:MOST]   # R-BUG-646: a list saved before the room rule never keeps a 9th behind the 8


async def pinned(user: dict) -> dict:
    """The catalog's `pinned`: the person's pins as report rows (the same rows as the catalog), and the most allowed."""
    shown = mine_now(user, await stored(user))[:MOST]   # R-BUG-620: a hidden pin that comes back never makes it more than MOST
    return {"most": MOST, "reports": [registry.public(registry.REPORTS[r], user) for r in shown]}


async def save(user: dict, ids: object) -> dict:
    """The app's new pin list (order = order on Home). Every pin must be a phone report this person may open; at most MOST."""
    if not isinstance(ids, list) or not all(isinstance(r, str) for r in ids):
        raise HTTPException(400, "pins: report ids ki list bhejiye.")
    wanted = list(dict.fromkeys(ids))
    if len(wanted) > MOST:
        raise HTTPException(400, f"Zyada se zyada {MOST} reports pin ho sakti hain.")
    if bad := [r for r in wanted if r not in mine_now(user, wanted)]:   # W-53: no right = 403 (as every report), not a phone report = 400
        phone = bad[0] in {*first50.PHONE, *first50.FORMS} and registry.REPORTS.get(bad[0], {}).get("read")
        raise HTTPException(403 if phone else 400, f"Is report ka haq aapke paas nahi: {bad[0]}" if phone else f"Yeh report phone par nahi hai: {bad[0]}")
    old = await stored(user)
    hidden = [r for r in old if r not in wanted and r not in mine_now(user, old)][:MOST - len(wanted)] if wanted else []   # R-BUG-657: empty = all gone
    await PINS.update_one({"_id": f"{user['company_id']}:{user['id']}"}, {"$set": {
        "company_id": user["company_id"], "user_id": user["id"], "pins": wanted + hidden, "updated_at": datetime.now(UTC).isoformat()}}, upsert=True)
    return await pinned(user)
