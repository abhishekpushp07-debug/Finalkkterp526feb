"""Phase 57 pocket 2: block-kind inventory of the recorded batch-30 answers (30 reports + 8 दिखाओ roop) vs the renderer.
Known = src/report/types.ts (Block, Kind, Tone, Tile, Column, Page). Every key outside those is listed as unknown.
usage: python3 scripts/verify/inventory30.py  → .snapshot/batch30/inventory.json + a short print
"""
import collections
import json
import os

ROOT = os.path.join(os.path.dirname(__file__), "..", "..", ".snapshot", "batch30")
KNOWN_BLOCK = {
    "heading": {"type", "text"}, "headline": {"type", "label", "value", "kind", "sub", "was"},
    "tiles": {"type", "title", "items", "open", "role", "note"},
    "table": {"type", "title", "name", "columns", "rows", "total", "note", "page", "heat"},
    "facts": {"type", "title", "items"}, "bullets": {"type", "items"}, "note": {"type", "text"},
    "bars": {"type", "title", "kind", "rows"}, "donut": {"type", "title", "kind", "slices"},
    "columns": {"type", "title", "kind", "categories", "series"},
    "file": {"type", "title", "about", "format", "path", "params"},
}
KINDS = {"money2", "money", "count", "qty", "number", "pct", "date", "datetime", "month", "text", "rupee"}
TONES = {"navy", "teal", "blue", "green", "purple", "rose", "gold", "slate"}
TILE = {"label", "value", "kind", "tone", "sub", "open", "key", "role", "lock", "on", "was"}
COLUMN = {"key", "label", "kind", "above"}
PAGE = {"offset", "limit", "total", "more", "search", "table", "after"}
TOP = {"pipeline", "guide_version", "report", "name", "title", "params", "blocks", "entities", "applied", "period", "about",
       "either", "files", "levels", "website", "note", "story", "filters", "id", "group", "key", "tagline", "used", "entity_label"}
# Known = src/report/types.ts plus every key today's 75 recorded answers already carry (2,173 answers, drawn by the app today).

ix = json.load(open(f"{ROOT}/index.json"))["ids"]
man = json.load(open(f"{ROOT}/owner/manifest.json"))["answers"]
inv = {"blocks": collections.Counter(), "kinds": collections.Counter(), "tones": collections.Counter(), "unknown": [], "per_id": {},
       "above": [], "open": 0, "row_open": 0, "paged_tables": 0, "after_pages": 0, "table_key_pages": 0, "no_table_key_multi": [],
       "tile_roles": collections.Counter(), "tile_sub": 0, "top_keys": collections.Counter()}


def unk(rid, where, what):
    inv["unknown"].append(f"{rid}: {where}: {what}")


def walk(rid, blocks, where):
    tabs = [b for b in blocks if b.get("type") == "table"]
    for i, b in enumerate(blocks):
        t = b.get("type")
        inv["blocks"][t] += 1
        if t not in KNOWN_BLOCK:
            unk(rid, f"{where} block {i}", f"type {t!r}")
            continue
        extra = set(b) - KNOWN_BLOCK[t]
        if extra:
            unk(rid, f"{where} {t} {i}", f"keys {sorted(extra)}")
        if t in ("bars", "donut", "columns", "headline") and b.get("kind") not in KINDS:
            unk(rid, f"{where} {t} {i}", f"kind {b.get('kind')!r}")
        if t == "tiles":
            inv["open"] += bool(b.get("open"))
            for it in b.get("items") or []:
                if set(it) - TILE:
                    unk(rid, f"{where} tile", f"keys {sorted(set(it) - TILE)}")
                inv["kinds"][it.get("kind")] += 1
                inv["tones"][it.get("tone")] += 1
                inv["tile_roles"][it.get("role")] += 1
                inv["tile_sub"] += bool(it.get("sub"))
                inv["open"] += bool(it.get("open"))
                if it.get("kind") not in KINDS:
                    unk(rid, f"{where} tile {it.get('label')}", f"kind {it.get('kind')!r}")
                if it.get("tone") not in TONES | {None}:
                    unk(rid, f"{where} tile {it.get('label')}", f"tone {it.get('tone')!r}")
        if t == "table":
            for c in b.get("columns") or []:
                inv["kinds"][c.get("kind")] += 1
                if set(c) - COLUMN:
                    unk(rid, f"{where} column {c.get('key')}", f"keys {sorted(set(c) - COLUMN)}")
                if c.get("kind") not in KINDS:
                    unk(rid, f"{where} column {c.get('key')}", f"kind {c.get('kind')!r}")
                if c.get("above"):
                    inv["above"].append(f"{rid}.{c['key']}→{c['above']}")
            keys = {c["key"] for c in b.get("columns") or []}
            for r in (b.get("rows") or [])[:200] + ([b["total"]] if b.get("total") else []):
                inv["row_open"] += bool(r.get("_open"))
                odd = {k for k in r if not k.startswith("_") and k not in keys}
                if odd:
                    unk(rid, f"{where} table {b.get('title')!r} row", f"cells without a column {sorted(odd)[:4]}")
                    break
                for k, v in r.items():
                    if isinstance(v, (dict, list)) and not k.startswith("_"):
                        unk(rid, f"{where} table {b.get('title')!r} cell {k}", f"{type(v).__name__} value")
                        break
            pg = b.get("page")
            if pg:
                if set(pg) - PAGE:
                    unk(rid, f"{where} page", f"keys {sorted(set(pg) - PAGE)}")
                inv["paged_tables"] += 1
                inv["after_pages"] += pg.get("after") is not None
                inv["table_key_pages"] += bool(pg.get("table"))
                if pg.get("more") and not pg.get("table") and len(tabs) > 1:
                    inv["no_table_key_multi"].append(f"{rid}: {b.get('title')}")


for rid, row in ix.items():
    best = next((a for a in reversed(row["asks"]) if man.get(a, {}).get("status") == 200), row["asks"][0])
    if rid == "quick.people.transactions":
        best = row["asks"][1]
    ent = man.get(best)
    if not ent or ent["status"] != 200:
        inv["per_id"][rid] = {"status": ent and ent["status"]}
        continue
    body = json.load(open(f"{ROOT}/owner/{ent['file']}"))["body"]
    for k in body:
        inv["top_keys"][k] += 1
    for k in set(body) - TOP:
        unk(rid, "top", f"key {k!r}")
    walk(rid, body.get("blocks") or [], "blocks")
    for e in body.get("entities") or []:
        walk(rid, e.get("blocks") or [], f"entity {e.get('key')}")
    inv["per_id"][rid] = {"ask": best, "blocks": [b.get("type") for b in body.get("blocks") or []], "entities": len(body.get("entities") or [])}

out = {k: (dict(v) if isinstance(v, collections.Counter) else v) for k, v in inv.items()}
json.dump(out, open(f"{ROOT}/inventory.json", "w"), ensure_ascii=False, indent=1)
for k in ("blocks", "kinds", "tones", "tile_roles", "top_keys"):
    print(k, out[k])
print("open", out["open"], "row_open", out["row_open"], "above", out["above"], "paged", out["paged_tables"], "table-key", out["table_key_pages"], "after", out["after_pages"])
print("multi-table pages without table key:", out["no_table_key_multi"])
print("unknown", len(out["unknown"]))
for u in out["unknown"][:40]:
    print("  ", u)
