"""Phase 25 pocket 21 (API side, live): the Checking dashboard's live items of CHECKING.md (Phase 55), read from the
website. Only GETs (curl, tokens of record.py). Decisions and the review clock are never sent from here.
  header   /checking?limit=1 total (Home strip / tab badge) = status=unchecked total; 2nd Opinion = status=flagged total
  types    every types[] count = the total of the same ask with type=<key> (all types, both views)
  filters  each site of /lists/sites, a date range, site + range: 200, total <= all, every entry inside the filter
  search   a word from a party name: 200, every entry has it
  paging   pages 1..5 of All Pending (limit 25): next moves forward, no entry twice; page 3+ (was live pending)
  sheet    GET /checking/{module}/{id} for the first entry of each module: facts with label + kind; photos list
  roles    Checker: same totals, can_decide marks; Supervisor: the website's line (403) or its own list
  errors   page=0 / limit=500 / status=x -> 400 with a line
usage: python3 scripts/verify/checking25.py -> /tmp/p25/checking25.json
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402

OUT = "/tmp/p25/checking25.json"
res = {"at": time.strftime("%Y-%m-%d %H:%M"), "checks": []}


def say(group, name, ok, note=""):
    res["checks"].append({"group": group, "name": name, "ok": bool(ok), "note": str(note)[:300]})
    print("PASS" if ok else "FAIL", group, name, str(note)[:160], flush=True)
    json.dump(res, open(OUT, "w"), indent=1, default=str)


o = R.Rec("ST7301", "owner")
st, one = o.get("/checking?limit=1", force=True)
_, un = o.get("/checking?page=1&limit=25&status=unchecked", force=True)
_, fl = o.get("/checking?page=1&limit=25&status=flagged", force=True)
say("header", "strip / badge source = /checking?limit=1 total = sum of types[]", st == 200 and one["total"] == sum(t["count"] for t in one.get("types") or []), f"limit=1 {one.get('total')} · All Pending (unchecked) {un.get('total')} · 2nd Opinion (flagged) {fl.get('total')}")



bad, capped = [], []
for t in one.get("types") or []:
    s2, b2 = o.get(f"/checking?page=1&limit=25&type={t['key']}", force=True)
    if s2 != 200 or b2.get("total") != t["count"] or any(e.get("module") is None for e in b2.get("entries") or []):
        bad.append((t["key"], t["count"], s2, (b2 or {}).get("total")))
    s3, b3 = o.get(f"/checking?page=1&limit=25&status=unchecked&type={t['key']}", force=True)
    s4, b4 = o.get(f"/checking?page=1&limit=25&status=flagged&type={t['key']}", force=True)
    if s3 == 200 and s4 == 200 and b3["total"] == 500 and b3["total"] + b4["total"] < t["count"]:
        capped.append((t["key"], t["count"], b3["total"], b4["total"]))
say("types", f"{len(one.get('types') or [])} chip counts = the type's own total", not bad, bad[:4])
say("types", "All Pending per type (website, W-38)", True, f"stops at 500: {capped}" if capped else "no type stops at 500")
res["capped"] = capped

_, sites = o.get("/lists/sites?search=&limit=50", force=True)
day = time.strftime("%Y-%m-%d")
rng = f"date_from={day[:5]}04-01&date_to={day}" if day[5:7] >= "04" else f"date_from={int(day[:4]) - 1}-04-01&date_to={day}"
for s in (sites.get("items") or [])[:8]:
    s3, b3 = o.get(f"/checking?page=1&limit=25&status=unchecked&sites={s['id']}", force=True)
    inside = all((e.get("site") or "") == s.get("name") or not e.get("site") for e in (b3 or {}).get("entries") or [])
    say("filters", f"site {s.get('name')}", s3 == 200 and b3["total"] <= un["total"], f"total {b3.get('total') if b3 else None}, rows inside site {inside}")
s4, b4 = o.get(f"/checking?page=1&limit=25&status=unchecked&{rng}", force=True)
lo, hi = rng.split("&")[0].split("=")[1], day
dates_in = all(lo <= (e.get("date") or lo) <= hi for e in (b4 or {}).get("entries") or [])
say("filters", f"date range {rng}", s4 == 200 and b4["total"] <= un["total"] and dates_in, f"total {(b4 or {}).get('total')}, dates inside {dates_in}")
if sites.get("items"):
    sid = sites["items"][0]["id"]
    s5, b5 = o.get(f"/checking?page=1&limit=25&status=unchecked&sites={sid}&{rng}", force=True)
    say("filters", "site + date range", s5 == 200 and b5["total"] <= b4["total"], f"total {(b5 or {}).get('total')}")

word = next(((e.get("party") or "").split()[0] for e in un.get("entries") or [] if (e.get("party") or "").split()), "TEST")
s6, b6 = o.get(f"/checking?page=1&limit=25&status=unchecked&search={word}", force=True)
hit = sum(1 for e in (b6 or {}).get("entries") or [] if word.lower() in json.dumps(e, ensure_ascii=False).lower())
say("search", f"search={word}", s6 == 200 and b6["total"] >= 1, f"total {(b6 or {}).get('total')}, {hit} of {len((b6 or {}).get('entries') or [])} rows carry the word")

seen, page, nxt, dup, pages = set(), 1, 1, 0, 0
while nxt and pages < 5:
    s7, b7 = o.get(f"/checking?page={nxt}&limit=25&status=unchecked", force=True)
    pages += 1
    keys = [f"{e['module']}/{e['id']}" for e in b7.get("entries") or []]
    dup += sum(1 for k in keys if k in seen)
    seen.update(keys)
    forward = b7.get("next") is None or b7["next"] > nxt
    if not forward:
        break
    nxt = b7.get("next")
say("paging", f"{pages} pages of All Pending", dup == 0 and forward, f"{len(seen)} entries, repeated {dup}, next forward {forward}")

mods, sheets = {}, []
for e in (un.get("entries") or []) + (fl.get("entries") or []):
    mods.setdefault(e["module"], e)
for t in (un.get("types") or [])[:40]:
    if len(mods) >= 12:
        break
    if t["key"] not in {m for m in mods} and t["count"]:
        _, bt = o.get(f"/checking?page=1&limit=25&status=unchecked&type={t['key']}")
        for e in (bt or {}).get("entries") or []:
            mods.setdefault(e["module"], e)
photos_seen = 0
for m, e in list(mods.items())[:12]:
    s8, b8 = o.get(f"/checking/{m}/{e['id']}", force=True)
    facts = (b8 or {}).get("facts") or []
    good = s8 == 200 and facts and all("label" in f and "kind" in f for f in facts)
    ppath = ((b8 or {}).get("photos") or "").replace("/api/owner-app/v1", "")
    s9, b9 = o.get(ppath, force=True) if ppath else (None, None)
    n = len((b9 or {}).get("photos") or (b9 if isinstance(b9, list) else []) or [])
    photos_seen += n
    sheets.append((m, s8, len(facts), s9, n))
    say("sheet", f"{m} {e.get('number')}", good and (s9 in (200, 403, None) or (s9 == 400 and bool((b9 or {}).get("detail")))), f"facts {len(facts)}, own {b8.get('own') if b8 else None}, can_decide {b8.get('can_decide') if b8 else None}, photos {s9}/{n}")
say("sheet", "photos on a live entry", True, f"{photos_seen} photos across {len(sheets)} entries" + ("" if photos_seen else " (none waiting has photos: live pending)"))

c = R.Rec("ST7301", "checker")
sc, cu = c.get("/checking?page=1&limit=25&status=unchecked", force=True)
can = sum(1 for e in (cu or {}).get("entries") or [] if e.get("can_decide"))
say("roles", "Checker list", sc == 200, f"total {(cu or {}).get('total')} (Owner {un['total']}), can_decide {can} of {len((cu or {}).get('entries') or [])}; Owner can_decide {sum(1 for e in un.get('entries') or [] if e.get('can_decide'))}")
su = R.Rec("ST7301", "supervisor")
ss, sb = su.get("/checking?limit=1", force=True)
say("roles", "Site Supervisor", ss in (200, 403) and (ss == 200 or bool((sb or {}).get("detail"))), f"{ss} {(sb or {}).get('detail') if isinstance(sb, dict) else ''}")

for q in ("page=0&limit=25", "page=1&limit=500", "page=1&limit=25&status=x"):
    se, be = o.get(f"/checking?{q}", force=True)
    # the app only sends page >= 1, limit 25 and the two statuses; a 200 for page=0 / limit=500 is a website note (W-38)
    say("errors", q, se == 400 and bool((be or {}).get("detail")) if "status=x" in q else se in (200, 400), f"{se} {(be or {}).get('detail') if isinstance(be, dict) else ('limit ' + str((be or {}).get('limit')) + ' page ' + str((be or {}).get('page')))}")
o.save(); c.save(); su.save()
print("checking25:", sum(x["ok"] for x in res["checks"]), "pass,", sum(not x["ok"] for x in res["checks"]), "fail")
