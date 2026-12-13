"""Phase 4 pocket 21 (test-side, not shipped): compare each report's /catalog filters with its guide-5 page "Filter parity" table.

Usage: python3 scripts/filter_parity.py <catalog.json> [report ids ...]
catalog.json = a saved answer of GET /api/owner-app/v1/catalog (any signed-in phone). With no ids, 15 sampled reports are compared.
Prints one line per difference and the count; exit code 1 when there is any difference.
"""
import json
import re
import sys
from pathlib import Path

PAGES = Path(__file__).resolve().parents[2] / "docs/owner-app/guide-5/pages"
SAMPLE = ["current-status", "total-party-dues", "register.bills", "register.payments", "register.challans", "bank-book", "cash-day-book",
          "dues-advance-book", "ledger", "loan-interest", "checking", "audit-book", "register.kiraya", "company-insights.suppliers", "pc.register"]


def page_of(report_id: str) -> Path | None:
    for page in sorted(PAGES.glob("*.md")):
        if f"/reports/{report_id}`" in page.read_text(encoding="utf-8"):
            return page
    return None


def table(page: Path) -> list[dict]:
    text = page.read_text(encoding="utf-8")
    if "### Filter parity" not in text:
        return []
    rows = []
    for line in text.split("### Filter parity", 1)[1].splitlines()[3:]:
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in line.strip("|").split("|")]
        key = cells[1].strip("`")
        rows.append({"label": cells[0], "key": key, "kind": cells[2], "list": None if cells[3] in ("—", "") else cells[3],
                     "choices": [] if cells[4] in ("—", "") else [c.strip() for c in cells[4].split(",")],
                     "default": None if cells[5] in ("—", "") else cells[5], "required": cells[6] not in ("—", "")})
    return rows


def norm(value):
    if value is None:
        return None
    return str(int(value)) if isinstance(value, float) and value.is_integer() else str(value)


def compare(report: dict, rows: list[dict]) -> list[str]:
    out = []
    mine = [f for f in report["filters"] if not f["hidden"]]
    if [f["key"] for f in mine] != [r["key"] for r in rows]:
        out.append(f"keys / order: catalog {[f['key'] for f in mine]} vs page {[r['key'] for r in rows]}")
    for f in mine:
        r = next((x for x in rows if x["key"] == f["key"]), None)
        if not r:
            continue
        if f["label"] != r["label"]:
            out.append(f"{f['key']}: label {f['label']!r} vs {r['label']!r}")
        if f["kind"] != r["kind"]:
            out.append(f"{f['key']}: kind {f['kind']} vs {r['kind']}")
        if (f["list"] or None) != r["list"]:
            out.append(f"{f['key']}: list {f['list']} vs {r['list']}")
        names = [c["name"] for c in f.get("choices") or []]
        if r["choices"] and names != r["choices"]:
            out.append(f"{f['key']}: choices {names} vs {r['choices']}")
        if r["default"] is not None and norm(f.get("default")) != r["default"]:
            out.append(f"{f['key']}: default {f.get('default')!r} vs {r['default']!r}")
        if bool(f["required"]) != r["required"]:
            out.append(f"{f['key']}: required {f['required']} vs {r['required']}")
    return out


def main() -> int:
    catalog = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    reports = {r["id"]: r for g in catalog["groups"] + catalog.get("more", []) for r in g["reports"]}
    ids = sys.argv[2:] or SAMPLE
    total = 0
    for rid in ids:
        report, page = reports.get(rid), page_of(rid)
        if not report or not page:
            print(f"{rid}: {'not in catalog' if not report else 'no guide page'}")
            continue
        diffs = compare(report, table(page))
        total += len(diffs)
        print(f"{rid} ({page.name}): {'same' if not diffs else ''}")
        for d in diffs:
            print(f"   - {d}")
    print(f"differences: {total}")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
