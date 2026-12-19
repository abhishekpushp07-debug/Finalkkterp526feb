"""5.7 (App Agent list, sections 2 + 3, P-26): the website's own marks for the phone, not new figures — the column of a table and the tile of a page
read first (`hero: true`), and the report a tile or a table opens (`open`, only if this person may open it). Data: marks.json."""
import json
import re
from pathlib import Path

from . import registry
from .kit import Ask, open_link

MARKS = json.loads(Path(__file__).with_name("marks.json").read_text())


def norm(text: object) -> str:
    """A table or tile name without its count '(123)', spaces or case; other numbers ('Dues · 71 parties') read as #."""
    return re.sub(r"\d[\d,]*", "#", re.sub(r"\s*\(\d[\d,]*\)\s*$", "", str(text or ""))).strip().casefold()


def opener(ask: Ask, target: str) -> dict | None:
    """The target report with this report's own days (and sites, when it takes sites)."""
    spec = registry.REPORTS.get(target)
    if not spec or not spec.get("read") or not registry.allowed(ask.user, spec):
        return None
    takes, period = {f["key"] for f in spec.get("filters", [])}, ask.period or {}
    days = {"date_from": period.get("from"), "date_to": period.get("to")}
    site = ask.chosen.get("site") if "site" in takes else None
    return open_link(target, spec["name"], **{k: v for k, v in days.items() if k in takes}, site=",".join(site) if isinstance(site, list) else site)


def mark_table(block: dict, hero: list, opens: list, ask: Ask) -> None:
    name = norm(block["title"])
    for mark in hero:
        if mark.get("table") == name:
            for col in block["columns"]:
                col["hero"] = col["key"] == mark["key"] or col.get("hero", False)
    for mark in opens:
        if mark.get("table") == name and not block.get("open"):
            block["open"] = opener(ask, mark["report"])


def mark_tiles(block: dict, hero: list, opens: list, ask: Ask) -> None:
    for item in block["items"]:
        name = norm(item.get("label"))
        if any(m.get("tile") == name for m in hero):
            item["hero"] = True
        target = next((m["report"] for m in opens if m.get("tile") == name), None)
        if target and not item.get("open"):
            item["open"] = opener(ask, target)


def apply(report_id: str, section: dict, ask: Ask) -> dict:
    hero, opens = MARKS["hero"].get(report_id, []), MARKS["open"].get(report_id, [])
    if hero or opens:
        for block in [*section.get("blocks", []), *(x for e in section.get("entities", []) for x in e.get("blocks", []))]:
            if block and block.get("type") == "table":
                mark_table(block, hero, opens, ask)
            elif block and block.get("type") == "tiles":
                mark_tiles(block, hero, opens, ask)
    return section
