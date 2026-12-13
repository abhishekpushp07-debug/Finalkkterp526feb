"""Census: run every test file once in the separate census environment (own mongod 27019, own server 8032) and record what really happens."""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

N = int(sys.argv[1])          # env number; optional 2nd arg = how many workers share the list (default 3)
ROOT = Path(f"/tmp/audit/env{N}")
DATA = Path("/app/memory/test_audit/data")
OUT = DATA / f"census_w{N}.jsonl"
LINE = re.compile(r"^(\S+::\S+?)(?:\s+<-\s+\S+)?\s+(PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS)\b")
SUM = re.compile(r"=+ (.*?) in [\d\.]+s")
BAD = re.compile(r"BAD\s+(\d+)")
CRON = re.compile(r"/api/cron")


def files():
    out = [p for d in (ROOT / "backend/tests", ROOT / "tests") for p in d.rglob("test_*.py") if "loadtest" not in p.parts]
    out += sorted((ROOT / "backend/tests/owner_app_v4").glob("check_*.py"))
    return sorted(set(out))


def run(p):
    rel = str(p.relative_to(ROOT))
    text = p.read_text(errors="ignore")
    if CRON.search(text):
        return {"file": rel, "status": "not run (touches /api/cron)"}
    t0 = time.time()
    if p.name.startswith("check_"):
        cmd = f"COLUMNS=320 {ROOT}/run.sh timeout 240 /root/.venv/bin/python {p}"
    else:
        cmd = f"COLUMNS=320 {ROOT}/run.sh timeout 240 /root/.venv/bin/python -m pytest {p} -v -p no:cacheprovider -o addopts= -rfE --tb=line -q"
        cmd = cmd.replace(" -q", "")
    try:
        r = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=300)
        out, code = r.stdout + r.stderr, r.returncode
    except subprocess.TimeoutExpired as e:
        out, code = (e.stdout or b"").decode(errors="ignore") if isinstance(e.stdout, bytes) else (e.stdout or ""), 124
    res = {"file": rel, "secs": round(time.time() - t0, 1), "exit": code}
    if p.name.startswith("check_"):
        bad = BAD.findall(out)
        res["status"] = ("timeout" if code == 124 else "pass" if code == 0 and (not bad or bad[-1] == "0") else
                         "BAD printed, exit 0" if code == 0 else "crash")
        res["bad"] = bad[-1] if bad else None
        res["tail"] = out[-300:]
        return res
    states = {}
    for line in out.splitlines():
        m = LINE.match(line.strip())
        if m:
            states[m.group(1)] = m.group(2)
    counts = {}
    for s in states.values():
        counts[s] = counts.get(s, 0) + 1
    res["counts"] = counts
    res["status"] = "timeout" if code == 124 else ("collection error" if not states and code not in (0, 5) else "ran")
    res["reasons"] = [l[:260] for l in out.splitlines() if l.startswith(("FAILED ", "ERROR ")) or re.match(r"^/\S+\.py:\d+: ", l)][:80]
    s = SUM.findall(out)
    res["summary"] = s[-1] if s else out[-200:]
    return res


def main():
    done = set()
    for j in DATA.glob("census_*.jsonl"):
        done |= {json.loads(l)["file"] for l in j.read_text().splitlines() if l.strip()}
    todo = [p for p in files() if str(p.relative_to(ROOT)) not in done]
    parts = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    todo = todo[(N - 2) % parts::parts]
    print("to run", len(todo), flush=True)
    with OUT.open("a") as f:
        for i, p in enumerate(todo, 1):
            res = run(p)
            f.write(json.dumps(res) + "\n")
            f.flush()
            if i % 20 == 0:
                print(i, "files", flush=True)


if __name__ == "__main__":
    sys.exit(main())
