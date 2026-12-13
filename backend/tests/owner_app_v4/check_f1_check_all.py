"""F1: phone "Check everything" (GET /check) — a report that needs a pick is checked with a sample pick, never counted as an error.
Read-only, over the running server: python check_f1_check_all.py [before.json]. Exits 1 on any BAD line."""
import json
import sys

import probe

BAD = []
PEOPLE = [("ST7301", None), ("ST7301", "phone:9111107302"), ("ST7301", "phone:9111107303"), ("WA2606", None)]


def who(code, ref):
    if not ref:
        return None
    c = probe.db.companies.find_one({"code": code})
    return probe.db.users.find_one({"company_id": c["id"], "phone": ref.split(":")[1]})["id"]


def line(ok, text):
    print("OK " if ok else "BAD", text)
    if not ok:
        BAD.append(text)


def same(row, old):
    keep = lambda r: {k: v for k, v in r.items() if k != "checked_at"}  # noqa: E731
    return keep(row) == keep(old)


def check(code, ref, before):
    r = probe.get(code, "/api/owner-app/v1/check", who(code, ref))
    line(r.status_code == 200, f"{code} {ref or 'owner'}: /check answers {r.status_code}")
    d = r.json()
    rows = d["reports"]
    failing = [x["report"]["id"] for x in rows if not x["ok"] and not x.get("nothing_to_pick") and not (x.get("nothing_to_compare") and not x.get("error"))]
    line(d["ok"] and not failing, f"{code} {ref or 'owner'}: overall ok={d['ok']} ({len(rows)} reports, failing {failing})")
    picked = [x for x in rows if x.get("picked")]
    line(all(x["error"] is None and x["filters_checked"] for x in picked), f"{code} {ref or 'owner'}: {len(picked)} sample-picked reports opened with the pick")
    line(not any("choose first" in (x["error"] or "") or "pehle ek" in (x["error"] or "") for x in rows if not x.get("nothing_to_pick")),
         f"{code} {ref or 'owner'}: no 'choose first' error left outside nothing_to_pick {d.get('nothing_to_pick')}")
    line(d["nothing_to_pick"] == [x["report"]["id"] for x in rows if x.get("nothing_to_pick")], f"{code} {ref or 'owner'}: nothing_to_pick list = its rows")
    if before:
        old = {x["report"]["id"]: x for x in before["reports"]}
        moved = [x["report"]["id"] for x in rows if not x.get("picked") and not x.get("nothing_to_pick") and not same(x, old.get(x["report"]["id"], {}))]
        line(not moved and set(old) == {x["report"]["id"] for x in rows}, f"{code} owner: every other report's check unchanged (moved {moved[:5]})")
    return d


if __name__ == "__main__":
    before = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else None
    for code, ref in PEOPLE:
        out = check(code, ref, before if (code, ref) == ("ST7301", None) else None)
        json.dump(out, open(f"/app/memory/f1/after_{code}_{(ref or 'owner').replace(':', '_')}.json", "w"), default=str)
    print("BAD", len(BAD))
    sys.exit(1 if BAD else 0)
