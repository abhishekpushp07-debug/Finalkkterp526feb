"""One rule for the whole app: a site's status never hides its money.

An inactive site is closed for new photos only. Its bills, payments and ledgers stay in every
report and every company total; reports just show it last, under "Inactive sites".
"""
from feature_flags import flag_enabled

MONEY_FLAG = "SITE_INACTIVE_MONEY_COUNTED_V1"


def money_counted() -> bool:
    return flag_enabled(MONEY_FLAG)


def counted_sites(query: dict) -> dict:
    """Site query for money reads. Flag off = the old behaviour (active sites only)."""
    return query if money_counted() else {**query, "status": "active"}


def is_active(site: dict) -> bool:
    return (site.get("status") or "active") == "active"
