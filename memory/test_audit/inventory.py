"""Read-only inventory of every automated test / check file: style, transport, mocks, skips, weak asserts, dead targets."""
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path("/app")
DIRS = [ROOT / "backend/tests", ROOT / "tests", ROOT / "ci", ROOT / "parity", ROOT / "scripts", ROOT / "backend/tools"]
EXTRA = [ROOT / "backend_test.py"]
DEAD = ["GC0001", "XX0000", "LO2600", "TE4676", "TE7134", "TE1475", "IT5105", "PE9301"]
OLD_URL = re.compile(r"https://[a-z0-9\-]+\.preview\.emergentagent\.com")
CURRENT = (ROOT / "frontend/.env").read_text().split("REACT_APP_BACKEND_URL=")[1].split()[0].strip()

P = {
    "test_fn": re.compile(r"^\s*(?:async\s+)?def\s+test_\w+", re.M),
    "assert": re.compile(r"^\s*assert\b", re.M),
    "expect": re.compile(r"\b(expect|check|ok|record|verdict|report)\(\s*[\"f']", re.M),
    "http": re.compile(r"\b(httpx|requests|aiohttp)\b|probe\.(get|post)|API_URL|BASE_URL|REACT_APP_BACKEND_URL"),
    "inproc": re.compile(r"^\s*(from|import)\s+(routers|owner_app|services|server|deps|access_control|journal|core)\b", re.M),
    "db_direct": re.compile(r"pymongo|MongoClient|motor|AsyncIOMotorClient"),
    "db_write": re.compile(r"\.(insert_one|insert_many|update_one|update_many|delete_one|delete_many|replace_one|drop)\("),
    "mock": re.compile(r"unittest\.mock|MagicMock|AsyncMock|\bpatch\(|mock\.patch|monkeypatch|\bclass\s+Fake\w*"),
    "skip": re.compile(r"pytest\.mark\.skip|pytest\.skip\(|skipif|xfail|@unittest\.skip"),
    "status_only": re.compile(r"assert\s+\w+\.status_code\s*==\s*200\s*(,.*)?$", re.M),
    "multi_status": re.compile(r"status_code\s+in\s+[\(\[]\s*\d{3}\s*,\s*\d{3}"),
    "trivial": re.compile(r"assert\s+True\b|assert\s+\w+\s+is\s+not\s+None\s*$|assert\s+isinstance\(|>=\s*0\b|or\s+True\b", re.M),
    "swallow": re.compile(r"except(\s+Exception)?\s*(as\s+\w+)?\s*:\s*\n\s*(pass|continue)\b"),
    "post": re.compile(r"\.(post|put|patch|delete)\(\s*[f\"']"),
    "cron": re.compile(r"/api/cron"),
    "sleep": re.compile(r"time\.sleep\(|asyncio\.sleep\("),
    "main": re.compile(r"__name__\s*==\s*[\"']__main__"),
    "fixed_date": re.compile(r"[\"']20(2[4-7])-\d{2}-\d{2}[\"']"),
}


def files():
    out = []
    for d in DIRS:
        for p in d.rglob("*.py"):
            n = p.name
            if "loadtest" in p.parts and not n.startswith(("test_", "check_")):
                continue
            if n.startswith(("test_", "check_")) or n.endswith("_test.py") or "verify" in n or "journey" in n or "gate" in n or d.name in ("ci", "parity"):
                out.append(p)
    return sorted(set(out + [x for x in EXTRA if x.exists()]))


def endpoints(text):
    segs = re.findall(r"/api/([a-z0-9][a-z0-9_\-]*)", text)
    return Counter(segs)


def main():
    rows = []
    for p in files():
        t = p.read_text(errors="ignore")
        r = {"file": str(p.relative_to(ROOT)), "lines": t.count("\n") + 1}
        for k, rx in P.items():
            r[k] = len(rx.findall(t))
        r["dead_company"] = [c for c in DEAD if c in t]
        r["old_url"] = sorted({u for u in OLD_URL.findall(t) if u != CURRENT})
        r["endpoints"] = dict(endpoints(t).most_common(6))
        r["style"] = "pytest" if r["test_fn"] else ("script" if r["main"] else "module")
        r["transport"] = ("in-process" if r["inproc"] else "") + ("+" if r["inproc"] and r["http"] else "") + ("http" if r["http"] else "") or ("db-only" if r["db_direct"] else "none")
        rows.append(r)
    Path("/app/memory/test_audit/data/inventory.json").write_text(json.dumps(rows, indent=1))
    tot = Counter()
    for r in rows:
        tot["files"] += 1
        tot[f"style:{r['style']}"] += 1
        tot[f"transport:{r['transport']}"] += 1
        tot["test_functions"] += r["test_fn"]
        for k in ("mock", "skip", "status_only", "multi_status", "trivial", "swallow", "cron", "db_write"):
            if r[k]:
                tot[f"files_with_{k}"] += 1
        if r["dead_company"]:
            tot["files_dead_company"] += 1
        if r["old_url"]:
            tot["files_old_url"] += 1
        if r["post"] or r["db_write"]:
            tot["files_that_write"] += 1
        if not r["assert"] and r["style"] == "pytest":
            tot["pytest_files_without_assert"] += 1
    by_dir = defaultdict(lambda: Counter())
    for r in rows:
        d = "/".join(r["file"].split("/")[:3])
        by_dir[d]["files"] += 1
        by_dir[d]["tests"] += r["test_fn"]
    print(json.dumps(tot, indent=1))
    for d, c in sorted(by_dir.items(), key=lambda x: -x[1]["files"]):
        print(f"{d:45} files {c['files']:4} test fns {c['tests']:5}")


if __name__ == "__main__":
    sys.exit(main())
