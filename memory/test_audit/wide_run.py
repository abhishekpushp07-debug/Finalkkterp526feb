"""Wide net for the mutants that survived their first guardians (one disposable env only: /tmp/audit/env1).
Bills: M02+M03+M14 together first (if that survives, none of the three is caught); split only if it is caught."""
import json
import shutil
import sys
import time
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("m", "/app/memory/test_audit/mutate.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
SETS = json.load(open("/app/memory/test_audit/data/wide_sets_small.json"))
BY_ID = {x[0]: x for x in m.MUTANTS}
OUT = Path("/app/memory/test_audit/data/mutants")
PLAN = [("BILLS", [["M02", "M03", "M14"]]), ("COMPANY", [["M08"]]), ("STOCK", [["M10"]])]


def mutate(ids):
    files = sorted({BY_ID[i][2] for i in ids})
    for f in files:
        keep = Path("/tmp/audit/orig") / f
        keep.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(m.BACK / f, keep)
    for i in ids:
        _, _, f, old, new, _ = BY_ID[i]
        p = m.BACK / f
        t = p.read_text()
        assert t.count(old) == 1, (i, t.count(old))
        p.write_text(t.replace(old, new))
    return files


def run(set_name, ids, base):
    files = SETS[set_name]
    t1 = time.time()
    changed = mutate(ids)
    try:
        mut = m.run_set(files, "W" + "_".join(ids) + "_mut")
    finally:
        for f in changed:
            m.restore(f)
    killed, _ = m.verdict(base, mut)
    name = "W" + "+".join(ids)
    res = {"id": name, "title": " + ".join(BY_ID[i][1] for i in ids), "set": set_name, "files": files,
           "baseline_passed": sum(1 for b in base for s in b["tests"].values() if s == "passed"),
           "killed_by": killed, "verdict": "KILLED" if killed else "SURVIVED", "secs": round(time.time() - t1),
           "baseline": [{k: v for k, v in b.items() if k != "tests"} | {"counts": m.count(b["tests"])} for b in base],
           "mutant": [{k: v for k, v in x.items() if k != "tests"} | {"counts": m.count(x["tests"])} for x in mut]}
    (OUT / f"{name}.json").write_text(json.dumps(res, indent=1))
    print(name, "wide", res["verdict"], len(killed), "of", res["baseline_passed"], res["secs"], "s", flush=True)
    return killed


def main():
    for set_name, groups in PLAN:
        t0 = time.time()
        base = m.run_set(SETS[set_name], f"W{set_name}_base")
        print(set_name, "baseline", sum(1 for b in base for s in b["tests"].values() if s == "passed"), "passing;", round(time.time() - t0), "s", flush=True)
        for ids in groups:
            if run(set_name, ids, base) and len(ids) > 1:
                for i in ids:
                    run(set_name, [i], base)
    m.fresh()


if __name__ == "__main__":
    sys.exit(main())
