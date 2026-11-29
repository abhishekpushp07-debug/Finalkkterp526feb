"""Salary TDS pockets: explain the old-code / new-code difference of one read (totals outside lists, and rows only on one side).
Usage: python tests/tools/t_tds_code_explain.py OLD.json NEW.json "ST7301 /audit-book" [rows-to-show]"""
import json
import sys
from collections import Counter


def scalars(value, where, out):
    if isinstance(value, dict):
        for k, v in value.items():
            scalars(v, f"{where}.{k}", out)
    elif isinstance(value, list):
        out[f"{where}[#]"] = len(value)
        if value and not all(isinstance(x, dict) for x in value):
            out[f"{where}[=]"] = json.dumps(value, sort_keys=True, default=str)[:300]
    else:
        out[where] = value


def lists(value, where, out):
    if isinstance(value, dict):
        for k, v in value.items():
            lists(v, f"{where}.{k}", out)
    elif isinstance(value, list) and value and all(isinstance(x, dict) for x in value):
        out[where] = value


def main(first, second, key, show=4):
    a, b = (json.load(open(f))[key]["body"] for f in (first, second))
    sa, sb = {}, {}
    scalars(a, "", sa)
    scalars(b, "", sb)
    print(f"== {key}: values outside lists")
    for k in sorted(set(sa) | set(sb)):
        x, y = sa.get(k, "<none>"), sb.get(k, "<none>")
        if x != y:
            delta = round(y - x, 2) if all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (x, y)) else ""
            print(f"   {k}: {str(x)[:90]} -> {str(y)[:90]}  {delta}")
    la, lb = {}, {}
    lists(a, "", la)
    lists(b, "", lb)
    for k in sorted(set(la) | set(lb)):
        ca = Counter(json.dumps(r, sort_keys=True, default=str) for r in la.get(k, []))
        cb = Counter(json.dumps(r, sort_keys=True, default=str) for r in lb.get(k, []))
        gone, new = list((ca - cb).elements()), list((cb - ca).elements())
        if gone or new:
            print(f"   list {k}: {len(la.get(k, []))} -> {len(lb.get(k, []))} rows; only old {len(gone)}, only new {len(new)}")
            for side, rows in (("old", gone), ("new", new)):
                for row in rows[:int(show)]:
                    print(f"      {side}: {row[:420]}")


if __name__ == "__main__":
    main(*sys.argv[1:5])
