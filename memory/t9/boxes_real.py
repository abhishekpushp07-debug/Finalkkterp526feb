"""Read-only: does each website Full Report really change with Site / From / Period? Owner of one company, GET only.
Usage: python3 boxes_real.py CODE PHONE   -> memory/t9/boxes_real_<CODE>.json"""
import json
import os
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

URL = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0]
CAT = json.load(open("/app/backend/owner_app/website_catalogs.json"))["reports"]
DROP = ("generated_at", "server_time", "cached", "cache", "computed_at", "as_of_time")


def body(s, endpoint, params):
    if "{party_id}" in endpoint:
        return None
    r = s.get(f"{URL}/api/reports{endpoint}", params=params, timeout=200)
    if not r.ok:
        return f"HTTP {r.status_code}"
    d = r.json()
    return json.dumps({k: v for k, v in d.items() if k not in DROP} if isinstance(d, dict) else d, sort_keys=True, default=str)


def main(code: str, phone: str) -> None:
    s = login_session(code, phone)
    sites = [x["id"] for x in s.get(f"{URL}/api/sites", params={"limit": 50}, timeout=60).json()["sites"]][:2]
    out = {}
    for r in CAT:
        if r.get("requires_party") or "{party_id}" in r["endpoint"]:
            continue
        e, base = r["endpoint"], {"from_date": "2026-04-01", "to_date": "2026-12-17"}
        all_ = body(s, e, base)
        one, two = (body(s, e, {**base, "site_id": x}) for x in sites)
        early = body(s, e, {**base, "from_date": "2026-11-01"})
        p_fy, p_m = body(s, e, {"period": "fy"}), body(s, e, {"period": "month"})
        out[r["name"]] = {"endpoint": e, "takes": r["takes"], "as_of": bool(r.get("as_of")),
                          "site_changes": all_ != one or all_ != two, "from_changes": all_ != early, "period_changes": p_fy != p_m,
                          "errors": [x for x in (all_, one, two, early, p_fy, p_m) if isinstance(x, str) and x.startswith("HTTP")]}
        print(f"{r['name'][:34]:34} site {out[r['name']]['site_changes']!s:5} from {out[r['name']]['from_changes']!s:5} period {out[r['name']]['period_changes']!s:5} "
              f"declared {','.join(k for k in ('site_id', 'from_date', 'period') if k in r['takes'])} {out[r['name']]['errors'][:1]}", flush=True)
    json.dump({"sites": sites, "reports": out}, open(f"/app/memory/t9/boxes_real_{code}.json", "w"), indent=1)


main(sys.argv[1], sys.argv[2])
os._exit(0)
