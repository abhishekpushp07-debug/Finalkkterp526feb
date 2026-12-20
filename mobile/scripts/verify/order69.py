"""Phase 69 (test-side, snapshot answers, read-only) on every main report and दिखाओ view (147 screens) at 360×740:
Q-1040 order: header → ⓘ / Filters row → one line of chips → Hisse → the website's blocks in website order; the period drawn
  once; Hisse shown iff 3+ website headings. Any break is a deviation.
Q-1041 narrow fit: no two header / filter-row elements (back, title, period, pin, files, ⓘ, open count, Filters, chips and
  their ×, दिखाओ chips, Hisse chips) overlap (bounding boxes, inside the viewport).
usage: [VERIFY_SNAPSHOT=1] SHARD=k/N python3 scripts/verify/order69.py → /tmp/p69/order-<k>.jsonl
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from fold68 import answer_of  # noqa: E402
from harness import SCROLLER  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

SHARD = [int(x) for x in os.environ.get("SHARD", "0/1").split("/")]
OUT = f"/tmp/p69/order-{SHARD[0]}.jsonl"

TOP = """(period) => {
  const vis = (e) => e && e.checkVisibility() && e.getBoundingClientRect().height > 0;
  const one = (t) => [...document.querySelectorAll(`[data-testid="${t}"]`)].find(vis);
  const box = (e) => { const r = e.getBoundingClientRect(); return [Math.max(r.left, 0), Math.max(r.top, 0), Math.min(r.right, innerWidth), Math.min(r.bottom, innerHeight)]; };
  const ids = ['back-button', 'report-title', 'report-sub', 'report-pin', 'report-files-pill', 'report-about', 'report-open-count', 'report-filters'];
  const els = ids.map(t => [t, one(t)]).filter(x => x[1]);
  for (const e of document.querySelectorAll('[data-testid^="report-filter-"],[data-testid^="report-chip-clear-"],[data-testid^="report-hisse-"],[data-testid^="dikhao-chip-"]')) if (vis(e)) els.push([e.dataset.testid, e]);
  const boxes = els.map(([t, e]) => [t, box(e)]).filter(([, b]) => b[2] > b[0] && b[3] > b[1]);
  const over = [];
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const [ta, a] = boxes[i], [tb, b] = boxes[j]; const w = Math.min(a[2], b[2]) - Math.max(a[0], b[0]), h = Math.min(a[3], b[3]) - Math.max(a[1], b[1]);
    const inside = (p, q) => p[0] >= q[0] - 0.5 && p[1] >= q[1] - 0.5 && p[2] <= q[2] + 0.5 && p[3] <= q[3] + 0.5;
    if (w > 1 && h > 1 && !inside(a, b) && !inside(b, a)) over.push(`${ta}×${tb}`);
  }
  const y = (t) => { const e = one(t); return e ? e.getBoundingClientRect().top : null; };
  const list = [...document.querySelectorAll('[data-testid="report-list"]')].find(vis);
  const firstBlock = list ? [...list.querySelectorAll('[data-testid]')].filter(e => /^(block|table|row)-b-\\d+/.test(e.dataset.testid) && vis(e)).map(e => e.getBoundingClientRect().top).sort((a, b) => a - b)[0] ?? null : null;
  const periods = period ? [...document.querySelectorAll('[data-testid]')].filter(e => vis(e) && e.children.length === 0 && e.innerText.trim() === period).length : 0;
  return {over, head: y('report-title'), filters: y('report-filters') ?? y('report-about'), chips: y('report-chips'), hisse: y('report-hisse'), first: firstBlock, periods};
}"""

SWEEP = """async () => {
  const sc = (SCROLLER)(); const seen = {};
  for (let i = 0; i < 80; i++) {
    for (const e of document.querySelectorAll('[data-testid]')) { const m = /^(?:block|table)-b-(\\d+)$/.exec(e.dataset.testid); if (!m || !e.checkVisibility() || m[1] in seen) continue;
      seen[m[1]] = (sc ? sc.scrollTop : 0) + e.getBoundingClientRect().top; }
    if (!sc || sc.scrollTop + sc.clientHeight >= sc.scrollHeight - 2) break; sc.scrollTop += 600; await new Promise(r => setTimeout(r, 140)); }
  return seen;
}""".replace("(SCROLLER)", f"({SCROLLER})")


def deviations(top, seen, body):
    out = []
    order = [k for k in ("head", "filters", "chips", "hisse", "first") if top.get(k) is not None]
    ys = [top[k] for k in order]
    if ys != sorted(ys):
        out.append("top order " + " < ".join(order) + f" = {ys}")
    if top["periods"] > 1:
        out.append(f"period drawn {top['periods']}×")
    heads = sum(1 for b in body.get("blocks") or [] if b.get("type") == "heading")
    if (heads >= 3) != (top.get("hisse") is not None):
        out.append(f"hisse {top.get('hisse')} with {heads} headings")
    ks = sorted(seen, key=int)
    if [seen[k] for k in ks] != sorted(seen[k] for k in ks):
        out.append("website block order broken")
    return out


async def one(s, kind, rid, base):
    since = len(s.got)
    await s.nav("/all-reports", 300)
    await s.nav(f"/report/{base or rid}", 500)
    if kind == "view":
        await answer_of(s, base, since)
        await s.page.wait_for_timeout(800)
        since = len(s.got)
        await s.tap(f"dikhao-chip-{rid}", 15000)
    st, body = await answer_of(s, rid, since)
    if st != 200:
        return {"key": f"{kind}:{rid}", "status": st}
    await s.page.wait_for_timeout(1500)
    period = ((body.get("applied") or {}).get("period") or {}).get("text")
    top = await s.page.evaluate(TOP, period)
    seen = await s.page.evaluate(SWEEP)
    return {"key": f"{kind}:{rid}", "status": st, "over": top["over"], "dev": deviations(top, seen, body), "blocks": len(seen)}


async def main():
    os.makedirs("/tmp/p69", exist_ok=True)
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
        await s.page.set_viewport_size({"width": 360, "height": 740})
        await s.enter()
        _, cat, _ = s.api("/catalog")
        mains = [r for g in cat["groups"] for r in g["reports"] if not r.get("level_of") and r.get("available", True)]
        todo = [("main", r["id"], None) for r in mains] + [("view", v["id"], r["id"]) for r in mains for v in (r.get("dikhao") or []) if v["id"] != r["id"]]
        for i, (kind, rid, base) in enumerate(todo):
            if i % SHARD[1] != SHARD[0] or (os.environ.get("ONLY") and f"{kind}:{rid}" not in os.environ["ONLY"].split(",")):
                continue
            try:
                row = await one(s, kind, rid, base)
            except Exception as e:  # noqa: BLE001
                row = {"key": f"{kind}:{rid}", "error": str(e)[:200]}
            with open(OUT, "a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print("DONE", row["key"], row.get("over"), row.get("dev"), flush=True)
        print("WRITES", [x for x in s.sent if x[0] not in ("GET", "OPTIONS")], "BLOCKED", s.blocked, flush=True)
        await s.stop()


if __name__ == "__main__":
    asyncio.run(main())
