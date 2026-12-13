"""Planted-mistake proof for the walls: a throwaway copy of the backend (in /tmp) gets one mistake, the wall check runs on that copy
(read-only, GET as the test companies) and must turn red. The real backend is never changed. python tests/walls/plant_wall_mistakes.py"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REAL = Path("/app/backend")
MISTAKES = [
    ("audit M08: Bills list loses its company filter", "check_company_walls.py", "routers/transactions.py",
     '    query = {"company_id": user["company_id"], **site_scope(user, site_id)}\n    if search and search.strip(): query.update(await search_filter("bills"',
     '    query = {**site_scope(user, site_id)}\n    if search and search.strip(): query.update(await search_filter("bills"'),
    ("audit M07: a site-limited person sees every site", "check_site_walls.py", "transaction_queries.py",
     'restricted = allowed and not (user.get("is_owner") or user.get("is_admin"))', "restricted = False"),
]


def main() -> int:
    survived = []
    with tempfile.TemporaryDirectory(prefix="wall_plant_") as tmp:
        for name, check, rel, old, new in MISTAKES:
            copy = Path(tmp) / "backend"
            shutil.rmtree(copy, ignore_errors=True)
            shutil.copytree(REAL, copy, ignore=shutil.ignore_patterns("__pycache__", "logs", "*.log"))
            text = (copy / rel).read_text()
            assert old in text, f"{name}: the line to change is not in {rel}"
            (copy / rel).write_text(text.replace(old, new))
            run = subprocess.run([sys.executable, str(copy / "tests/walls" / check)], cwd=copy, env={"BACKEND_DIR": str(copy), "PATH": "/usr/bin:/bin",
                                 "NIGHTLY_CI_SCHEDULER": "disabled", "PYTHONDONTWRITEBYTECODE": "1",
                                 "WALL_PATHS": "^/api/(bills|challans|payments)$"}, capture_output=True, text=True, timeout=900)
            caught = run.returncode == 1 and "BAD" in run.stdout
            print("CAUGHT  " if caught else "SURVIVED", name, "|", (run.stdout.strip().splitlines() or ["(no output)"])[0][:200])
            survived += [] if caught else [name]
    print(f"caught {len(MISTAKES) - len(survived)} of {len(MISTAKES)}; real backend untouched")
    return 1 if survived else 0


if __name__ == "__main__":
    sys.exit(main())
