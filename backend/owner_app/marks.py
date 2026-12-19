"""5.7 (App Agent list, sections 2 + 3, P-26): the website's own marks for the phone, not new figures — the column of a table and the tile of a page
read first (`hero: true`), and the report a tile or a table opens (`open`, only if this person may open it). Data: marks.json."""
import json
import re
from pathlib import Path

from . import registry
from .kit import Ask, open_link

ISO, MARKS = re.compile(r"\d{4}-\d{2}-\d{2}"), json.loads(Path(__file__).with_name("marks.json").read_text())


def norm(text: object) -> str:
    """A table or tile name without its count '(123)', spaces or case; other numbers ('Dues · 71 parties') read as #."""
    return re.sub(r"\d[\d,]*", "#", re.sub(r"\s*\(\d[\d,]*\)\s*$", "", str(text or ""))).strip().casefold()


def opener(ask: Ask, target: str) -> dict | None:
    """The target report with this report's own days and sites; none when the person may not open it or it cannot keep the chosen sites."""
    spec = registry.REPORTS.get(target)
    if not spec or not spec.get("read") or not registry.allowed(ask.user, spec):
        return None
    takes, period, chosen = {f["key"] for f in spec.get("filters", [])}, ask.period or {}, ask.chosen.get("sites") or ask.chosen.get("site")
    chosen = ",".join(chosen) if isinstance(chosen, list) else chosen
    places = {"sites": chosen, "site": chosen if chosen and "," not in chosen else None}
    params = {k: v for k, v in {"date_from": period.get("from"), "date_to": period.get("to"), **places}.items() if k in takes and v and (k in places or ISO.fullmatch(v))}
    return None if chosen and not ({"site", "sites"} & params.keys()) else open_link(target, spec["name"], **params)


def mark_table(block: dict, hero: list, opens: list, ask: Ask) -> None:
    name = norm(block["title"])
    for mark in hero:
        if mark.get("table") == name:
            for col in block["columns"]:
                col["hero"] = col["key"] == mark["key"] or col.get("hero", False)
    for mark in opens:
        if mark.get("table") == name and not block.get("open") and (link := opener(ask, mark["report"])):
            block["open"] = link


def mark_tiles(block: dict, hero: list, opens: list, ask: Ask) -> None:
    for item in block["items"]:
        name = norm(item.get("label"))
        if any(m.get("tile") == name for m in hero):
            item["hero"] = True
        target = next((m["report"] for m in opens if m.get("tile") == name), None)
        if target and not item.get("open") and (link := opener(ask, target)):
            item["open"] = link


def apply(report_id: str, section: dict, ask: Ask) -> dict:
    hero, opens = MARKS["hero"].get(report_id, []), MARKS["open"].get(report_id, [])
    if hero or opens:
        for block in [*section.get("blocks", []), *(x for e in section.get("entities", []) for x in e.get("blocks", []))]:
            {"table": mark_table, "tiles": mark_tiles}.get((block or {}).get("type"), lambda *_: None)(block, hero, opens, ask)
    return section
