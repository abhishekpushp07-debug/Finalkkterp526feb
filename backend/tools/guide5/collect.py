"""Guide 5.0 live facts from the test company ST7301 (reads only, nothing saved): every Phase 0 page's real answer (tiles, tables, period),
its Report check, the Masters catalog for the Owner and for a person without master rights, and the inventory. Run: python -m guide5.collect"""
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, "/app/backend/tests/owner_app_v4")
sys.path.insert(0, "/app/backend")
import probe  # noqa: E402

from owner_app import home, r_family, registry  # noqa: E402

from . import inventory  # noqa: E402

OUT = Path("/app/docs/owner-app/guide-5/data")
DOOR = "/api/owner-app/v1"
LIMITED = "Step Checker"   # ST7301 test person without master rights


LONG = re.compile(r"(?<![\w.\-/])(\d{9,18})(?![\w.\-/])")


def hide(value):
    """Phone / account numbers never go in the guide: inside any text, a 9-18 digit number keeps only its last 4."""
    if isinstance(value, str):
        return LONG.sub(lambda m: "••••" + m.group(1)[-4:], value)
    if isinstance(value, list):
        return [hide(v) for v in value]
    if isinstance(value, dict):
        return {k: hide(v) for k, v in value.items()}
    return value


def masked(text):
    return json.dumps(hide(json.loads(text)), ensure_ascii=False, indent=1)


def pages():
    """Phase 0 pages: the 35 Home lines in the owner's order, then every other top-level report ('Aur reports')."""
    out = []
    for key, name, rows in home.HOME:
        for line in rows:
            out.append({"slug": (line["report"] or "checking-flow") + ("." + "-".join(f"{v}" for v in line["query"].values()) if line["query"] else ""),
                        "report": line["report"] or "checking", "name": line["name"], "query": line["query"], "group": name, "home": True,
                        "also": line.get("also") or []})
    members = {s["id"]: s["family"] for s in r_family.REPORTS}
    for spec in registry.REPORTS.values():
        if spec["id"] not in home.ON_HOME and not spec.get("child_of") and spec["id"] != "checking" and spec["id"] not in members:
            out.append({"slug": spec["id"], "report": spec["id"], "name": spec["name"], "query": {}, "group": "Aur reports", "home": False, "also": []})
    for family, conf in r_family.FAMILIES.items():   # a website report family = one screen = one page; its reports listed on it
        ids = [s["id"] for s in r_family.REPORTS if s["family"] == family]
        out.append({"slug": f"family-{conf['short']}", "report": ids[0], "name": f"{conf['title']} ({len(ids)})", "query": {}, "group": "Aur reports",
                    "home": False, "also": [], "members": ids, "family": family})
    for i, p in enumerate(out, 1):
        p["n"] = i
    return out


def first_of(lst):
    r = probe.get("ST7301", f"{DOOR}/lists/{lst}?limit=20")
    rows = (r.json().get("rows") or r.json().get("items") or []) if r.status_code == 200 else []
    return rows[0]["id"] if rows else None


def shape(answer):
    """The parts of a real answer the book shows: period, filters said in words, tiles, tables (columns + 5 rows + total)."""
    tiles, tables, heads = [], [], []
    for block in answer.get("blocks") or []:
        if not block:
            continue
        kind = block.get("type")
        if kind == "tiles":
            tiles += [{"label": t.get("label"), "value": t.get("value"), "kind": t.get("kind"), "sub": t.get("sub"), "tone": t.get("tone")} for t in block.get("items") or []][:12]
        elif kind == "headline":
            heads.append({"label": block.get("label"), "value": block.get("value"), "kind": block.get("kind"), "sub": block.get("sub")})
        elif kind == "table":
            tables.append({"title": block.get("title"), "columns": [{"key": c.get("key"), "label": c.get("label"), "kind": c.get("kind")} for c in block.get("columns") or []],
                           "rows": (block.get("rows") or [])[:5], "total": block.get("total"), "count": len(block.get("rows") or [])})
    return {"title": answer.get("title"), "tagline": answer.get("tagline"), "applied": answer.get("applied"), "levels": answer.get("levels"),
            "headlines": heads[:4], "tiles": tiles[:16], "tables": tables[:4]}


def run_page(p):
    spec = registry.REPORTS.get(p["report"])
    query = dict(p["query"])
    for f in (spec or {}).get("filters", []):
        if f.get("required") and f["key"] not in query and f.get("list"):
            pick = first_of(f["list"]) if f["key"] != "staff" else probe.get("ST7301", "/api/salary-v2/dropdown/staff").json()["staff"][0]["id"]
            if pick:
                query[f["key"]] = pick
    path = f"{DOOR}/checking" if p["report"] == "checking" and p["slug"] == "checking-flow" else f"{DOOR}/reports/{p['report']}"
    t = time.time()
    r = probe.get("ST7301", path + ("?" + "&".join(f"{k}={v}" for k, v in query.items()) if query else ""))
    took = round(time.time() - t, 2)
    out = {"query": query, "status": r.status_code, "seconds": took}
    if r.status_code == 200:
        out["answer"] = shape(r.json()) if "blocks" in r.json() else {"title": "Checking", "types": r.json().get("types"), "count": r.json().get("total")}
    else:
        out["error"] = r.text[:300]
    if spec and spec.get("read") and p["report"] != "checking":
        c = probe.get("ST7301", f"{DOOR}/check/{p['report']}" + ("?" + "&".join(f"{k}={v}" for k, v in query.items()) if query else ""))
        body = c.json() if c.headers.get("content-type", "").startswith("application/json") else {}
        out["check"] = {"status": c.status_code, "ok": body.get("ok"), "nothing_to_compare": body.get("nothing_to_compare"),
                        "checked": len(body.get("checks") or body.get("lines") or []), "detail": str(body.get("detail") or "")[:200]}
    return out


def spec_info(report_id):
    spec = registry.REPORTS.get(report_id)
    if not spec:
        return None
    pub = {k: spec.get(k) for k in ("id", "name", "group", "website", "rights", "source", "levels", "meaning", "intent", "understand", "errors", "files", "door")}
    pub["filters"] = [{k: f.get(k) for k in ("key", "label", "kind", "list", "about", "choices", "default", "hidden", "website", "required")} for f in spec["filters"]]
    pub["children"] = [{"id": s["id"], "name": s["name"], "website": s["website"], "levels": s["levels"], "meaning": s["meaning"],
                        "filters": [{k: f.get(k) for k in ("key", "label", "kind", "list", "hidden", "website", "required", "about")} for f in s["filters"]]}
                       for s in registry.REPORTS.values() if s.get("child_of") == report_id]
    return pub


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for p in pages():
        print("report", p["n"], p["slug"], flush=True)
        row = {**p, "spec": spec_info(p["report"]), "live": run_page(p)}
        if p.get("members"):
            row["member_rows"] = []
            for rid in p["members"]:
                s = registry.REPORTS[rid]
                got = run_page({"report": rid, "slug": rid, "query": {}})
                row["member_rows"].append({"id": rid, "name": s["name"], "section": s["website"].split(" → ")[1] if s["website"].count(" → ") > 1 else "",
                                           "filters": [f["key"] for f in s["filters"] if not f.get("hidden")], "required": [f["key"] for f in s["filters"] if f.get("required")],
                                           "status": got["status"], "seconds": got["seconds"], "check": (got.get("check") or {}).get("ok"),
                                           "nothing": (got.get("check") or {}).get("nothing_to_compare"), "detail": got.get("error", "")[:160]})
        rows.append(row)
    (OUT / "reports.json").write_text(masked(json.dumps(rows, ensure_ascii=False, indent=1, default=str)))
    cid = probe.db.companies.find_one({"code": "ST7301"})["id"]
    limited = probe.db.users.find_one({"company_id": cid, "name": LIMITED}, {"_id": 0, "id": 1})["id"]
    owner = probe.get("ST7301", f"{DOOR}/masters").json()
    other = probe.get("ST7301", f"{DOOR}/masters", who=limited).json()
    sample = {}
    for m in owner["masters"]:
        r = probe.get("ST7301", f"{DOOR}/masters/{m['key']}?limit=3" + ("&site_id=" + probe.db.sites.find_one({"company_id": cid, "name": "S1 Site"})["id"] if m["key"] == "site-work" else ""))
        sample[m["key"]] = {"status": r.status_code, "total": (r.json() or {}).get("total") if r.status_code == 200 else None,
                            "rows": [{k: v for k, v in x.items() if k in ("id", "name", "symbol", "code", "kind", "party_type", "status", "stamp", "bank_name",
                                                                                "account_no", "vehicle_no", "gst_rate", "unit_type")} for x in (r.json().get("rows") or [])[:2]]
                            if r.status_code == 200 else []}
        for x in sample[m["key"]]["rows"]:
            if x.get("account_no"):
                x["account_no"] = "••••" + str(x["account_no"])[-4:]
    (OUT / "masters.json").write_text(masked(json.dumps({"owner": owner, "limited": {"who": LIMITED, "can": {m["key"]: m["can"] for m in other["masters"]}},
                                                  "sample": sample}, ensure_ascii=False, indent=1, default=str)))
    (OUT / "inventory.json").write_text(json.dumps(inventory.screens(), ensure_ascii=False, indent=1))
    print("done", len(rows), "pages")


if __name__ == "__main__":
    main()
