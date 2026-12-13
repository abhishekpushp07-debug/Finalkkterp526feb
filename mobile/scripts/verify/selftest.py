"""Test-side only: proves the R-2 compare catches a wrong value. Takes a saved result (answer + what the screen drew),
changes one value of every kind in the answer, and expects the compare to report each change.
  python3 scripts/verify/selftest.py <report id>"""
import copy
import json
import sys

sys.path.insert(0, __import__("os").path.dirname(__file__))
from harness import RES, compare, expect  # noqa: E402

rid = sys.argv[1]
r = json.load(open(f"{RES}/{rid}.json"))
ans, got = r["answer"], r["got"]
base_n, base_bad = compare(expect(ans["blocks"], "b")[0], got)
print(f"{rid}: unchanged answer -> {base_n} values, {len(base_bad)} differ")
caught, tried = 0, 0
for i, b in enumerate(ans["blocks"]):
    for path in (("items", 0, "value"), ("rows", 0, None), ("value",), ("items", 0, 1), ("text",)):
        a2 = copy.deepcopy(ans)
        x = a2["blocks"][i]
        try:
            if path[0] == "rows":
                row = x["rows"][0]
                k = next(k for k, v in row.items() if isinstance(v, (int, float)) and not isinstance(v, bool))
                row[k] = row[k] + 1
            elif path == ("items", 0, "value"):
                x["items"][0]["value"] = (x["items"][0]["value"] or 0) + 1
            elif path == ("value",):
                x["value"] = (x["value"] or 0) + 1
            elif path == ("items", 0, 1):
                x["items"][0][1] = str(x["items"][0][1]) + "X"
            else:
                x["text"] = x["text"] + "X"
        except (KeyError, IndexError, TypeError, StopIteration):
            continue
        tried += 1
        n, bad = compare(expect(a2["blocks"], "b")[0], got)
        if len(bad) > len(base_bad):
            caught += 1
        else:
            print("NOT CAUGHT", i, x.get("type"), path)
print(f"changes caught {caught}/{tried}")
