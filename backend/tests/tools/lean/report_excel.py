"""Lean reports audit (read-only): every catalog report's Excel = its screen answer, number by number.
For each report in /api/reports/catalog: GET the report (JSON) and /api/reports/export/{section}/{slug}?format=excel for the same
period; every number in the JSON (ids/booleans aside) must appear in the Excel, and the Excel must carry at least as many
table rows as the JSON lists. usage: python3 report_excel.py [CODE ...]   (default ST7301 FU1750)"""
import io
import re
import sys
from collections import Counter

from openpyxl import load_workbook

sys.path.insert(0, "/app/backend/tests/tools/lean")
from perm_people import API, database, people, session  # noqa: E402

HIDDEN = re.compile(r"(^|_)ids?$|^(source_type|source_date|original_source_type|line_index)$")
RS = re.compile(r"-?(?:Rs\s*)?-?[\d,]+(?:\.\d+)?")


def leaves(x, key="", out=None, rows=None, nested=False):
    """All numbers; table rows = lists of dicts not inside another table row (those go into one cell as text)."""
    out = [] if out is None else out
    rows = [0] if rows is None else rows
    if isinstance(x, dict):
        for k, v in x.items():
            if not HIDDEN.search(str(k)):
                leaves(v, str(k), out, rows, nested)
    elif isinstance(x, list):
        table = bool(x) and all(isinstance(r, dict) for r in x)
        if table and not nested:
            rows[0] += len(x)
        for v in x:
            leaves(v, key, out, rows, nested or table)
    elif isinstance(x, (int, float)) and not isinstance(x, bool):
        out.append(round(float(x), 2))
    return out, rows[0]


def excel_numbers(content):
    wb = load_workbook(io.BytesIO(content), read_only=True, data_only=True)
    nums, rows = set(), 0
    for ws in wb.worksheets:
        for row in ws.iter_rows(values_only=True):
            rows += 1
            for v in row:
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    nums.add(round(float(v), 2))
                elif isinstance(v, str):
                    for m in RS.findall(v):
                        digits = m.replace("Rs", "").replace(",", "").replace(" ", "")
                        try:
                            nums.add(round(float(digits), 2))
                        except ValueError:
                            pass
    return nums, rows


def audit(company, owner, problems, counts):
    s = session(company, owner)
    catalog = s.get(f"{API}/reports/catalog", timeout=60).json()
    for section in catalog["sections"]:
        for report in section["reports"]:
            endpoint = report["endpoint"].strip("/")
            if endpoint.count("/") != 1 or "{" in endpoint:
                counts["not_section_slug"] += 1
                continue
            sec, slug = endpoint.split("/")
            j = s.get(f"{API}/reports/{endpoint}", params={"period": "fy"}, timeout=240)
            x = s.get(f"{API}/reports/export/{sec}/{slug}", params={"format": "excel", "period": "fy"}, timeout=240)
            tag = f"{company['code']} {endpoint}"
            if j.status_code != 200 or x.status_code != 200:
                if j.status_code in (400, 409, 422) and x.status_code in (400, 409, 422):
                    counts["both_refused_needs_filter"] += 1   # needs a filter (party etc.): both doors refuse
                else:
                    problems.append(f"{tag}: JSON {j.status_code} / Excel {x.status_code}")
                continue
            numbers, json_rows = leaves(j.json())
            have, excel_rows = excel_numbers(x.content)
            missing = [n for n in set(numbers) if n not in have and -n not in have]
            counts["reports"] += 1
            counts["numbers"] += len(numbers)
            if missing:
                problems.append(f"{tag}: {len(missing)} of {len(set(numbers))} numbers not in Excel, e.g. {sorted(missing, key=abs)[-3:]}")
            if excel_rows < json_rows:
                problems.append(f"{tag}: Excel rows {excel_rows} < JSON rows {json_rows}")


def main(codes):
    db = database()
    problems, counts = [], Counter()
    for company, owner in people(db, codes or ["ST7301", "FU1750"], owners=True):
        audit(company, owner, problems, counts)
    print("counts", dict(counts), "problems", len(problems))
    for line in problems[:25]:
        print(" ", line)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
