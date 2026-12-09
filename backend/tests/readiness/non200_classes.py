"""Plan 10 Dec, pocket 6: every request of the last safety capture (k10) that did not answer 200, asked again (read only, live Preview) and
put in a class with its reason. Output: test_reports/safety_net/non200_classes.json."""
import collections
import json
import os
import re
import sys

import requests

sys.path.insert(0, "/app/backend")
sys.path.insert(0, "/app/backend/tests/loadtest")
os.chdir("/app/backend")
from dotenv import load_dotenv  # noqa: E402

load_dotenv("/app/backend/.env")
import fixture  # noqa: E402
from auth import create_access_token  # noqa: E402

ORIGIN = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0]
db = fixture.mongo()
CLASSES = [   # (class, test on path + answer, why this is the right answer)
    ("refused: CEO / platform only", lambda p, s, d: s == 403 and (p.startswith("/api/ceo/") or p.startswith("/api/seed/")),
     "Company owner is not the platform CEO: refusing is correct"),
    ("not found: nothing of that kind for the sample id", lambda p, s, d: s == 404,
     "The capture fills every {id} with a sample of the same company; that record kind does not exist for it (no logo / certificate / source challan / fee entry)"),
    ("refused: needs a different input", lambda p, s, d: s == 400, "The screen always sends the missing / matching input; the capture's generic query does not"),
    ("refused: not that kind of entry", lambda p, s, d: s == 409, "Asked for a jama / receipt position of an entry that is not an original jama / receipt"),
]


def real(url):
    return re.sub(r"<[a-z_]+:([^<>]+)>", r"\1", url)


def run(code):
    c = db.companies.find_one({"code": code})
    u = db.users.find_one({"company_id": c["id"], "is_owner": True})
    h = {"Authorization": "Bearer " + create_access_token({"user_id": u["id"], "company_id": c["id"], "pv": u.get("pin_version", 0)})}
    rows = json.load(open("/app/test_reports/safety_net/k10.json"))["companies"][code]["rows"]
    out = []
    for url, r in sorted(rows.items()):
        if r.get("status") == 200:
            continue
        got = requests.get(ORIGIN + real(url), headers=h, timeout=60)
        try:
            detail = str(got.json().get("detail", ""))[:120]
        except ValueError:
            detail = got.text[:120]
        path = url.split("?")[0]
        name, why = next(((n, w) for n, test, w in CLASSES if test(path, got.status_code, detail)), ("UNEXPLAINED", ""))
        out.append({"url": re.sub(r"<([a-z_]+):[^<>]+>", r"{\1}", url), "status_then": r.get("status"), "status_now": got.status_code, "detail": detail, "class": name, "why": why})
    return out


if __name__ == "__main__":
    report = {code: run(code) for code in ("ST7301", "WA2606")}
    json.dump(report, open("/app/test_reports/safety_net/non200_classes.json", "w"), indent=1)
    for code, rows in report.items():
        print(code, len(rows), dict(collections.Counter(r["class"] for r in rows)))
        for r in rows:
            if r["class"] == "UNEXPLAINED" or r["status_now"] != r["status_then"]:
                print("  !", r["status_then"], r["status_now"], r["url"][:90], r["detail"][:80])
        for k, g in collections.Counter((r["status_now"], r["detail"][:70]) for r in rows).most_common(40):
            print("   ", k, g)
