"""Owner app milaan (read-only): every report the app can open shows only the website's own numbers.
For each signed-in person given (default: Owner of each company) and every built report in his catalog (+ every next-level
report reached from its links, first link per report id, 3 levels deep): GET /api/owner-app/v1/reports/{id}?raw=1, then read every website address the answer
came from (its `sources`) directly as the same person. Every number on the app's screen (tiles, headlines, table cells,
charts) must be a number of those website answers; a table footer must be a website number or the sum of its column's rows.
--limited: every site-limited person instead, and his screens never carry another site's entry numbers.
usage: python3 app_milaan.py [CODE ...] [--limited]"""
import sys
from collections import Counter
from decimal import Decimal

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session, tag  # noqa: E402

APP = f"{API}/owner-app/v1"
NUMERIC = {"money", "money2", "count", "number", "qty", "quantity", "pct", "percent", "days", "num", "rate", "int"}
SERIAL = {"no", "rank", "sr", "serial"}   # the row's place in the table, not a figure
# Sums the WEBSITE's own screen makes from two figures of one answer (CompanyReportPage: Recognised Income).
SCREEN_SUMS = {"Recognised Income": ("effective_revenue", "income_from_source")}


def r2(x):
    return float(Decimal(str(x)).quantize(Decimal("0.01")))


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def sums(rows, counts):
    """Column totals of the website's own rows."""
    for key in {k for r in rows for k, v in r.items() if is_num(v)}:
        counts.add(("sum", r2(sum(Decimal(str(r[key])) for r in rows if is_num(r.get(key))))))


def numbers(x, out, counts=None):
    """Every number of a website answer; counts also gets the row counts a screen can show (list length, rows per value,
    distinct values of a field)."""
    if isinstance(x, dict):
        if counts is not None:
            counts.add(len(x))   # e.g. how many fields a change touched
            for name, (a, b) in SCREEN_SUMS.items():
                if isinstance(x.get(a), (int, float)) and isinstance(x.get(b), (int, float)):
                    counts.add((name, r2(x[a] + x[b])))
        for v in x.values():
            numbers(v, out, counts)
    elif isinstance(x, list):
        if counts is not None:
            counts.add(len(x))
            rows = [r for r in x if isinstance(r, dict)]
            sums(rows, counts)
            nested = {}   # rows of a list inside each row (a supplier's site_breakdown): the screen also adds them up by site
            for r in rows:
                for k, v in r.items():
                    if isinstance(v, list) and v and all(isinstance(y, dict) for y in v):
                        nested.setdefault(k, []).extend(v)
            for inner in nested.values():
                sums(inner, counts)
                for key in {k for r in inner for k, v in r.items() if isinstance(v, str) and k.endswith("_id")}:
                    groups = {}
                    for r in inner:
                        groups.setdefault(r.get(key), []).append(r)
                    for group in groups.values():
                        sums(group, counts)
            for key in {k for r in rows for k, v in r.items() if isinstance(v, (str, bool)) or v is None}:
                values = Counter(str(r.get(key)) for r in rows)
                counts.update(values.values())
                counts.add(len(values))
        for v in x:
            numbers(v, out, counts)
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        out.add(r2(x))
    elif isinstance(x, str):
        try:
            out.add(r2(float(x.replace(",", ""))))
        except ValueError:
            pass
    return out


def shown(blocks, out, links):
    """(where, value) of every number the app draws, and its next-level links."""
    for block in blocks or []:
        kind = block.get("type")
        if kind == "tiles":
            for item in block["items"]:
                if isinstance(item.get("value"), (int, float)):
                    out.append(("tile " + item["label"], item["value"], "count" if item.get("kind") == "count" else None))
                if item.get("open"):
                    links.append(item["open"])
        elif kind == "headline" and isinstance(block.get("value"), (int, float)):
            out.append(("headline " + block["label"], block["value"], None))
        elif kind in ("bars", "donut"):
            out += [(f"{kind} {r['label']}", r["value"], None) for r in block.get("rows") or block.get("slices") or []]
        elif kind == "columns":
            out += [(f"columns {s['name']}", v, None) for s in block["series"] for v in s["values"] if isinstance(v, (int, float))]
        elif kind == "table":
            cols = [c["key"] for c in block["columns"] if c.get("kind") in NUMERIC and c["key"] not in SERIAL]
            for row in block["rows"]:
                kinds = {c["key"]: c.get("kind") for c in block["columns"]}
                out += [(f"{block['title']} · {k}", row[k], "count" if kinds[k] == "count" else None) for k in cols if isinstance(row.get(k), (int, float))]
                if row.get("_open"):
                    links.append(row["_open"])
            for k in cols:
                value = (block.get("total") or {}).get(k)
                if isinstance(value, (int, float)):
                    out.append((f"{block['title']} · {k} total", value, (block["rows"], k, block.get("page"))))


app_sums = []
WORDS = None


def check(s, label, report, params, problems, counts):
    r = s.get(f"{APP}/reports/{report}", params={**params, "raw": "1"}, timeout=240)
    if r.status_code != 200:
        if r.status_code in (400, 404, 409):
            counts[f"app_{r.status_code}"] += 1
            return []
        problems.append(f"{label} {report}: app HTTP {r.status_code}")
        return []
    d = r.json()
    if WORDS:
        text = r.text
        leaked = [w for w in WORDS if w in text]
        counts["privacy_checked"] += 1
        if leaked:
            problems.append(f"{label} {report}: other-site entry numbers on screen {sorted(leaked)[:3]}")
    web, rows_counted = set(), set()
    for src in d.get("sources", []):
        if src["method"] != "GET":
            continue
        w = s.get(API[:-4] + src["path"], params=src["params"], timeout=240)
        if w.status_code == 200 and "json" in w.headers.get("content-type", ""):
            numbers(w.json(), web, rows_counted)
    out, links = [], []
    shown(d.get("blocks"), out, links)
    for entity in d.get("entities") or []:
        shown(entity.get("blocks"), out, links)
    counts["reports"] += 1
    counts["numbers"] += len(out)
    missing = []
    for where, value, footer in out:
        v = r2(value)
        if v in web or -v in web:
            continue
        name = where.split(" ", 1)[1] if where.startswith("tile ") else None
        if name in SCREEN_SUMS and (name, v) in rows_counted:
            counts["website_screen_sums"] += 1
            continue
        if where.startswith("tile ") and ("sum", v) in rows_counted:
            counts["app_tile_column_sums"] += 1   # app-only total tile = sum of the website's rows (shown in notes)
            app_sums.append(f"{report}: {where}")
            continue
        if not where.startswith("tile ") and ("sum", v) in rows_counted:
            counts["screen_group_sums"] += 1   # a line the website's screen also adds up from its rows (e.g. a site's suppliers)
            continue
        if footer == "count":
            if v in rows_counted:
                counts["row_counts"] += 1
                continue
        elif footer:
            if ("sum", v) in rows_counted:
                counts["footer_website_column_sums"] += 1   # paged or not: the footer = the website rows' column total
                continue
        missing.append(f"{where}={value}")
    if missing:
        problems.append(f"{label} {report}: {len(missing)} of {len(out)} not from the website, e.g. {missing[:3]}")
    return links


def required(s, rep):
    """The report's required filters, filled like a person would: the first name of its own list, today for a day."""
    import time
    params = {}
    for f in rep["filters"]:
        if not f.get("required"):
            continue
        if f["kind"] == "date":
            params[f["key"]] = time.strftime("%Y-%m-%d")
        elif f.get("list"):
            items = s.get(f"{APP}/lists/{f['list']}", params={"limit": "1"}, timeout=60).json().get("items") or []
            if not items:
                return None
            params[f["key"]] = items[0]["id"]
        else:
            return None
    return params


NUMBERS = (("bills", "bill_no"), ("payments", "payment_no"), ("challans", "challan_no"), ("expenses", "expense_no"),
           ("govt_receipts", "receipt_no"), ("site_transfers_v2", "transfer_no"))


def canaries(db, company, user):
    """Entry numbers of sites outside a site-limited person's list (never on his screens)."""
    mine = user.get("assigned_site_ids") or []
    if not mine:
        return None
    words = set()
    for coll, field in NUMBERS:
        other = {d.get(field) for d in db[coll].find({"company_id": company["id"], "site_id": {"$nin": mine, "$type": "string"}}, {"_id": 0, field: 1})}
        own = {d.get(field) for d in db[coll].find({"company_id": company["id"], "site_id": {"$in": mine}}, {"_id": 0, field: 1})}
        words |= {w for w in other - own if isinstance(w, str) and len(w) >= 4}
    return words


def main(codes, limited=False):
    db = database()
    problems, counts = [], Counter()
    for company, user in people(db, codes or None, owners=not limited, limited_only=limited):
        global WORDS
        WORDS = canaries(db, company, user)
        s = session(company, user)
        label = tag(company, user)
        catalog = s.get(f"{APP}/catalog", timeout=60).json()
        for group in catalog["groups"]:
            for rep in group["reports"]:
                if rep.get("level_of"):
                    continue
                params = required(s, rep)
                if params is None:
                    counts[f"unfilled:{rep['id']}"] += 1
                    continue
                queue, seen = [(link, 1) for link in check(s, label, rep["id"], params, problems, counts)], {rep["id"]}
                while queue:   # every next level once: the first link to each report id not opened yet, up to 3 levels deep
                    link, depth = queue.pop(0)
                    if link["report"] in seen or depth > 3:
                        continue
                    seen.add(link["report"])
                    counts["levels"] += 1
                    queue += [(x, depth + 1) for x in check(s, label, link["report"], link["params"], problems, counts)]
    print("counts", dict(counts), "problems", len(problems))
    for line in problems[:25]:
        print(" ", line)
    for line in sorted(set(app_sums))[:10]:
        print("  app-only total tile:", line)
    return 1 if problems else 0


if __name__ == "__main__":
    args = sys.argv[1:]
    sys.exit(main([a for a in args if a != "--limited"], "--limited" in args))
