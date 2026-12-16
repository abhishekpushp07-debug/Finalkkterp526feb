"""Phase 2 (Owner 2026-12-16): the entry-day box of a form for the phone (allowed days, one-tap chips, the website's words; Jaanch = Save); entry_window.py decides."""
from datetime import timedelta

from entry_window import ENTRY_DATES, refusal, today, too_old, window

CHIPS = (("Aaj", 0), ("Kal", 1), ("Parson", 2), ("3 din pehle", 3))


def day_box(user: dict) -> dict:
    return {**window(user), "chips": [{"label": label, "day": (today() - timedelta(days=n)).isoformat()} for label, n in CHIPS],
            "hint": "Yeh entry {n} din purani tareekh par jayegi", "outside": refusal().detail}


def with_days(user: dict, path: str, fields: list) -> list:
    return [{**f, "days": day_box(user)} if f["key"] in (ENTRY_DATES.get(("POST", path)) or ()) else f for f in fields]


def refused(user: dict, path: str, body: dict) -> list:
    return [refusal().detail] if too_old(user, "POST", path, {"body": body}) else []


def checked_day(user: dict, path: str, day: str) -> str:
    """An entry day taken from elsewhere (a transfer completed in one tap is received on its own day): the same window and words."""
    if refused(user, path, dict.fromkeys(ENTRY_DATES.get(("POST", path), ()), day)):
        raise refusal()
    return day
