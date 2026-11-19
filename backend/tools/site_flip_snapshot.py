"""Read-only proof tool: snapshot every parameter-free GET report/list route, then diff two snapshots.

  python tools/site_flip_snapshot.py snap <name> [site_id]
  python tools/site_flip_snapshot.py diff <a> <b>
"""
import json
import re
import sys
import time
from pathlib import Path

import requests
from dotenv import dotenv_values

OUT = Path("/tmp/siteflip")
BASE = "http://localhost:8001"
COMPANY, PHONE = "FU1750", "9017532522"
SKIP = re.compile(r"/api/(auth|health|ceo|backup|backups|business-commands|seed|ci|debug|support|global-audit|access-control|"
                  r"site-inactive|documents|upload|files|readyz|livez|notifications|audit-logs|perf|metrics|async-export|export)"
                  r"|export|download|pdf|xlsx|csv|excel")
VOLATILE = {"computed_at", "generated_at", "time_ms", "perf", "elapsed_ms", "timestamp", "server_time", "request_id",
            "db_queries", "cache", "cached", "took_ms", "duration_ms", "query_time_ms", "generated_on", "as_of_time",
            "cache_hit", "elapsed", "perf_ms", "checked_at", "last_login", "logins", "login_count", "latency_ms", "computed_in_ms", "response_time_ms", "fetched_at", "now", "age_seconds"}


def routes():
    policies = json.loads(Path(__file__).resolve().parents[1].joinpath("access_control/route_policies.json").read_text())
    found = []
    for identity, policy in policies.items():
        method, path = identity.split(" ", 1)
        if method != "GET" or "{" in path or policy.get("kind") != "business" or SKIP.search(path):
            continue
        found.append(path)
    return sorted(found)


def scrub(value):
    if isinstance(value, dict):
        return {k: scrub(v) for k, v in sorted(value.items()) if k not in VOLATILE}
    if isinstance(value, list):
        return [scrub(v) for v in value]
    return value


def snap(name, site_id=None):
    OUT.mkdir(exist_ok=True)
    session = requests.Session()
    login = session.post(f"{BASE}/api/auth/login", json={"company_code": COMPANY, "phone": PHONE}, timeout=120)
    login.raise_for_status()
    session.headers["Authorization"] = f"Bearer {login.json()['token']}"
    wide = {"from_date": "2026-01-01", "to_date": "2026-12-31", "date_from": "2026-01-01", "date_to": "2026-12-31"}
    variants = {"default": {}, "wide": wide}
    if site_id:
        variants["site"] = {**wide, "site_id": site_id, "site_ids": site_id, "sites": site_id}
    result = {}
    paths = routes()
    for i, path in enumerate(paths):
        for label, params in variants.items():
            for attempt in range(4):
                try:
                    r = session.get(f"{BASE}{path}", params=params, timeout=120)
                except requests.RequestException as error:
                    result[f"{path} [{label}]"] = {"status": "ERR", "body": str(error)[:200]}
                    break
                if r.status_code in (423, 429, 503) and attempt < 3:
                    time.sleep(2 + attempt * 2)
                    continue
                try:
                    body = scrub(r.json())
                except ValueError:
                    body = f"non-json:{len(r.content)}"
                result[f"{path} [{label}]"] = {"status": r.status_code, "body": body}
                break
        if i % 40 == 0:
            print(f"{i}/{len(paths)}", flush=True)
    OUT.joinpath(f"{name}.json").write_text(json.dumps(result, sort_keys=True))
    codes = {}
    for row in result.values():
        codes[row["status"]] = codes.get(row["status"], 0) + 1
    print("DONE", name, len(result), codes, flush=True)


IDS = ("site_id", "id", "kpi_key", "key", "party_id", "item_id", "bank_account_id", "loan_id", "staff_id", "code", "unit", "action",
       "module", "name", "label", "site_name", "party_name", "month", "date", "category", "type", "title")


def flat(value, path="", out=None):
    """Every leaf keyed by where it sits; list rows are keyed by identity so re-ordering is not a change."""
    out = {} if out is None else out
    if isinstance(value, dict):
        for key in sorted(value):
            flat(value[key], f"{path}.{key}", out)
    elif isinstance(value, list):
        if all(not isinstance(v, (dict, list)) for v in value):
            value = sorted(value, key=lambda v: json.dumps(v))
        for i, item in enumerate(value):
            ident = next((f"{k}={item[k]}" for k in IDS if item.get(k) not in (None, "")), None) if isinstance(item, dict) else None
            flat(item, f"{path}[{ident if ident is not None else i}]", out)
    else:
        key, n = path, 1
        while key in out:
            n += 1
            key = f"{path}#{n}"
        out[key] = value
    return out


def diff(a, b, limit=14):
    left, right = (json.loads(OUT.joinpath(f"{n}.json").read_text()) for n in (a, b))
    changed = 0
    for key in sorted(set(left) | set(right)):
        if left.get(key) == right.get(key):
            continue
        fa, fb = flat(left.get(key)), flat(right.get(key))
        rows = [(k, fa.get(k, "<absent>"), fb.get(k, "<absent>")) for k in sorted(set(fa) | set(fb)) if fa.get(k, "<absent>") != fb.get(k, "<absent>")]
        rows = [r for r in rows if not (isinstance(r[1], float) and isinstance(r[2], float) and abs(r[1] - r[2]) < 0.005)]
        if not rows:
            continue
        changed += 1
        print(f"\n### {key}  ({len(rows)} leaves)")
        for k, x, y in rows[:limit]:
            print("   ", k, ":", json.dumps(x)[:80], "->", json.dumps(y)[:80])
    print(f"\nROUTES {len(left)} CHANGED {changed}")


if __name__ == "__main__":
    if sys.argv[1] == "snap":
        snap(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    else:
        diff(sys.argv[2], sys.argv[3])
