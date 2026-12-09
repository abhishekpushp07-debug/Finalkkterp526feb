"""What a CA may look at: the period and sites the Owner shared. A normal person has no lens."""
from fastapi import HTTPException

from ledger_periods import validate_period

VIEW, EXPORT = "finance.audit_book.view", "finance.audit_book.export"
# The only API a CA-only sign-in may call (access_control.guard).
CA_PATHS = ("/api/auth/", "/api/audit-book", "/api/ca-book", "/api/access-control/me")


def make(date_from, date_to, site_ids, download):
    return {"date_from": date_from, "date_to": date_to, "site_ids": list(site_ids or []), "download": bool(download)}


def of_user(user):
    if not user.get("ca_only"):
        return None
    shared = user.get("ca_access") or {}
    return make(shared.get("date_from"), shared.get("date_to"), shared.get("site_ids"), shared.get("download", True))


def apply(lens, start, end, site_ids):
    """The period and sites to read: untouched for a normal person, kept inside the shared ones for a CA."""
    if not lens:
        return start, end, site_ids
    if not lens["date_from"] or not lens["date_to"]:
        raise HTTPException(403, "The Owner has not shared any period with you yet")
    start, end = start or lens["date_from"], end or lens["date_to"]
    validate_period(start, end)
    if start < lens["date_from"] or end > lens["date_to"]:
        raise HTTPException(403, "These dates are outside the period the Owner shared with you")
    if lens["site_ids"]:
        if site_ids and not set(site_ids) <= set(lens["site_ids"]):
            raise HTTPException(403, "This site was not shared with you")
        site_ids = site_ids or lens["site_ids"]
    return start, end, site_ids


def guest(share):
    """The reader behind a secret link: no account, only the Audit rights the link carries."""
    return {"id": f"ca-share:{share['id']}", "name": share.get("label") or "CA", "company_id": share["company_id"], "is_owner": False, "is_admin": False,
            "is_super_admin": False, "assigned_site_ids": [], "permission_keys": [VIEW, *([EXPORT] if share.get("download") else [])], "ca_guest": True,
            "ca_lens": make(share.get("date_from"), share.get("date_to"), share.get("site_ids"), share.get("download"))}


def of_any(user):
    """The lens of a secret-link guest or of a CA-only sign-in; None for a normal person."""
    return user.get("ca_lens") or of_user(user)
