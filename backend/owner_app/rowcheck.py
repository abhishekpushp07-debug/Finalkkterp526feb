"""Report check, line by line (owner 2026-12-14): in every table the 1st line, then every 3rd after it (4th, 7th, …) and always the last line,
each box against the website's own line in the same place; and every footer total against the website's lines added (or its summary figure).
The website's lines are the check's own read; the phone's lines are the pipeline's own pages (500 lines a page, read once per address)."""
import re

from . import kit, webshape

STEP = 3   # 1st, 4th, 7th …: two lines skipped, the 3rd after them checked
EMPTY = (None, "", "—", "Not available")
NUMBER = re.compile(r"-?\d+(?:\.\d+)?")


def places(count: int) -> list[int]:
    """0-based places to check: the 1st, every 3rd after it, and the last (always)."""
    return sorted({*range(0, count, STEP), count - 1}) if count else []


def website_rows(data: object, name: str) -> list[dict] | None:
    """The website's own lines behind one phone table (Full Reports: a table of named parts has one line per part)."""
    if not isinstance(data, dict):
        return None
    pool = data.get("sections") or {k: v for k, v in data.items() if k not in ("report_name", "period", "basis")}
    value = pool.get(name) if isinstance(pool, dict) else None
    if isinstance(value, dict) and value and all(isinstance(v, dict) for v in value.values()):
        return [{"type": k.replace("_", " "), **v} for k, v in value.items()]
    return [r for r in value if isinstance(r, dict)] if isinstance(value, list) else None


def written(text: object) -> tuple[float, int] | None:
    """A number as the phone writes it ('₹1,23,456.50', '12.50%', '1,234.5 bag'): its value and how many decimals it shows."""
    found = NUMBER.search(str(text).replace(",", "").replace("₹", ""))
    return (float(found.group()), len(found.group().partition(".")[2])) if found else None


def as_number(value: object) -> float | None:
    if webshape.num(value):
        return value
    try:
        return float(value) if isinstance(value, str) and value.strip() else None
    except ValueError:
        return None


def plain(text: object) -> str:
    return " ".join(str(text).replace("_", " ").split()).lower()


def same_box(shown: object, want: object) -> bool:
    """One box: the phone's value against the website's own (money to the paisa; a written number to the decimals it is written with)."""
    if want is None or want == "" or want == []:
        return shown in EMPTY or shown == []
    if isinstance(want, dict):
        return True   # parts written as one line ('Labour 500 · Material 200'): not a single figure
    if isinstance(want, bool):
        return plain(shown) in (("yes", "true") if want else ("no", "false"))
    number = as_number(want)
    if number is not None and webshape.num(shown):
        return kit.near(shown, number)
    if number is not None and (found := written(shown)):
        return abs(found[0] - number) <= 0.5 * 10 ** -found[1] + 1e-9
    flat = ", ".join(map(str, want)) if isinstance(want, list) else str(want)
    return plain(shown) in {plain(flat), plain(webshape.words(flat)), plain(want)}


def first_different(line: dict | None, row: dict, made: dict, cols: list) -> str | None:
    """Why one phone line is not the website's line (None = every box is the same)."""
    if line is None:
        return "line missing on the phone"
    for col in cols:
        want = made[col["key"]] if col["key"] in made else row.get(col["key"])
        if not same_box(line.get(col["key"]), want):
            return f"{col.get('label') or col['key']}: phone {line.get(col['key'])!r} / website {want!r}"
    return None


async def phone_lines(run: object, rid: str, query: dict, block: dict, wanted: list[int]) -> dict[int, dict]:
    """The phone's own lines at the wanted places: the screen's page first, then each further page that holds one."""
    page = block.get("page") or {}
    got = {(page.get("offset") or 0) + i: line for i, line in enumerate(block.get("rows") or [])}
    for offset in sorted({p // kit.MOST * kit.MOST for p in wanted if p not in got}):
        sub = await run(rid, {**query, "table": block["name"], "offset": str(offset), "limit": str(kit.MOST)})
        table = next((x for x in sub["blocks"] if x.get("name") == block["name"]), None) or {}
        got.update({offset + i: line for i, line in enumerate(table.get("rows") or [])})
    return got


def footer_lines(block: dict, rows: list[dict], view: dict | None, summary: dict) -> list[dict]:
    """Every footer total of the table: = the website's lines added (money to the paisa), or the website's own summary figure."""
    cols = {c["key"]: c for c in ((view or {}).get("columns") or {}).get(block["name"]) or []}
    kinds = {c["key"]: c.get("kind") for c in block.get("columns") or []}
    out = []
    for key, shown in (block.get("total") or {}).items():
        values = [r.get(key) for r in rows]
        if shown in (None, "Total"):
            continue
        if cols.get(key) and cols[key].get("total") not in (None, "sum"):
            want = summary.get(cols[key]["total"])
        elif values and all(webshape.num(v) for v in values):
            want = kit.paise_sum(rows, key) if kinds.get(key) in (webshape.M, "money") else round(sum(values), 6)
        else:
            continue
        out.append({"name": f"{block.get('title') or block['name']} · {key}: total = website", "ok": same_box(shown, want), "left": shown, "right": want, "note": ""})
    return out


def made_boxes(view: dict | None, name: str, place: int) -> dict:
    """A config table's boxes the website's own config works out (not read straight from the line)."""
    keys = [c["key"] for c in ((view or {}).get("columns") or {}).get(name) or [] if c.get("made")]
    cells = ((view or {}).get("cells") or {}).get(name) or []
    return {k: cells[place].get(k) for k in keys} if place < len(cells) else {}


async def lines_and_totals(run: object, rid: str, query: dict, section: dict, data: object, view: dict | None) -> list[dict]:
    """Every table on the screen: its footer totals, and its 1st, every 3rd and last line box by box."""
    ask, out = run.asks.get(rid), []
    summary = ((data.get("sections") or {}).get("summary") or {}) if isinstance(data, dict) and isinstance(data.get("sections"), dict) else {}
    for block in section["blocks"]:
        rows = website_rows(data, block["name"]) if block.get("type") == "table" and block.get("name") else None
        if rows is None:
            continue
        out += footer_lines(block, rows, view, summary)
        wanted = places(len(rows))
        if not wanted or (block.get("page") or {}).get("total") != len(rows):
            continue   # no lines, or a different number of lines: its own check line says so
        lines = await phone_lines(run, rid, query, block, wanted)
        bad = [f"line {p + 1} · {why}" for p in wanted if (why := first_different(lines.get(p), rows[p], made_boxes(view, block["name"], p), block["columns"]))]
        out.append({"name": f"{block.get('title') or block['name']}: lines 1, 4, 7 … and the last = website, box by box", "ok": not bad,
                    "left": len(wanted) - len(bad), "right": len(wanted), "note": "; ".join(bad[:3])})
    run.asks[rid] = ask
    return out
