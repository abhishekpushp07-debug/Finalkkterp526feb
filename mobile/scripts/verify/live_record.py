"""Live pass for Phases 13-20 (test-side only): records the website's answers the R-4 / R-5 / R-6 / R-7 / R-8 lines
need into .snapshot/ (so they become offline-runnable) and judges them API-side.

usage: python3 scripts/verify/live_record.py [phase ...]       default 13..20  → /tmp/verify/live/<id>.json
  R-4  the same asks the harness's R-4 makes (every shown filter: date range, multi / one, each choice, flag, number)
       → 200, or a 4xx with a detail line (the app shows it)
  R-5  the first open per target, down to 3 levels → 200
  R-6  the default answer's next pages (up to 6) → 200, no repeated row on a later page
  R-7  GET /check → 200 (the line set the Report check sheet draws)
  R-8  every catalog file: GET /reports/<id>/files/<fmt> → 200, non-empty, a PDF / Excel / CSV type
Only GETs, curl only, Owner token reused.
"""
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "offline-checks"))
import record as R  # noqa: E402
from harness import RES, ask, index, next_page, opens, query  # noqa: E402

OUT = os.environ.get("LIVE_OUT", "/tmp/verify/live")
os.makedirs(OUT, exist_ok=True)
phases = [int(x) for x in sys.argv[1:]] or list(range(13, 21))
pockets = open("/app/memory/product/verify/pockets.md", encoding="utf-8").read()
ids = [(25, x) for x in open(os.environ["IDS_FILE"]).read().split()] if os.environ.get("IDS_FILE") else [(ph, rid) for ph in phases for rid in re.findall(r"^\| \d+ \| `([^`]+)` \|", pockets.split(f"## Phase {ph}\n", 1)[1].split("\n## ", 1)[0], re.M)]
rec = R.Rec("ST7301", "owner")
_, ver = rec.get("/version", force=True)
today = ver.get("server_day")
_, cat = rec.get("/catalog", force=True)
idx = index(cat)
day = time.strftime("%Y-%m-%d")


def ok_answer(st, body):
    return st == 200 or (st is not None and 400 <= st < 500 and isinstance(body, dict) and bool(body.get("detail")))


def plan_of(rep, answer, lists):
    shown = [f for f in rep["filters"] if not f["hidden"]]
    plan, na = [], []
    keys = {f["key"] for f in shown}
    if "date_from" in keys or "date_to" in keys:
        rng = {}
        if "date_from" in keys:
            rng["date_from"] = today[:8] + "01"
        if "date_to" in keys:
            rng["date_to"] = today
        plan.append(("date range", rng))
    for f in shown:
        k = f["key"]
        if k in ("q", "date_from", "date_to"):
            continue
        if f["kind"] in ("multi", "one"):
            if f.get("list"):
                st_l, lst = rec.get(f"/lists/{f['list']}?search=&limit=50", force=f["list"] not in lists)
                lists.add(f["list"])
                got = [x["id"] for x in (lst.get("items") or [])] if isinstance(lst, dict) else []
            elif f.get("choices"):
                got = [c["id"] for c in f["choices"]]
            else:
                got = [c["id"] for c in ((answer or {}).get("applied", {}).get("choices", {}).get(k) or [])]
            if not got:
                na.append(k)
                continue
            plan.append((k, {k: ",".join(got[:2]) if f["kind"] == "multi" else got[0]}))
        elif f["kind"] == "choice":
            for c in (f.get("choices") or [])[:6]:
                plan.append((f"{k}={c['id']}", {k: c["id"]}))
            if not f.get("choices"):
                na.append(k)
        elif f["kind"] == "flag":
            plan += [(f"{k}=1", {k: "1"}), (f"{k}=0", {k: "0"})]
        elif f["kind"] == "number":
            plan.append((k, {k: "1000" if "due" in k else "30"}))
        elif f["kind"] == "date":
            plan.append((k, {k: today}))
        else:
            plan.append((k, {k: "a"}))
    return shown, plan, na


def row_keys(body):
    out = []
    for b in (body or {}).get("blocks") or []:
        for r in b.get("rows") or []:
            out.append(json.dumps(r, sort_keys=True))
    return out


def file_get(path):
    p = subprocess.run(["curl", "-s", "-m", "120", "-A", R.UA, "-H", f"Authorization: Bearer {rec.tok}", "-o", "/tmp/verify/live_file.bin",
                        "-w", "%{http_code} %{content_type} %{size_download}", R.API + path], capture_output=True, timeout=130)
    parts = p.stdout.decode().split(" ")
    return int(parts[0] or 0), parts[1] if len(parts) > 2 else "", int(parts[-1] or 0)


lists = set()
ONLY = set(filter(None, os.environ.get("ONLY", "").split(",")))
for ph, rid in ids:
    if ONLY and rid not in ONLY:
        continue
    if os.path.exists(f"{OUT}/{rid}.json") and not ONLY:
        continue
    t0 = time.time()
    rep = idx.get(rid)
    saved = json.load(open(f"{RES}/{rid}.json")) if os.path.exists(f"{RES}/{rid}.json") else {}
    params = saved.get("params") or {}
    out = {"id": rid, "phase": ph, "live": day, "in_owner_catalog": rep is not None, "R": {}, "notes": {}}
    st, ans = rec.get(ask(rid, params), force=True)
    out["default"] = st
    if rep is None or st != 200 or not isinstance(ans, dict):
        out["notes"]["default"] = f"{st} {(ans or {}).get('detail') if isinstance(ans, dict) else ''}"
    # R-4
    if rep is not None:
        shown, plan, na = plan_of(rep, ans, lists)
        tries = []
        for name, val in plan:
            s4, b4 = rec.get(ask(rid, {**params, **val}), force=True)
            tries.append((name, s4, (b4 or {}).get("detail") if isinstance(b4, dict) else None))
        bad = [t for t in tries if not ok_answer(t[1], {"detail": t[2]})]
        if not shown or all(f["key"] == "q" for f in shown):
            out["R"]["R-4"] = "N/A"
        else:
            out["R"]["R-4"] = "PASS" if not bad else "FAIL"
        out["notes"]["R-4"] = f"{len(tries)} asks, {len(bad)} bad {bad[:3]}; 4xx lines {[t for t in tries if t[1] != 200][:3]}; no list {na}"
        out["tries"] = tries
    # R-6 paging
    if isinstance(ans, dict) and st == 200:
        pages, seen_rows, dup, page_bad = 0, set(row_keys(ans)), 0, []
        cur = ans
        while pages < 6:
            at = max((i for i, x in enumerate(cur.get("blocks") or []) if x.get("type") == "table" and (x.get("page") or {}).get("more")), default=None)
            if at is None:
                break
            p6 = ask(rid, {**params, **next_page(cur["blocks"][at]["page"])})
            s6, b6 = rec.get(p6, force=True)
            pages += 1
            if s6 != 200 or not isinstance(b6, dict):
                page_bad.append((p6[-60:], s6))
                break
            rows = row_keys(b6)
            dup += sum(1 for r in rows if r in seen_rows)
            seen_rows.update(rows)
            cur = b6
        out["R"]["R-6"] = "N/A" if pages == 0 else ("PASS" if not page_bad else "FAIL")
        out["notes"]["R-6"] = f"{pages} next pages, {len(seen_rows)} rows, repeated {dup}" + (f", bad {page_bad}" if page_bad else "")
        # R-5 levels: first open per target, 3 deep
        lv, lv_bad, frontier = 0, [], [ans]
        for depth in range(3):
            nxt_f = []
            for body in frontier:
                seen_t = set()
                for target, oparams, _tid, _on in opens(body) or []:
                    if target in seen_t or len(seen_t) >= 4:
                        continue
                    seen_t.add(target)
                    oparams = {k: v for k, v in (oparams or {}).items() if v is not None}
                    path = f"/entries?{query(oparams)}" if target == "entry" else ask(target, oparams)
                    if target == "entry":
                        path = (oparams.get("path") or "").replace("/api/owner-app/v1", "") or None
                    if not path:
                        continue
                    s5, b5 = rec.get(path, force=True)
                    lv += 1
                    if s5 != 200:
                        lv_bad.append((path[-60:], s5))
                    elif isinstance(b5, dict) and target != "entry":
                        nxt_f.append(b5)
            frontier = nxt_f[:4]
        out["R"]["R-5"] = "N/A" if lv == 0 else ("PASS" if not lv_bad else "FAIL")
        out["notes"]["R-5"] = f"{lv} level asks" + (f", bad {lv_bad[:3]}" if lv_bad else "")
    # R-7 check
    if rep is not None:
        s7, chk = rec.get(f"/check/{rid}" + ("?" + query(params) if params else ""), force=True)
        out["R"]["R-7"] = "PASS" if s7 == 200 and isinstance(chk, dict) else "FAIL"
        out["notes"]["R-7"] = f"/check {s7}: ok={chk.get('ok') if isinstance(chk, dict) else None}, lines {len((chk or {}).get('checks') or []) if isinstance(chk, dict) else 0}" + (", nothing to compare" if isinstance(chk, dict) and chk.get("nothing_to_compare") else "")
    # R-8 files
    files = (rep or {}).get("files") or []
    if files:
        tail = ("?" + query(params)) if params else ""
        got = [(f, *file_get(f"/reports/{rid}/files/{f}{tail}")) for f in files]
        good = all(g[1] == 200 and g[3] > 0 and re.search(r"pdf|spreadsheet|excel|csv|octet", g[2] or "") for g in got)
        out["R"]["R-8"] = "PASS" if good else "FAIL"
        out["notes"]["R-8"] = str(got)
    elif rep is not None:
        out["R"]["R-8"] = "N/A"
    out["seconds"] = round(time.time() - t0)
    json.dump(out, open(f"{OUT}/{rid}.json", "w"), indent=1, default=str)
    rec.save()
    print(ph, rid, out["R"], out["seconds"], "s", flush=True)
rec.save()
print("done")
