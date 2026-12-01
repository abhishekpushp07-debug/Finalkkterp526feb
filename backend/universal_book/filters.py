"""The builder's choices: filters, period, comparison, amount unit and sections."""
import calendar
from datetime import date
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from current_status_comparisons import period_of

POSITIONS = ("DUE", "ADVANCE", "SETTLED")
COMPARE_MONTHS = {"month": 1, "quarter": 3, "year": 12}
COMPARE_LABEL = {"month": "one month earlier", "quarter": "three months earlier", "year": "one year earlier", "custom": "chosen dates"}


class BookState(BaseModel):
    model_config = ConfigDict(extra="forbid")
    site_ids: List[str] = Field(default_factory=list, max_length=2000)
    party_types: List[str] = Field(default_factory=list, max_length=200)
    party_ids: List[str] = Field(default_factory=list, max_length=5000)
    category_ids: List[str] = Field(default_factory=list, max_length=2000)
    item_ids: List[str] = Field(default_factory=list, max_length=5000)
    positions: List[Literal["DUE", "ADVANCE", "SETTLED"]] = Field(default_factory=list)
    due_above: Optional[float] = Field(default=None, ge=0)
    unpaid_days: Optional[int] = Field(default=None, ge=0, le=36500)
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    include_idle: bool = False
    compare: Literal["none", "month", "quarter", "year", "custom"] = "none"
    compare_from: Optional[str] = None
    compare_to: Optional[str] = None
    unit: Literal["auto", "cr", "lakh", "exact"] = "exact"   # kept for old saved views; every amount prints in full, to the paisa
    sections: List[str] = Field(default_factory=list, max_length=40)
    order: List[str] = Field(default_factory=list, max_length=40)   # the builder's own chapter order; empty = the usual order
    card_site_ids: List[str] = Field(default_factory=list, max_length=2000)   # sites whose card is printed in Current Status; empty = every site

    @field_validator("date_from", "date_to", "compare_from", "compare_to")
    @classmethod
    def iso_day(cls, value):
        if value in (None, ""):
            return None
        date.fromisoformat(value)
        return value


def csv(values):
    return ",".join(values) if values else None


def period(state):
    """Same default as the screens: 1 April of this financial year to today."""
    return period_of(state.date_from, state.date_to)


def shift(day, months):
    d = date.fromisoformat(day)
    index = d.year * 12 + d.month - 1 - months
    year, month = divmod(index, 12)
    return date(year, month + 1, min(d.day, calendar.monthrange(year, month + 1)[1])).isoformat()


def earlier(state):
    """The period the book compares with: the same dates moved back, or the chosen dates."""
    if state.compare == "none":
        return None
    if state.compare == "custom":
        if not (state.compare_from and state.compare_to) or state.compare_from > state.compare_to:
            raise ValueError("Comparison needs a From and a To date")
        return state.compare_from, state.compare_to
    start, end = period(state)
    return shift(start, COMPARE_MONTHS[state.compare]), shift(end, COMPARE_MONTHS[state.compare])


def day_text(day):
    return date.fromisoformat(day).strftime("%d %b %Y") if day else ""


def period_text(span):
    return f"{day_text(span[0])} to {day_text(span[1])}"


def names(ids, lookup, everything):
    if not ids:
        return everything
    shown = [lookup.get(i, "?") for i in ids[:3]]
    return ", ".join(shown) + (f" +{len(ids) - 3} more" if len(ids) > 3 else "")


def describe(state, masters, parts=("sites", "period")):
    """One plain line of the filters a chapter really used."""
    out = []
    if "sites" in parts:
        out.append("Sites: " + names(state.site_ids, {s["id"]: s["name"] for s in masters["sites"]}, f"all ({len(masters['sites'])})"))
    if "party" in parts:
        if state.party_types:
            out.append("Party types: " + names(state.party_types, masters["type_labels"], "all"))
        if state.party_ids:
            out.append("Parties: " + names(state.party_ids, {p["id"]: p["name"] for p in masters["parties"]}, "all"))
        if state.positions:
            out.append("Position: " + ", ".join(p.title() for p in state.positions))
        if state.due_above:
            out.append(f"Due above ₹{state.due_above:,.2f}")
        if state.unpaid_days:
            out.append(f"Not paid for {state.unpaid_days}+ days")
    if "items" in parts:
        if state.category_ids:
            out.append("Categories: " + names(state.category_ids, {c["id"]: c["name"] for c in masters["categories"]}, "all"))
        if state.item_ids:
            out.append("Items: " + names(state.item_ids, {i["id"]: i["name"] for i in masters["items"]}, "all"))
    if "period" in parts:
        out.append(period_text(period(state)))
    if "asof" in parts:
        out.append("as of " + day_text(period(state)[1]))
    return " · ".join(out)
