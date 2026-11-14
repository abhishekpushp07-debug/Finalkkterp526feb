"""Batch3 · J25/J26/J27 Excel exports carry exactly the on-screen JSON rows and totals (FU1750 owner, GET-only)."""
import io
import json
import sys

import openpyxl

sys.path.insert(0, '/app/backend/tests')
sys.path.insert(0, '/app/tests/batch2')
from auth_session_helper import login_session, BASE_URL  # noqa: E402
from site_tie import TODAY  # noqa: E402

CASES = [("overview", {}, "projects", "Projects"), ("site-performance", {"from_date": "2000-01-01", "to_date": TODAY}, "by_site", "By Site"),
         ("site-performance", {"from_date": "2026-07-21", "to_date": "2026-08-01"}, "by_site", "By Site"),
         ("cost-analysis", {"from_date": "2000-01-01", "to_date": TODAY}, "by_site", "By Site"),
         ("cost-analysis", {"from_date": "2000-01-01", "to_date": TODAY}, "by_cost_kind", "By Cost Kind")]


def tables(book):
    sheet, out, rows = book["Report"], {}, list(book["Report"].iter_rows(values_only=True))
    i = 0
    while i < len(rows):
        if rows[i][0] and i + 1 < len(rows) and rows[i + 1][0] is not None:
            name, header, data = rows[i][0], [c for c in rows[i + 1] if c is not None], []
            i += 2
            while i < len(rows) and any(c is not None for c in rows[i]):
                data.append(dict(zip(header, rows[i])))
                i += 1
            out.setdefault(name, data)
        i += 1
    return out


def main():
    s = login_session("FU1750", "9017532522")
    failures, checks = [], 0
    for slug, params, key, title in CASES:
        js = s.get(f"{BASE_URL}/api/reports/projects/{slug}", params=params, timeout=180).json()
        r = s.get(f"{BASE_URL}/api/reports/export/projects/{slug}", params={"format": "excel", **params}, timeout=180)
        if r.status_code != 200:
            failures.append(f"{slug} export HTTP {r.status_code}")
            continue
        sheet = tables(openpyxl.load_workbook(io.BytesIO(r.content)))
        rows = sheet.get(title, [])
        want = js["sections"][key]
        checks += 1
        if len(rows) != len(want):
            failures.append(f"{slug} {params} {title}: {len(rows)} exported rows vs {len(want)} on screen")
            continue
        for exp, got in zip(want, rows):
            for col, value in exp.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    checks += 1
                    if abs(value - float(got.get(col) or 0)) > 0.005:
                        failures.append(f"{slug} {params} {title} {exp.get('name') or exp.get('site') or exp.get('kind')} {col}: screen {value} export {got.get(col)}")
        summary = sheet.get("Summary", [])
        for col, value in js["sections"].get("summary", {}).items():
            if isinstance(value, (int, float)):
                checks += 1
                got = next((row.get("value") for row in summary if row.get("field") == col), None)
                if got is None or abs(value - float(got)) > 0.005:
                    failures.append(f"{slug} {params} summary {col}: screen {value} export {got}")
    json.dump({"checks": checks, "failures": failures}, open('/app/test_reports/batch3/exports_tie.json', 'w'), indent=1)
    print("checks", checks, "failures", len(failures))
    for f in failures:
        print("  ", f)


if __name__ == "__main__":
    main()
