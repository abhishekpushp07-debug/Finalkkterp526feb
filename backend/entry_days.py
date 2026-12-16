"""Phase 2 (Owner 2026-12-16): the entry-day box of a form, for the phone's Create forms: the allowed days (entry_window), the one-tap chips
and the website's own words. Nothing here decides a save; entry_window.py does, on the server."""
from datetime import timedelta

from entry_window import ENTRY_DATES, refusal, today, too_old, window

CHIPS = (("Aaj", 0), ("Kal", 1), ("Parson", 2), ("3 din pehle", 3))


def day_box(user: dict) -> dict:
    """Phase 2 (phone Create forms): the allowed days of an entry-day box, its one-tap chips and the website's own words."""
    now = today()
    return {**window(user), "chips": [{"label": label, "day": (now - timedelta(days=n)).isoformat()} for label, n in CHIPS],
            "hint": "Yeh entry {n} din purani tareekh par jayegi", "outside": refusal().detail}


def with_days(user: dict, path: str, fields: list) -> list:
    """A form's boxes; its entry-day box also carries `days` (day_box). The form's own box dicts are never changed."""
    names = ENTRY_DATES.get(("POST", path)) or ()
    box = day_box(user) if names else None
    return [{**f, "days": box} if f["key"] in names else f for f in fields]


def refused(user: dict, path: str, body: dict) -> list:
    """A phone form's body before it is sent: the window's own words when its entry day is too old (Jaanch says what Save would)."""
    return [refusal().detail] if too_old(user, "POST", path, {"body": body}) else []
