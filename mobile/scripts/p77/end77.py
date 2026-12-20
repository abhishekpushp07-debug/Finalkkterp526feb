"""Phase 77 end (test-side): phones [] (GET /api/owner-app-links) and pins [] (GET /pins) per test company, then
POST /api/owner-app/v1/sign-out for every session this phase opened (a sign-out ends all of that person's sessions).
usage: python3 scripts/p77/end77.py [--sign-out]
"""
import json
import subprocess
import sys

sys.path.insert(0, __file__.rsplit("/", 2)[0] + "/offline-checks")
from record import API, SITE, TOK, UA, token  # noqa: E402


def curl(method, url, tok):
    out = subprocess.run(["curl", "-s", "-m", "60", "-A", UA, "-X", method, "-H", f"Authorization: Bearer {tok}", "-w", "\n%{http_code}", url],
                         capture_output=True, timeout=70)
    data, _, code = out.stdout.rpartition(b"\n")
    try:
        return int(code), json.loads(data or b"null")
    except Exception:  # noqa: BLE001
        return int(code or 0), data[:200].decode("utf-8", "replace")


def main():
    for co in ("ST7301", "WA2606", "TE3200"):
        t = token(co, "owner")
        st, links = curl("GET", SITE + "/api/owner-app-links", t)
        items = links if isinstance(links, list) else (links or {}).get("links", (links or {}).get("items", [])) if isinstance(links, dict) else links
        sp, pins = curl("GET", API + "/pins", t)
        print(co, "phones", st, items, "pins", sp, (pins or {}).get("reports", pins) if isinstance(pins, dict) else pins)
    if "--sign-out" in sys.argv:
        toks = json.load(open(TOK))
        for k, v in toks.items():
            print("sign-out", k, curl("POST", API + "/sign-out", v["token"])[0])


if __name__ == "__main__":
    main()
