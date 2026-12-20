"""Phase 68 (test-side, snapshot answers, read-only) on every main report and दिखाओ view (the check65 list, 147 screens):
Q-1020 top fold: px of explanatory text between the header and the first figure (union of the text lines' heights; the filter
  pill / chips and the first figure's own card are not explanation). Must ≤ 60.
Q-1023 nothing lost: "Yeh report kya batata hai", every "aur padho" and "sab dekho" are opened; every website text (about
  line, notes, facts, headline label / sub, headings, tile and table notes) must then be on the screen.
REQ-1025/1026 bars: a bar only on a field the website sends as a percent (kind pct, or a "...%" text under a label ending
  in %), and every drawn percent field has its bar.
usage: [VERIFY_SNAPSHOT=1] SHARD=k/N python3 scripts/verify/fold68.py → /tmp/p68/fold-<k>.jsonl
"""
import asyncio
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from core import Session  # noqa: E402
from harness import SCROLLER, norm  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

SHARD = [int(x) for x in os.environ.get("SHARD", "0/1").split("/")]
OUT = f"/tmp/p68/fold-{SHARD[0]}.jsonl"
RAW_PERIOD = re.compile(r"^\s*\d{4}-\d{2}-\d{2}\s*→\s*\d{4}-\d{2}-\d{2}\s*$")
TEXT_PCT = re.compile(r"^\s*(-?\d+(?:\.\d+)?)\s*%\s*$")

FOLD = """() => {
  const vis = (e) => e && e.checkVisibility() && e.getBoundingClientRect().height > 0;
  const list = [...document.querySelectorAll('[data-testid="report-list"]')].find(vis); if (!list) return null;
  const head = Math.max(...['back-button', 'report-title', 'report-sub'].map(t => [...document.querySelectorAll(`[data-testid="${t}"]`)].filter(vis).map(e => e.getBoundingClientRect().bottom)).flat(), 0);
  const all = [...list.querySelectorAll('[data-testid]')].filter(vis);
  const figs = all.filter(e => /-(value|amount)$/.test(e.dataset.testid) && e.getBoundingClientRect().top >= head);
  const cards = all.filter(e => /^(row|total|grid)-|^block-[a-z0-9-]+-tile-\\d+$/.test(e.dataset.testid) && e.getBoundingClientRect().top >= head);
  const firstEl = (figs.length ? figs : cards).sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top)[0];
  if (!firstEl) return {head, first: null, px: 0, lines: []};
  const first = firstEl.getBoundingClientRect().top;
  const own = firstEl.closest('[data-testid^="row-"],[data-testid^="total-"],[data-testid*="-tile-"],[data-testid^="block-"]');
  const spans = [];
  const w = document.createTreeWalker(list, NodeFilter.SHOW_TEXT);
  let n;
  while ((n = w.nextNode())) {
    if (!n.data.trim()) continue; const e = n.parentElement;
    // cards (their own labels), the filter pill / chips, the दिखाओ view chips and other buttons (Table view, Recent First) are not explanation; the ⓘ row is
    if (!vis(e) || (own && own.contains(e)) || e.closest('[data-testid*="-tile-"],[data-testid^="row-"],[data-testid^="total-"],[data-testid^="grid-"],[data-testid^="report-filter"],[data-testid^="dikhao"]') || (e.closest('[role="button"]') && !e.closest('[data-testid="report-about"]'))) continue;
    const r = e.getBoundingClientRect(); if (r.top < head - 1 || r.bottom > first + 1) continue;
    spans.push([r.top, r.bottom, n.data.trim().slice(0, 40)]);
  }
  spans.sort((a, b) => a[0] - b[0]); let px = 0, end = -1;
  for (const [t, b] of spans) { if (b <= end) continue; px += b - Math.max(t, end); end = b; }
  return {head: Math.round(head), first: Math.round(first), px: Math.round(px), lines: spans.map(x => x[2])};
}"""

SWEEP = """async () => {
  const vis = (e) => e && e.checkVisibility();
  const list = [...document.querySelectorAll('[data-testid="report-list"]')].find(vis);
  const sc = [list, ...list.querySelectorAll('div')].find(e => { const s = getComputedStyle(e); return (s.overflowY === 'auto' || s.overflowY === 'scroll') && e.scrollHeight > e.clientHeight + 2; });
  const texts = [], bars = new Set(), owners = new Set(); let opened = 0;
  const take = () => { texts.push(list.innerText); list.querySelectorAll('[data-testid]').forEach(e => { const t = e.dataset.testid;
    if (/-bar$/.test(t)) bars.add(t); if (/^(block|row|total)-/.test(t)) owners.add(t); }); };
  const open = async () => { for (const e of list.querySelectorAll('[data-testid]')) { const t = e.dataset.testid;
    if ((/-more$/.test(t) && !/-show-more$/.test(t)) || /^block-[a-z0-9-]+-all$/.test(t)) { e.click(); opened++; await new Promise(r => setTimeout(r, 60)); } } };
  if (sc) sc.scrollTop = 0; await new Promise(r => setTimeout(r, 200));
  const about = document.querySelector('[data-testid="report-about"]'); if (about) { about.click(); opened++; await new Promise(r => setTimeout(r, 250)); }
  let last = -1;
  for (let i = 0; i < 60; i++) { await open(); await new Promise(r => setTimeout(r, 120)); take(); if (!sc || sc.scrollTop === last) break; last = sc.scrollTop; sc.scrollTop += 500; await new Promise(r => setTimeout(r, 160)); }
  return {text: texts.join(' '), bars: [...bars], owners: [...owners], opened};
}"""


def pct_of(kind, label, value):
    if kind == "pct":
        return value if isinstance(value, (int, float)) and not isinstance(value, bool) else None
    if kind != "text" or not str(label).rstrip().endswith("%") or not isinstance(value, str):
        return None
    m = TEXT_PCT.match(value)
    return float(m.group(1)) if m else None


def hero_col(cols):
    """anatomy rowParts(): the first money column (not the title), else the first other figure (`above` columns left out)."""
    under = {c["above"] for c in cols if c.get("above")}
    shown = [c for c in cols if c["key"] not in under]
    main = next((c for c in shown if c["kind"] == "text"), shown[0] if shown else None)
    money = [c for c in shown if c["kind"] in ("money2", "money") and c is not main]
    figs = [c for c in shown if c["kind"] in ("money2", "money", "count", "qty", "number", "pct") and c is not main]
    return (money or figs or [None])[0]


def expect(answer):
    """The website's words that must be reachable, and the testIDs that must carry a bar."""
    words = [answer["tagline"]] if answer.get("tagline") and not RAW_PERIOD.match(answer["tagline"]) else []
    bars = set()
    ents = answer.get("entities") or []
    for prefix, blocks in [("b", answer.get("blocks") or [])] + ([(f"e-{ents[0]['key']}", ents[0].get("blocks") or [])] if ents else []):
        for i, b in enumerate(blocks):
            tid, t = f"block-{prefix}-{i}", b.get("type")
            if t in ("note", "heading"):
                words.append(b["text"])
            elif t == "facts":
                words += [x for pair in b["items"] for x in pair] + ([b["title"]] if b.get("title") else [])
                bars |= {f"{tid}-item-{k}-bar" for k, (lab, txt) in enumerate(b["items"]) if pct_of("text", lab, txt) is not None}
            elif t == "headline":
                words += [b["label"]] + ([b["sub"]] if b.get("sub") else [])
                if pct_of(b.get("kind"), b["label"], b.get("value")) is not None:
                    bars.add(f"{tid}-bar")
            elif t == "tiles":
                words += [b["note"]] if b.get("note") else []
                bars |= {f"{tid}-tile-{k}-bar" for k, x in enumerate(b["items"]) if pct_of(x.get("kind"), x.get("label", ""), x.get("value")) is not None}
            elif t == "table":
                words += [b["note"]] if b.get("note") else []
                h = hero_col(b["columns"])
                if h:
                    bars |= {f"row-{prefix}-{i}-r{r}-bar" for r, row in enumerate(b["rows"]) if pct_of(h["kind"], h["label"], row.get(h["key"])) is not None}
    return [w for w in words if w and w.strip()], bars


async def answer_of(s, rid, since, t=40.0):
    end = asyncio.get_event_loop().time() + t
    while asyncio.get_event_loop().time() < end:
        for p, st, body in reversed(s.got[since:]):
            if p.split("?")[0] == f"/reports/{rid}" and st not in (423, 429, 503):
                return st, body
        await asyncio.sleep(0.25)
    return None, None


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
    await s.page.evaluate(f"() => {{ const e = ({SCROLLER})(); if (e) e.scrollTop = 0; }}")
    await s.page.wait_for_timeout(300)
    fold = await s.page.evaluate(FOLD)
    sw = await s.page.evaluate(SWEEP)
    words, want_bars = expect(body)
    text = norm(sw["text"])
    lost = [w[:60] for w in words if norm(w) not in text]
    drawn = set(sw["owners"])
    wrong = sorted(set(sw["bars"]) - want_bars)
    missing = sorted(b for b in want_bars if b[:-4] in drawn and b not in sw["bars"])
    return {"key": f"{kind}:{rid}", "status": st, "fold": fold, "words": len(words), "lost": lost, "opened": sw["opened"],
            "bars": len(sw["bars"]), "wrong_bars": wrong, "missing_bars": missing}


async def main():
    os.makedirs("/tmp/p68", exist_ok=True)
    async with async_playwright() as pw:
        s = await Session("owner").start(pw)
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
            print("DONE", row["key"], (row.get("fold") or {}).get("px"), len(row.get("lost") or []), row.get("wrong_bars"), flush=True)
        print("WRITES", [x for x in s.sent if x[0] not in ("GET", "OPTIONS")], "BLOCKED", s.blocked, flush=True)
        await s.stop()


if __name__ == "__main__":
    asyncio.run(main())
