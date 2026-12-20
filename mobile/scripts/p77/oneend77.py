"""Phase 77 (test-side, curl GETs): the panel sends only the end the owner changed (src/filters/model.ts put), so every
report with From and To is asked with only From = 10 Dec and only To = 10 Dec; any answer other than 200 is listed.
usage: python3 scripts/p77/oneend77.py  → /tmp/p77/oneend.json
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(__file__))
from web77 import CUT, gate, get, screens  # noqa: E402


def ask(rep):
    keys = {f["key"] for f in rep["filters"] if not f["hidden"]}
    if not {"date_from", "date_to"} <= keys or rep["id"] == "universal-report":
        return []
    out = []
    for k in ("date_from", "date_to"):
        p = {**gate(rep, k), k: CUT}
        r = get(f"/reports/{rep['id']}?" + "&".join(f"{a}={b}" for a, b in p.items()))
        out.append({"report": rep["id"], "only": k, "status": r["status"], "detail": (r["body"] or {}).get("detail") if isinstance(r["body"], dict) else None})
    return out


def main():
    reps = [r for _, r in screens(get("/catalog")["body"])]
    with ThreadPoolExecutor(3) as ex:
        rows = [x for xs in ex.map(ask, reps) for x in xs]
    json.dump(rows, open("/tmp/p77/oneend.json", "w"), ensure_ascii=False, indent=1)
    bad = [r for r in rows if r["status"] != 200]
    print("asked", len(rows), "not 200", len(bad))
    for r in bad:
        print(" ", r)


if __name__ == "__main__":
    main()
