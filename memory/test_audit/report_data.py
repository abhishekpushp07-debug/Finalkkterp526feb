"""Turn census + mutant results into the audit tables (prints markdown, writes data/summary.json)."""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path("/app/memory/test_audit/data")
CAT = [
    ("stale login (old password, old or deleted company)", r"Invalid credentials|Login failed|login failed|Invalid company|company not found|GC0001|XX0000|LO2600|TE4676|TE1475|IT5105|PE9301|password|401"),
    ("rate limit (too many logins)", r"429|Too many|rate"),
    ("photo storage switched off in the test copy", r"storage|Storage|503|supabase|Supabase|photo"),
    ("guide files / outside paths", r"guide files|BadZipFile|No such file"),
    ("cannot import / collect", r"ModuleNotFoundError|ImportError|SyntaxError|collect"),
    ("setup broke (fixture, missing seed data)", r"on setup|StopIteration|fixture|KeyError|IndexError|TypeError|NoneType"),
    ("assertion failed", r"AssertionError|assert"),
]


def cat(text):
    for name, rx in CAT:
        if re.search(rx, text or ""):
            return name
    return "other"


def census():
    rows = {}
    for j in sorted(DATA.glob("census_*.jsonl")):
        for l in j.read_text().splitlines():
            if l.strip():
                r = json.loads(l)
                rows[r["file"]] = r
    return list(rows.values())


def main():
    rows = census()
    tests = Counter()
    st = Counter()
    reasons = Counter()
    files_green = files_dead = files_mixed = 0
    scripts = Counter()
    by_dir = defaultdict(Counter)
    for r in rows:
        st[r["status"]] += 1
        d = "/".join(r["file"].split("/")[:3]) if r["file"].startswith("backend/tests/") and r["file"].count("/") > 2 else r["file"].split("/")[0] + "/" + r["file"].split("/")[1]
        if r["file"].split("/")[-1].startswith("check_"):
            scripts[r["status"]] += 1
            continue
        c = r.get("counts") or {}
        for k, v in c.items():
            tests[k] += v
            by_dir[d][k] += v
        good, bad = c.get("PASSED", 0), c.get("FAILED", 0) + c.get("ERROR", 0)
        if r["status"] != "ran":
            files_dead += 1
        elif good and not bad:
            files_green += 1
        elif not good:
            files_dead += 1
        else:
            files_mixed += 1
        for line in r.get("reasons") or []:
            reasons[cat(line)] += 1
    out = {"files": len(rows), "status": st, "tests": tests, "pytest_files_all_green": files_green, "pytest_files_mixed": files_mixed,
           "pytest_files_nothing_passes": files_dead, "check_scripts": scripts, "failure_reasons_sampled": reasons,
           "by_dir": {k: dict(v) for k, v in by_dir.items()}}
    muts = []
    for f in sorted((DATA / "mutants").glob("*.json")):
        d = json.loads(f.read_text())
        muts.append({"id": f.stem, "title": d["title"], "verdict": d["verdict"], "killed": len(d["killed_by"]), "baseline_passed": d["baseline_passed"],
                     "killers": sorted({k.split("::")[0] for k in d["killed_by"]})})
    out["mutants"] = muts
    (DATA / "summary.json").write_text(json.dumps(out, indent=1, default=dict))
    total = sum(tests.values())
    print(f"files run {len(rows)}; status {dict(st)}")
    print(f"tests {total}: " + ", ".join(f"{k} {v} ({100 * v / max(total, 1):.0f}%)" for k, v in tests.most_common()))
    print(f"pytest files: all green {files_green}, mixed {files_mixed}, nothing passes {files_dead}; check scripts {dict(scripts)}")
    print("failure reasons (from short summaries):", dict(reasons.most_common()))
    for m in muts:
        print(m["id"], m["verdict"], m["killed"], "/", m["baseline_passed"], m["title"], m["killers"][:3])


if __name__ == "__main__":
    main()
