"""What every report of the pipeline shares: its filters (read, checked, said in words), paging, and the next-level link."""
import math
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from zoneinfo import ZoneInfo

from fastapi import HTTPException

from universal_book import (
    blocks as b,  # the same block words as the Universal Report: one drawing code in the app
)
from universal_book.filters import day_text

from . import lists

PAGE, MOST = 100, 500


def F(key, label, kind="text", lst=None, about="", choices=None, default=None, website=None, hidden=False, web=None):
    """One filter of a report. kind: multi | one | date | choice | text | number | flag. lst = the global list it is filled from.
    hidden = not a filter the person picks: the app sends it when a row / tile is opened (it comes inside `open`).
    web = how the website fills this filter, for the guide's "Global list check" (default: the whole global list / the report's own names)."""
    return {"key": key, "label": label, "kind": kind, "list": lst, "about": about, "choices": choices, "default": default,
            "website": website or label, "hidden": hidden, "web": web}


def today():
    """Today on the website's clock (IST)."""
    return datetime.now(ZoneInfo("Asia/Kolkata")).date()


def fy_start(day=None):
    """1 April of the running financial year: the website's 'Is saal' / 'This FY' button."""
    day = day or today()
    return date(day.year if day.month >= 4 else day.year - 1, 4, 1)


def need(f):
    """A filter the report cannot open without (the website's screen also waits for it)."""
    return {**f, "required": True}


PAGING = [F("offset", "Rows to skip", "number", hidden=True), F("limit", "Rows per page (100)", "number", hidden=True),
          F("q", "Search in rows", "text", about="The website's own search box for this table.")]


def open_link(report, title="", **params):
    """The next level: the app opens this report with these filters when the tile / row is tapped."""
    return {"report": report, "params": {k: v for k, v in params.items() if v not in (None, "", [])}, "title": title}


def period_words(start, end):
    return {"kind": "range", "from": start, "to": end, "text": f"Shuru se – {day_text(end)}" if (start or "") <= "1900-01-01" else f"{day_text(start)} ({date.fromisoformat(start):%A})" if start == end else f"{day_text(start)} to {day_text(end)}"}   # W-48: one day = its date and day name; NC-25: all history = "Shuru se"


def as_of_words(day, text=None):
    return {"kind": "as_of", "from": None, "to": day, "text": text or f"From the beginning to {day_text(day)}"}


class Ask:
    """One request for one report: the reader, the person, and the filters he chose."""

    def __init__(self, reader, user, spec, query):
        self.reader, self.user, self.spec = reader, user, spec
        self.period, self.words, self._names, self.choices = None, [], {}, {}
        known = {f["key"]: f for f in spec["filters"]}
        unknown = set(query) - set(known) - {"raw", *spec.get("quiet", ())}
        if unknown:
            raise HTTPException(400, f"Unknown filter for this report: {', '.join(sorted(unknown))}")
        self.raw = query.get("raw") == "1"
        self.chosen = {key: self._value(f, query.get(key)) for key, f in known.items()}

    @staticmethod
    def _value(f, text):
        kind, label = f["kind"], f["label"]
        if text in (None, ""):
            return [] if kind == "multi" else f["default"]
        if kind == "multi":
            return [x for x in dict.fromkeys(p.strip() for p in text.split(",")) if x]
        if kind == "date":
            try:
                return date.fromisoformat(text).isoformat()
            except ValueError:
                raise HTTPException(400, f"{label}: the date must be YYYY-MM-DD") from None
        if kind == "choice":
            if text not in [c["id"] for c in f["choices"]]:
                raise HTTPException(400, f"{label}: choose one of {', '.join(c['id'] for c in f['choices'])}")
            return text
        if kind == "number":
            try:
                return float(text)
            except ValueError:
                raise HTTPException(400, f"{label}: must be a number") from None
        if kind == "flag":
            return text in ("1", "true", "yes")
        return text.strip()[:200]

    def __getitem__(self, key):
        return self.chosen[key]

    async def names(self, list_key, extra=None):
        """id -> name of one global list, read once for this request (to say the filters in words)."""
        if list_key not in self._names:
            found, after = {}, ""
            while True:
                page = await lists.read(self.reader, list_key, {"limit": str(lists.MOST), "after": after, **(extra or {})})
                found.update({row["id"]: row["name"] for row in page["items"]})
                after = page["next"]
                if not after:
                    break
            self._names[list_key] = found
        return self._names[list_key]

    def offer(self, key, options):
        """A filter the website fills from the report itself (only the names that are in this report): the app shows these choices."""
        self.choices[key] = [{"id": o["id"], "name": o["name"]} for o in options]
        return {o["id"]: o["name"] for o in options}

    async def say(self, key, everything="All", own=None):
        """Adds one filter to the words shown on top of the report: 'Sites: A, B +2 more'. own = id -> name of a report's own list."""
        f = next(x for x in self.spec["filters"] if x["key"] == key)
        value = self.chosen[key]
        if f["kind"] == "multi":
            if not value:
                text = everything
            else:
                lookup = own if own is not None else await self.names(f["list"]) if f["list"] else {}
                missing = [v for v in value if (f["list"] or own is not None) and v not in lookup]
                if missing:
                    raise HTTPException(400, f"{f['label']}: a chosen name is not in your list any more. Choose again.")
                text = ", ".join(lookup.get(v, v) for v in value[:3]) + (f" +{len(value) - 3} more" if len(value) > 3 else "")
        elif f["kind"] == "choice":
            text = next((c["name"] for c in f["choices"] if c["id"] == value), everything)
        elif f["kind"] == "one" and value and (own is not None or f["list"]):
            text = (own if own is not None else await self.names(f["list"])).get(value, value)
        else:
            text = str(value) if value not in (None, "") else everything
        self.words.append({"key": key, "label": f["label"], "value": value, "text": text})
        return text

    def carry(self):
        """The chosen filters, to hand to the next level (never the page position or the opened line)."""
        out = {}
        for f in self.spec["filters"]:
            value = self.chosen.get(f["key"])
            if f["key"] not in ("offset", "limit", "open", "group") and value not in (None, "", [], False):
                out[f["key"]] = ",".join(value) if isinstance(value, list) else int(value) if isinstance(value, float) and value.is_integer() else value
        return out

    def rows(self, rows):
        """One page of rows that were already searched by the report itself (a name search, like the website's box)."""
        saved, self.chosen["q"] = self.chosen.get("q"), None
        out, page = self.page(rows)
        self.chosen["q"], page["search"] = saved, (saved or "").strip().lower()
        return out, page

    def searched(self, rows):
        """The rows the website's search box keeps."""
        word = (self.chosen.get("q") or "").lower()
        return [r for r in rows if any(word in str(v).lower() for k, v in r.items() if not k.startswith("_"))] if word else rows

    def page(self, rows):
        """The website's search box over the rows, then one page of them. The report's totals are never cut by this."""
        word = (self.chosen.get("q") or "").lower()
        rows = self.searched(rows)
        offset, limit = int(self.chosen.get("offset") or 0), int(self.chosen.get("limit") or PAGE)
        offset, limit = max(0, offset), max(1, min(limit, MOST))
        return rows[offset:offset + limit], {"offset": offset, "limit": limit, "total": len(rows), "more": offset + limit < len(rows), "search": word}

    def can(self, *rights):
        """Owner / Super Admin, or any one of these website rights."""
        user = self.user
        return bool(user.get("is_owner") or user.get("is_super_admin") or any(r in user.get("permission_keys", []) for r in rights))


    def table_page(self, name, rows):
        """One page of one table of a report that has several: the page position counts only for the table named in `table`."""
        mine = self.chosen.get("table") == name
        offset = max(0, int(self.chosen.get("offset") or 0)) if mine else 0
        limit = max(1, min(int(self.chosen.get("limit") or PAGE), MOST))
        return rows[offset:offset + limit], {"table": name, "offset": offset, "limit": limit, "total": len(rows), "more": offset + limit < len(rows), "search": ""}

    def wants(self, name):
        """False for the other tables when the app asked for the next page of one table."""
        return self.chosen.get("table") in (None, "", name)


TABLE = [F("table", "Table to page", "text", hidden=True), F("offset", "Rows to skip", "number", hidden=True), F("limit", "Rows per page (100)", "number", hidden=True)]


def paise_sum(rows, key):
    """The website's own table footer: the paise of every row added, None when a row has no figure."""
    if any(r.get(key) is None for r in rows):
        return None
    return sum(js_round(float(r[key]) * 100) for r in rows) / 100


def human(value):
    """'bank_transfer' -> 'Bank transfer', the way the website's tables write a code."""
    text = str(value or "").replace("_", " ")
    return text[:1].upper() + text[1:]


def rupees(value):
    """Money to the paisa in words the pipeline itself writes (a sentence, a composed line): ₹1,63,415.00."""
    digits = b.half_up(value or 0, 2)
    return f"{'-' if (value or 0) < 0 and digits else ''}₹{b.grouped(digits // 100)}.{digits % 100:02d}"


KINDS = {"currency": "money2", "percent": "pct", "count": "count", "number": "count", "date": "date"}


def kind_of(website_type):
    """The website's own word for a value ('currency', 'percent', 'count', 'date') in the pipeline's words."""
    return KINDS.get(website_type, "text")


def fixed(value, places=1):
    """A number written the way the website's screen writes it with toFixed(places)."""
    return f"{Decimal(float(value)).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP):.{places}f}"


def js_round(value):
    """Math.round of the website's screen."""
    return math.floor(float(value) + 0.5)


def near(left, right):
    return left is not None and right is not None and abs(float(left) - float(right)) < 0.005


def checked(name, left, right, note=""):
    """One line of the Report check: two figures that must be the same."""
    return {"name": name, "ok": near(left, right), "left": left, "right": right, "note": note}


def cols(*specs):
    return [b.col(*s) if isinstance(s, tuple) else s for s in specs]
