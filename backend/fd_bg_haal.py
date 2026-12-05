"""Where a FD / BG stands today ("Abhi ka haal"): running with days left, marked to be broken, past its date, or closed.
It only reads: no status, balance or money is changed by it."""
from datetime import date, datetime

from control_sources import IST, today_ist
from supplier_settlement import money

SOON_DAYS = 30
CLOSED_WORD = {"MATURED": "Matured", "BROKEN": "Broken", "CLOSED": "Closed", "EXPIRED": "Expired", "CLAIMED": "Claimed"}


def closed_day(record):
    """The India date a record was closed on (a BG keeps only a UTC timestamp)."""
    if record.get("close_date") or not record.get("closed_at"):
        return record.get("close_date")
    try:
        return datetime.fromisoformat(record["closed_at"]).astimezone(IST).date().isoformat()
    except ValueError:
        return record["closed_at"][:10]


def haal(record, end_field, today=None):
    """state = ongoing | to_be_broken | overdue | closed; days = days left to the end date (negative once it has passed)."""
    today = today or today_ist()
    end = record.get(end_field)
    if record.get("status") != "ACTIVE":
        return {"state": "closed", "word": CLOSED_WORD.get(record.get("status"), str(record.get("status") or "Closed").title()),
                "date": closed_day(record), "days": None, "soon": False, "marked": False}
    days = (date.fromisoformat(end) - date.fromisoformat(today)).days if end else None
    marked = record.get("break_intent") == "to_be_broken"
    # A date that has passed is a fact and comes first; "to be broken" is the owner's plan.
    state = "overdue" if days is not None and days < 0 else "to_be_broken" if marked else "ongoing"
    return {"state": state, "word": None, "date": record.get("break_date") if state == "to_be_broken" else end, "days": days,
            "soon": days is not None and 0 <= days <= SOON_DAYS, "marked": marked}


def remaining(fd):
    """Principal still lying in a FD."""
    return fd.get("principal_remaining") if fd.get("principal_remaining") is not None else fd.get("principal_amount") or 0


def fd_money(fd, liens, hidden=False):
    """Held behind running BGs and free amount of a running FD. A record-only FD has no funded money; a hidden link is not disclosed."""
    if fd.get("status") != "ACTIVE" or fd.get("funding_basis") == "record_only" or hidden or fd.get("checked_status") == "rejected":
        return {"held": None, "free": None}
    held = money(sum(lien if lien is not None else fd.get("principal_amount") or 0 for lien in liens))
    return {"held": held, "free": money(remaining(fd) - held)}


def watch(fds, bgs, today=None):
    """The strip above the lists: running records that end within 30 days, and those whose date has already passed."""
    fd_now = [haal(f, "maturity_date", today) for f in fds if f.get("status") == "ACTIVE"]
    bg_now = [haal(b, "expiry_date", today) for b in bgs if b.get("status") == "ACTIVE"]
    count = lambda rows, test: len([r for r in rows if test(r)])  # noqa: E731
    return {"days": SOON_DAYS, "fd_soon": count(fd_now, lambda r: r["soon"]), "bg_soon": count(bg_now, lambda r: r["soon"]),
            "fd_overdue": count(fd_now, lambda r: r["state"] == "overdue"), "bg_overdue": count(bg_now, lambda r: r["state"] == "overdue")}


def card_block(fds, bgs):
    """The "FD / BG (sirf jaankari)" block of one Current Status card, from its running records (each carries "haal").
    A record-only FD is counted but its money is not added. Held / free are not disclosed when a link sits on a site the user cannot see."""
    funded = [f for f in fds if f.get("funding_basis") != "record_only"]
    disclosed = all(f["haal"]["held"] is not None for f in funded)
    tests = {"to_be_broken": lambda h: h["marked"], "soon": lambda h: h["soon"], "overdue": lambda h: h["state"] == "overdue"}
    block = {"fd": {"count": len(fds), "record_only": len(fds) - len(funded), "amount": money(sum(remaining(f) for f in funded)),
                    "held": money(sum(f["haal"]["held"] for f in funded)) if disclosed else None,
                    "free": money(sum(f["haal"]["free"] for f in funded)) if disclosed else None},
             "bg": {"count": len(bgs), "amount": money(sum(b.get("bg_amount") or 0 for b in bgs))}}
    for key, test in tests.items():
        block[key] = {"fd": len([f for f in fds if test(f["haal"])]), "bg": len([b for b in bgs if test(b["haal"])])}
    return block
