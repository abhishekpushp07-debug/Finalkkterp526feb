"""Read-only (GET): Kai Site Filter proof for every website Full Report. Per report: site_ids=A equals site_id=A (the many-sites path is the
one-site path), and for numbers that add up, A,B = A + B. Usage: python3 sites_real.py CODE PHONE -> memory/t9/sites_real_<CODE>.json"""
import json
import os
import sys

sys.path.insert(0, "/app/backend/tests")
from auth_session_helper import login_session

URL = [line.split("=", 1)[1].strip() for line in open("/app/frontend/.env") if line.startswith("REACT_APP_BACKEND_URL")][0]
CAT = json.load(open("/app/backend/owner_app/website_catalogs.json"))["reports"]
DROP = {"generated_at", "server_time", "computed_at", "cached", "filters", "applied_filters", "site_id", "site_ids", "params"}
ADD = ("total", "amount", "count", "paid", "value", "qty", "balance", "spent", "cost", "outstanding", "billed")


def get(s, endpoint, params):
    r = s.get(f"{URL}/api/reports{endpoint}", params=params, timeout=200)
    return r.json() if r.ok else {"_error": r.status_code}


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if k not in DROP}
    return [clean(v) for v in x] if isinstance(x, list) else x


def numbers(d, path=""):
    out = {}
    if isinstance(d, dict):
        for k, v in d.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out[path + k] = v
            elif isinstance(v, dict):
                out.update(numbers(v, path + k + "."))
    return out


def main(code: str, phone: str) -> None:
    s = login_session(code, phone)
    sites = [x["id"] for x in s.get(f"{URL}/api/sites", params={"limit": 50}, timeout=60).json()["sites"]][:2]
    out = {}
    for r in CAT:
        if r.get("requires_party") or "{party_id}" in r["endpoint"]:
            continue
        e, q = r["endpoint"], {"period": "fy"}
        one, one_many = get(s, e, {**q, "site_id": sites[0]}), get(s, e, {**q, "site_ids": sites[0]})
        a, b, ab = one, get(s, e, {**q, "site_id": sites[1]}), get(s, e, {**q, "site_ids": ",".join(sites)})
        na, nb, nab = numbers(a), numbers(b), numbers(ab)
        adds = [k for k in nab if k in na and k in nb and any(w in k.lower() for w in ADD)]
        wrong = [k for k in adds if round(na[k] + nb[k], 2) != round(nab[k], 2)]
        out[r["name"]] = {"endpoint": e, "same_one_site": clean(one) == clean(one_many), "adds": len(adds), "not_added": wrong[:8],
                          "errors": [x["_error"] for x in (one, one_many, b, ab) if "_error" in x]}
        o = out[r["name"]]
        print(f"{r['name'][:34]:34} one==many {o['same_one_site']!s:5} adds {o['adds']:3} not-added {len(wrong):3} {wrong[:2]} {o['errors']}", flush=True)
    json.dump({"sites": sites, "reports": out}, open(f"/app/memory/t9/sites_real_{code}.json", "w"), indent=1)


main(sys.argv[1], sys.argv[2])
os._exit(0)
