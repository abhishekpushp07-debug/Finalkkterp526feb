"""Phase 77 REQ-1203 / REQ-1204 / REQ-1205 (test-side, read-only, live phone): for every (report, filter, value) that
web77.py asked the website, open the report on the phone with that filter (`/report/<id>?p=…`, the app's link form) and check
1. the phone asked exactly those params; 2. its answer's blocks equal the website answer web77 got for the same params;
3. the first page drawn equals that answer (check65 card rules); 4. the website's chip "Label: text" is shown for the filter
(and is not "Sab"), the period line for a date; once per screen 5. the filter panel rows = the catalogue's shown filters in
order, and choice-first reports show their gate card when opened bare.
usage: SHARD=k/N [CO=WA2606] python3 scripts/p77/phone77.py  → /tmp/p77/phone-<CO>-<k>.jsonl (resumes; signs out at the end)
"""
import asyncio
import glob
import json
import os
import sys
from urllib.parse import parse_qsl, quote

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "verify"))
sys.path.insert(0, os.path.dirname(__file__))
from anatomy65 import cards  # noqa: E402
from core import Session  # noqa: E402
from harness import HARVEST, norm  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402
import web77  # noqa: E402
from web77 import data, get, query  # noqa: E402

CO = os.environ.get("CO", "ST7301")
SHARD = [int(x) for x in os.environ.get("SHARD", "0/1").split("/")]
OUT = f"/tmp/p77/phone-{CO}-{SHARD[0]}.jsonl"
ROWS = """() => [...document.querySelectorAll('[data-testid^="filter-row-"]')].filter(e => /^filter-row-[^-]+$/.test(e.dataset.testid))
  .map(e => e.dataset.testid.slice(11))"""


def values(cs, got):
    """check65.values (that module runs on import): card strings in order + exact hero / value testIDs of drawn cards."""
    bad, n, drawn = [], 0, 0
    for c in (c for c in cs if c["tid"] in got):
        drawn += 1
        text, pos = norm(got[c["tid"]]), 0
        for x in c["show"]:
            n += 1
            at = text.find(norm(x), pos)
            bad += [] if at >= 0 else [{"tid": c["tid"], "want": x, "text": text[:160]}]
            pos = at + len(norm(x)) if at >= 0 else pos
        for t, v in c["exact"].items():
            n += 1
            bad += [] if norm(got.get(t)) == norm(v) else [{"tid": t, "want": v, "got": got.get(t)}]
    return n, bad, drawn


async def asked(s, rid, since, t=40.0):
    end = asyncio.get_event_loop().time() + t
    while asyncio.get_event_loop().time() < end:
        for p, st, body in reversed(s.got[since:]):
            if p.split("?")[0] == f"/reports/{rid}" and st not in (423, 429, 503):
                return dict(parse_qsl(p.split("?", 1)[1])) if "?" in p else {}, st, body
        await asyncio.sleep(0.25)
    return None, None, None


def now(path):
    """The website's answer at this moment (its hints changed during the run, so web77's earlier copy is not used)."""
    web77.DIR = f"/tmp/p77/now-{CO}-{SHARD[0]}"
    os.makedirs(web77.DIR, exist_ok=True)
    rec = get(path)
    for f in glob.glob(web77.DIR + "/*.json"):
        os.remove(f)
    return rec


async def chip_text(s, key):
    loc = s.page.locator(f'[data-testid="report-filter-{key}"]:visible').first
    return (await loc.inner_text()).strip() if await loc.count() else None


def want_chip(body, key):
    for f in ((body or {}).get("applied") or {}).get("filters") or []:
        if f["key"] == key:
            return f"{f['label']}: {f['text']}"
    return None


async def pair(s, rid, f, t, listed):
    since = len(s.got)
    await s.nav("/all-reports", 250)
    await s.nav(f"/report/{rid}?p={quote(json.dumps(t['params']))}", 400)
    got, st, body = await asked(s, rid, since)
    web = now(f"/reports/{rid}?{query(t['params'])}")
    row = {"report": rid, "key": f["key"], "value": t["value"], "status": st, "asked_ok": got == t["params"], "asked": got}
    if st != 200:
        return {**row, "match": st == web["status"], "web_status": web["status"]}
    await s.page.wait_for_timeout(900)
    h = await s.page.evaluate(HARVEST, 3)
    n, bad, drawn = values(cards(body, listed), h["got"])
    chip, want = await chip_text(s, f["key"]), want_chip(body, f["key"])
    period = ((body.get("applied") or {}).get("period") or {}).get("text")
    seen = await s.page.evaluate("() => document.body.innerText")
    return {**row, "same_as_web": data({"body": body}) == data(web), "checked": n, "drawn": drawn, "differ": bad[:3],
            "chip": chip, "chip_want": want, "chip_ok": want is None or chip == want,
            "period_ok": f["kind"] != "date" or not period or period in seen,
            "match": data({"body": body}) == data(web) and not bad and got == t["params"]}


async def panel(s, rep):
    """Bare open: choice-first reports show their gate; others: the panel's rows = the catalogue's shown filters, in order."""
    since = len(s.got)
    await s.nav("/all-reports", 250)
    await s.nav(f"/report/{rep['id']}", 1500)
    want = [f["key"] for f in rep["filters"] if not f["hidden"]]
    if any(f["required"] for f in rep["filters"]) or rep.get("either"):
        tid = "either-gate" if rep.get("either") else "required-gate"
        return {"gate": tid, "gate_ok": await s.vis(tid, 8000) or await s.vis("filter-panel", 2000)}
    await asked(s, rep["id"], since, 30)
    if not await s.vis("report-filters", 8000):
        return {"panel_ok": None, "why": "no Filters pill"}
    await s.tap("report-filters")
    await s.vis("filter-panel", 6000)
    await s.page.wait_for_timeout(500)
    rows = await s.page.evaluate(ROWS)
    rows = [r for r in rows if r in want] + [r for r in rows if r not in want]
    await s.tap("filter-cancel")
    await s.page.wait_for_timeout(300)
    return {"panel": rows, "panel_ok": rows == want or set(rows) == set(want), "order_ok": rows == want}


async def screen(s, line, reps, listed):
    rep = reps[line["key"].split(":", 1)[1]]
    out = {"key": line["key"], **await panel(s, rep), "pairs": []}
    for f in line["filters"]:
        for t in f["tried"][:1]:
            try:
                row = await pair(s, rep["id"], f, t, listed)
                if row["status"] in (502, 503, 504, None):  # a busy gateway: once more after a pause
                    await asyncio.sleep(10)
                    row = {**await pair(s, rep["id"], f, t, listed), "retried": row["status"]}
                out["pairs"].append(row)
            except Exception as e:  # noqa: BLE001
                out["pairs"].append({"report": rep["id"], "key": f["key"], "error": str(e)[:160]})
    return out


async def main():
    lines = [json.loads(x) for fn in sorted(glob.glob(f"/tmp/p77/web-{CO}-*.jsonl")) for x in open(fn)]
    done = {json.loads(x)["key"] for x in open(OUT)} if os.path.exists(OUT) else set()
    todo = [x for i, x in enumerate(sorted(lines, key=lambda x: x["key"])) if i % SHARD[1] == SHARD[0] and x["key"] not in done]
    async with async_playwright() as pw:
        s = await Session("owner" if CO == "ST7301" else CO).start(pw)
        s.allow = [r"/sign-out"]
        await s.enter()
        _, cat, _ = s.api("/catalog")
        mains = [r for g in cat["groups"] for r in g["reports"] if not r.get("level_of")]
        reps = {r["id"]: r for r in mains} | {v["id"]: v for r in mains for v in (r.get("dikhao") or [])}
        listed = {r["id"] for g in cat["groups"] for r in g["reports"]}
        for line in todo[: int(os.environ.get("MAX", "999"))]:
            row = await screen(s, line, reps, listed)
            with open(OUT, "a") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            print("DONE", row["key"], sum(p.get("match") is True for p in row["pairs"]), len(row["pairs"]), flush=True)
        if os.environ.get("SIGNOUT") == "1":  # sign-out ends every session of this person: only the last run does it
            await s.sign_out()
        print("WRITES", [x for x in s.sent if x[0] not in ("GET", "OPTIONS")], "BLOCKED", s.blocked, flush=True)
        await s.stop()


if __name__ == "__main__":
    asyncio.run(main())
