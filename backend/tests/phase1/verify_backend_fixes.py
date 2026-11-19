"""Lock / cache / 410 checks for the site status door (FU1750 owner). Leaves every site as it found it."""
import json
import sys
import time

import requests
from dotenv import dotenv_values

BASE = dotenv_values("/app/frontend/.env")["REACT_APP_BACKEND_URL"].rstrip("/")
TOKEN_FILE = "/tmp/fu_owner_token"


def session():
    s = requests.Session()
    try:
        s.headers["Authorization"] = f"Bearer {open(TOKEN_FILE).read().strip()}"
        if s.get(f"{BASE}/api/auth/me", timeout=60).status_code == 200:
            return s
    except FileNotFoundError:
        pass
    r = s.post(f"{BASE}/api/auth/login", json={"company_code": "FU1750", "phone": "9017532522"}, timeout=120)
    r.raise_for_status()
    open(TOKEN_FILE, "w").write(r.json()["token"])
    s.headers["Authorization"] = f"Bearer {r.json()['token']}"
    return s


def main():
    s, out = session(), {}
    r = s.get(f"{BASE}/api/masters/units", timeout=60)
    out["masters_cache"] = [r.status_code, r.headers.get("Cache-Control")]
    overview = s.get(f"{BASE}/api/site-inactive/overview", timeout=120).json()
    sites = [x for x in overview["sites"] if not x["is_office"]]
    out["sites"] = [(x["name"], x["status"]) for x in sites]
    probe = sites[0]["id"]
    out["legacy_patch"] = [s.patch(f"{BASE}/api/sites/{probe}/status", json=body, timeout=60).status_code
                           for body in ({}, {"status": "inactive"}, {"anything": [1, 2]}, None)]
    out["legacy_put"] = s.put(f"{BASE}/api/sites/{probe}/lifecycle", json={"status": "archived"}, timeout=60).status_code
    if "--flip" in sys.argv:
        target = next(x for x in sites if x["status"] == "inactive")
        steps = [("reactivate", {"reason": "Phase1 lock check"}),
                 ("deactivate", {"reason": "Phase1 lock check", "confirm_name": target["name"]})]
        for verb, body in steps:
            started = time.time()
            r = s.post(f"{BASE}/api/site-inactive/{target['id']}/{verb}", json=body, timeout=600)
            data = r.json()
            proof = (data.get("event") or {}).get("proof") or (data.get("detail") or {}).get("proof") if isinstance(data, dict) else None
            out[verb] = {"status": r.status_code, "seconds": round(time.time() - started, 1),
                         "equal": (proof or {}).get("equal"), "numbers_checked": (proof or {}).get("numbers_checked"),
                         "attempts": (proof or {}).get("attempts"),
                         "unavailable": [x["label"] for x in (proof or {}).get("reports", []) if not x.get("available")],
                         "detail": None if proof else data}
            if r.status_code != 200:
                break
        after = s.get(f"{BASE}/api/site-inactive/overview", timeout=120).json()
        out["sites_after"] = [(x["name"], x["status"]) for x in after["sites"] if not x["is_office"]]
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
