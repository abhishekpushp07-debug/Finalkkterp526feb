"""A company's system masters (party / bill / payment types, Tax Office, BG purposes, Kharch heads, Checking start): made at sign-up and inside
the company's first save (company lock held, save journal on: made with that save, undone with it), never by a view (R-BUG-477/483)."""
from deps import raw_db

_READY: set[str] = set()
_MADE: dict[str, str] = {}   # company -> the save that made (or found) its masters on this server; ready once that save has committed


async def ready(cid: str) -> None:
    """Once per server process and company; every maker only adds what is missing."""
    if cid in _READY:
        return
    from business_commands.context import active_journal, request_context
    journal = active_journal.get()
    if journal is not None and quiet(request_context.get() or {}):
        return
    made_by = _MADE.pop(cid, None)
    if made_by and ((await raw_db.business_commands.find_one({"_id": made_by}, {"state": 1})) or {}).get("state") == "succeeded":
        _READY.add(cid)
        return
    await make(cid, journal is not None)
    if journal is None:
        _READY.add(cid)   # sign-up / sign-in: written as it goes
    else:
        _MADE[cid] = journal.command_id


def quiet(context: dict) -> bool:
    """R-BUG-490: a Checking review clock, or a view / export sent as POST: kept safe as a command, but it makes no master."""
    from access_control.catalog import POLICIES
    template = context.get("route_template") or ""
    return (POLICIES.get((context.get("method"), template)) or {}).get("action") in ("view", "export") or template.endswith("/{entry_id}/open")


async def make(cid: str, in_save: bool) -> None:
    import checking_types
    import daily_kharch
    import tax_office
    from access_control.service import ensure_roles
    from deps import db
    from fd_bg_changes import ensure_purposes
    from routers.bill_types import ensure_bill_type_defaults
    from routers.payment_types import ensure_payment_types
    tax_office._READY.discard(cid)   # a save that was undone took its offices with it
    await ensure_roles(db if in_save else raw_db, cid)   # inside a save: journaled like every other write of it
    await tax_office.ensure_tax_office(cid)   # the normal party types first, then the Tax Office type and its two offices
    for maker in (ensure_bill_type_defaults, ensure_payment_types, ensure_purposes, daily_kharch.ensure_defaults):
        await maker(cid)
    await checking_types.go_live(cid, stamp=True)
