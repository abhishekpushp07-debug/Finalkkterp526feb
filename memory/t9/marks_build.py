"""5.7: build owner_app/marks.json (hero + open) from the App Agent's list (memory/appfinal/website-final.md), each mark checked on a live
ST7301 Owner answer (read only). Prints what could not be placed. Usage: python3 marks_build.py"""
import json
import os
import re
import sys

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

from owner_app import marks, registry

API = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0] + "/api/owner-app/v1"
LIST = open("/app/memory/appfinal/website-final.md").read().splitlines()
SEG = re.compile(r'table "([^"]*)"(?::)? (?:→ lead with `([^`]*)`|shows `[^`]*` \(wants `([^`]*)`\))')
TILE = re.compile(r'→ tiles → lead with (?:"([^"]+)"|(.+?)) \(app now')
OPEN = re.compile(r'card: (?:tile "([^"]+)"|table "([^"]+)"|(.+?)": \d+ row)')


def blocks(answer):
    return [*answer.get("blocks", []), *(x for e in answer.get("entities", []) for x in e.get("blocks", []))]


def first_key(text):
    return re.split(r"[ (]", text.strip())[0]


def tile_like(answer, words):
    want = marks.norm(words)
    labels = [i["label"] for blk in blocks(answer) if blk["type"] == "tiles" for i in blk["items"]]
    return next((x for x in labels if marks.norm(x) == want), None) or next((x for x in labels if want in marks.norm(x)), None)


def hero_line(line, answer, out, lost):
    rid = re.search(r"report: `([^`]+)`", line).group(1)
    tables = {marks.norm(blk["title"]): blk for blk in blocks(answer) if blk["type"] == "table"}
    for title, lead, wants in SEG.findall(line):
        key, blk = first_key(lead or wants), tables.get(marks.norm(title))
        if blk and any(c["key"] == key for c in blk["columns"]):
            out.setdefault(rid, []).append({"table": marks.norm(title), "key": key})
        else:
            lost.append(f"{rid} table '{title}' key {key}: {'no table' if not blk else 'no column'}")
    if (m := TILE.search(line)) and not SEG.search(line):
        found = tile_like(answer, m.group(1) or m.group(2))
        (out.setdefault(rid, []).append({"tile": marks.norm(found)}) if found else lost.append(f"{rid} tile '{m.group(1) or m.group(2)}'"))


def open_line(line, answer, out, lost):
    rid, target = re.search(r"report: `([^`]+)`", line).group(1), re.search(r"target: `([^`]+)`", line).group(1)
    m = OPEN.search(line)
    tile, table = (m.group(1), m.group(2) or m.group(3)) if m else (None, None)
    if tile and tile_like(answer, tile):
        out.setdefault(rid, []).append({"tile": marks.norm(tile_like(answer, tile)), "report": target})
    elif table and any(blk["type"] == "table" and marks.norm(table) in marks.norm(blk["title"]) for blk in blocks(answer)):
        title = next(marks.norm(blk["title"]) for blk in blocks(answer) if blk["type"] == "table" and marks.norm(table) in marks.norm(blk["title"]))
        out.setdefault(rid, []).append({"table": title, "report": target})
    else:
        lost.append(f"{rid} open '{tile or table}' -> {target}")


def main():
    s, seen, hero, opens, lost = login_session("ST7301", "9111107301"), {}, {}, {}, []
    for line in LIST:
        kind = "hero" if line.startswith("- H-") else "open" if line.startswith("- T-") else None
        if not kind:
            continue
        rid = re.search(r"report: `([^`]+)`", line).group(1)
        if rid not in registry.REPORTS:
            lost.append(f"{rid}: not a phone report")
            continue
        if rid not in seen:
            r = s.get(f"{API}/reports/{rid}", timeout=200)
            seen[rid] = r.json() if r.status_code == 200 else {}
        (hero_line if kind == "hero" else open_line)(line, seen[rid], hero if kind == "hero" else opens, lost)
    json.dump({"hero": hero, "open": opens}, open("/app/backend/owner_app/marks.json", "w"), indent=1, ensure_ascii=False)
    print("hero reports", len(hero), "marks", sum(map(len, hero.values())), "| open reports", len(opens), "marks", sum(map(len, opens.values())))
    print("not placed", len(lost))
    for x in lost:
        print("  ", x)


main()
os._exit(0)
