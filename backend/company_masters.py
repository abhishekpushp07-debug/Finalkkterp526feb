"""A company's system masters (party / bill / payment types, Tax Office, BG purposes, Kharch heads, Checking start): made at sign-up and on its first save, never by a view."""
from deps import raw_db

_READY: set[str] = set()


async def ready(cid: str) -> None:
    """Once per server process and company; every maker below only adds what is missing."""
    if cid in _READY:
        return
    import checking_types
    import daily_kharch
    from access_control.service import ensure_roles
    from fd_bg_changes import ensure_purposes
    from routers.bill_types import ensure_bill_type_defaults
    from routers.payment_types import ensure_payment_types
    from tax_office import ensure_tax_office
    await ensure_roles(raw_db, cid)
    await ensure_tax_office(cid)   # the normal party types first, then the Tax Office type and its two offices
    for make in (ensure_bill_type_defaults, ensure_payment_types, ensure_purposes, daily_kharch.ensure_defaults):
        await make(cid)
    await checking_types.go_live(cid, stamp=True)
    _READY.add(cid)


async def on_save(cid: str, context: dict) -> None:
    """Only an allowed save (the route guard has passed it) makes the masters; views and exports, even sent as POST, never do."""
    from access_control.catalog import POLICIES
    policy = POLICIES.get((context.get("method"), context.get("route_template"))) or {}
    if context.get("method") not in ("GET", "HEAD") and policy.get("kind") == "business" and policy.get("action") not in ("view", "export"):
        await ready(cid)
