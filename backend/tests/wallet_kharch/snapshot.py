"""Before/after proof: every parameter-free business GET of WA2606, flattened to numeric leaves.
python tests/wallet_kharch/snapshot.py before|after   then   python tests/wallet_kharch/snapshot.py diff"""
import json
import sys
import time
import concurrent.futures as cf
from pathlib import Path

import requests
from dotenv import dotenv_values

BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
HERE = Path(__file__).parent
POLICIES = json.loads((HERE.parents[1] / "access_control/route_policies.json").read_text())
SKIP = ("excel", "export", "/pdf", "csv", "download", "/ceo", "/auth", "backups", "statement", "/files", "jobs", "readyz", "livez",
        "health", "debug", "ci/", "seed", "async-export", "documents", "kharch-categories", "wallet-links", "test-tools")
RANGE = {"from_date": "2026-04-01", "to_date": "2026-11-30", "date_from": "2026-04-01", "date_to": "2026-11-30",
         "start_date": "2026-04-01", "end_date": "2026-11-30", "period": "custom"}
VOLATILE = ("time", "_ms", "generated", "elapsed", "revision", "duration", "age", "seconds", "cache", "latency", "_at")


def flat(value, prefix, out):
    if isinstance(value, dict):
        for k, v in value.items():
            flat(v, f"{prefix}.{k}", out)
    elif isinstance(value, list):
        for i, v in enumerate(value[:300]):
            flat(v, f"{prefix}[{i}]", out)
    elif isinstance(value, (int, float)) and not isinstance(value, bool):
        if not any(w in prefix.lower() for w in VOLATILE):
            out[prefix] = round(float(value), 2)


def grab(session, path, params):
    try:
        for _ in range(8):
            r = session.get(f"{BASE}{path}", params=params, timeout=90)
            if r.status_code not in (429, 423, 503):
                break
            time.sleep(float(r.headers.get("Retry-After") or 3))
        if r.status_code != 200 or "json" not in r.headers.get("content-type", ""):
            return {"__status": r.status_code}
        out = {}
        flat(r.json(), "", out)
        return out
    except Exception as exc:  # noqa: BLE001
        return {"__error": str(exc)[:80]}


def snap(name):
    st = json.loads((HERE / "state.json").read_text())
    session = requests.Session()
    session.headers.update({"Authorization": f"Bearer {st['token']}"})
    paths = sorted({k.split(" ", 1)[1] for k, v in POLICIES.items() if k.startswith("GET ") and "{" not in k
                    and v.get("kind") == "business" and not any(w in k.lower() for w in SKIP)})
    jobs = [(p, label, params) for p in paths for label, params in (("plain", {}), ("range", RANGE))]
    result = {}
    with cf.ThreadPoolExecutor(3) as pool:
        for (p, label, _), data in zip(jobs, pool.map(lambda j: grab(session, j[0], j[2]), jobs)):
            result[f"{p}#{label}"] = data
    (HERE / f"snap_{name}.json").write_text(json.dumps(result))
    print(name, len(paths), "endpoints")


def diff():
    a, b = (json.loads((HERE / f"snap_{n}.json").read_text()) for n in ("before", "after"))
    for key in sorted(set(a) | set(b)):
        x, y = a.get(key, {}), b.get(key, {})
        changed = [(k, x.get(k), y.get(k)) for k in sorted(set(x) | set(y)) if x.get(k) != y.get(k)]
        if changed and not any(w in key for w in ("audit-logs", "cache/stats", "company-reset", "employee-tracking")):
            print(f"\n## {key}  ({len(changed)} changed)")
            for k, before, after in changed[:25]:
                print(f"   {k}: {before} -> {after}")


if __name__ == "__main__":
    diff() if sys.argv[1] == "diff" else snap(sys.argv[1])
