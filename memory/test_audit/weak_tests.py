"""Appendix: every weak or dead test with the defect it lets through and the stronger check it needs (writes WEAK_TESTS.csv)."""
import csv
import json
from pathlib import Path

DATA = Path("/app/memory/test_audit/data")
WHY = {
    "status_only": ("only checks the answer code (200) - a wrong total, wrong rows or another company's rows still pass",
                    "also assert the saved/returned figures equal hand-worked values, and read the record back"),
    "shape_only": ("only checks that a field/list exists or has a type - any number in it passes",
                   "assert exact values (rupees, counts, ids) for a known fixture"),
    "always_true_only": ("assertion can never fail (`or True`, `len(x) >= 0`)",
                         "remove the escape hatch; assert the real condition"),
    "no_assert": ("no assertion at all - passes unless the code throws",
                  "assert the outcome the test name promises"),
    "helper_only": ("relies on a helper; fine if the helper asserts values, weak if it only checks status",
                    "make the helper compare values, not just status"),
}
WHY["refusal_status_only"] = ("checks the refusal code (400/403) but not that nothing was written",
                              "after the refusal, read back and assert no new row, no balance change, no history line")
SRC = {}


def refusal(rel, line):
    import re
    if rel not in SRC:
        SRC[rel] = (Path("/app") / rel).read_text(errors="ignore").splitlines()
    body = "\n".join(SRC[rel][line - 1:line + 60])
    nxt = re.search(r"\n\s*(?:async )?def test_", body[10:])
    body = body[:nxt.start() + 10] if nxt else body
    return bool(re.search(r"status_code\s*(==|in)\s*[\(\[]?\s*4\d\d", body))


DEAD = ("file never passes in the census (old login / deleted company / broken setup) - protects nothing today",
        "rewrite against the ST7301 / WA2606 fixtures or delete it")


def main():
    census = {}
    for j in DATA.glob("census_*.jsonl"):
        for l in j.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                census[r["file"]] = r
    files = json.load(open(DATA / "asserts.json"))["files"]
    rows = []
    for f in files:
        c = census.get(f["file"], {})
        counts = c.get("counts") or {}
        dead = c.get("status") not in ("ran",) or not counts.get("PASSED")
        state = "never passes" if dead else ("some fail" if counts.get("FAILED") or counts.get("ERROR") else "green")
        for t in f["tests"]:
            weak = t["class"] if t["class"] in WHY else None
            if weak == "status_only" and refusal(f["file"], t["line"]):
                weak = "refusal_status_only"
            if dead:
                why, fix = DEAD
                rows.append([f["file"], t["line"], t["name"], "dead file" + (f" + {weak}" if weak else ""), state, why, fix])
            elif weak:
                why, fix = WHY[weak]
                rows.append([f["file"], t["line"], t["name"], weak, state, why, fix])
            elif t["skips"]:
                rows.append([f["file"], t["line"], t["name"], "can skip itself", state,
                             "skips instead of failing when data is missing (or, in some files, when the check itself is violated)",
                             "create the data it needs in a fixture; never skip on a failed check"])
    with open("/app/memory/test_audit/WEAK_TESTS.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "line", "test", "weakness", "file state in census", "defect that can escape", "stronger check needed"])
        w.writerows(rows)
    from collections import Counter
    c = Counter(r[3].split(" + ")[0] for r in rows)
    print(len(rows), "rows;", dict(c))


if __name__ == "__main__":
    main()
