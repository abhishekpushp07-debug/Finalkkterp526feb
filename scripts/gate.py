"""Pre-publish gate: one run of the checks that can be trusted, on throwaway copies or read-only (GET as the test companies ST7301 / WA2606).
Never touches live, never starts a night job. python3 /app/scripts/gate.py   ->   one honest line: 'Gate: N passed · F failed · S skipped'.
Red = advice not to publish (the Owner publishes). Results: /app/memory/gate/last.json."""
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

PY, B, V4 = "/root/.venv/bin/python", "/app/backend", "/app/backend/tests/owner_app_v4"
# (what it proves, command, folder, most minutes)
STEPS = [
    ("Money: bill / challan maths, hand examples + 300 bills, screen = phone = server; stock floor and value", "sh /app/scripts/scratch_mongo.sh > /dev/null && "
     f"{PY} -m pytest tests/money_guards -q -p no:cacheprovider", B, 5),
    ("Money guards turn red on 20 planted mistakes (throwaway copies)", f"{PY} tests/money_guards/plant_money_mistakes.py", B, 10),
    ("Company wall: no id of another company on ~750 addresses (2 companies)", f"{PY} tests/walls/check_company_walls.py", B, 15),
    ("Site wall: a site-limited person sees no entry of another site", f"{PY} tests/walls/check_site_walls.py", B, 10),
    ("Walls turn red on planted leaks (throwaway backend copy)", f"{PY} tests/walls/plant_wall_mistakes.py", B, 15),
    ("Phone: Check everything OK for owner, site person, checker, 2 companies", f"{PY} check_f1_check_all.py", V4, 10),
    ("Phone: 13 registers open and tie to the website", f"{PY} check_registers.py", V4, 5),
    ("Phone: Phase 0 reports, rights = website, Home 35 lines", f"{PY} check_g5_phase0.py", V4, 10),
    ("Phone: deep report check (last page, deeper levels)", f"{PY} check_p2_report_deep.py", V4, 10),
    ("Phone: a check with nothing compared is never OK", f"{PY} check_review19_291.py", V4, 5),
    ("Guide 5.0.1 download complete, refuses when a part is missing", f"{PY} check_g5_guide.py", V4, 5),
]


def run(name: str, cmd: str, cwd: str, minutes: int) -> dict:
    t = time.time()
    try:
        p = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=minutes * 60)
        code, tail = p.returncode, (p.stdout + p.stderr).strip().splitlines()[-3:]
    except subprocess.TimeoutExpired:
        code, tail = "timeout", [f"stopped after {minutes} min"]
    return {"name": name, "cmd": cmd, "exit": code, "passed": code == 0, "seconds": round(time.time() - t), "last_lines": tail}


def main() -> int:
    out = Path("/app/memory/gate")
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    for step in STEPS:
        rows.append(run(*step))
        r = rows[-1]
        print(f"{'PASS' if r['passed'] else 'FAIL'} {r['seconds']:>4}s  {r['name']}" + ("" if r["passed"] else f"\n      {' | '.join(r['last_lines'])[:400]}"), flush=True)
    passed = sum(r["passed"] for r in rows)
    line = f"Gate: {passed} passed · {len(rows) - passed} failed · 0 skipped ({sum(r['seconds'] for r in rows) // 60} min)"
    (out / "last.json").write_text(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "line": line, "steps": rows}, indent=1))
    print(line)
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    sys.exit(main())
