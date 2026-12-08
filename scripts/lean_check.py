"""Lean check: each file now vs at --base. Fails if a file got longer or gained lint findings (AGENTS.md)."""
import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

APP = Path("/app")
TOOLS = {".py": (APP / "backend", ["ruff", "check", "--config", "ruff.lean.toml", "--output-format", "json", "--exit-zero"]),
         ".js": (APP / "frontend", ["npx", "eslint", "-c", "eslint.lean.config.mjs", "-f", "json", "--no-warn-ignored"])}
TOOLS[".jsx"] = TOOLS[".mjs"] = TOOLS[".cjs"] = TOOLS[".js"]


def findings(path: Path) -> int:
    cwd, cmd = TOOLS[path.suffix]
    out = json.loads(subprocess.run([*cmd, str(path)], cwd=cwd, capture_output=True, text=True).stdout or "[]")
    return len(out) if path.suffix == ".py" else sum(len(f["messages"]) for f in out)


def measure(path: Path) -> tuple[int, int]:
    return len(path.read_text().splitlines()), findings(path)


def at_base(base: str, rel: str, suffix: str) -> tuple[int, int]:
    old = subprocess.run(["git", "show", f"{base}:{rel}"], cwd=APP, capture_output=True, text=True)
    if old.returncode:
        return 0, 0
    cwd = TOOLS[suffix][0]
    with tempfile.NamedTemporaryFile("w", suffix=suffix, dir=cwd, prefix="lean_base_") as f:
        f.write(old.stdout)
        f.flush()
        return measure(Path(f.name))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("files", nargs="+")
    args = ap.parse_args()
    worse = 0
    for name in args.files:
        path = (APP / name).resolve() if not name.startswith("/") else Path(name)
        before, after = at_base(args.base, str(path.relative_to(APP)), path.suffix), measure(path)
        bad = before != (0, 0) and (after[0] > before[0] or after[1] > before[1])
        worse += bad
        print(f"{'WORSE' if bad else 'ok   '} {path.relative_to(APP)}  lines {before[0]} -> {after[0]}  findings {before[1]} -> {after[1]}")
    return 1 if worse else 0


if __name__ == "__main__":
    sys.exit(main())
