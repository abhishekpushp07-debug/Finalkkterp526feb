// Phase 75 REQ-1161 / REQ-1162 / REQ-1163 (test-side, snapshot answers, read-only): on the 147 report screens (+ the facts sheet
// of the first card / line), every tappable element has a role and an accessible name, a card / line / chip that shows a
// figure says it in its name, and chips, ×, pin, files, ⓘ, Table view are at least 44 × 44 px.
// usage: node scripts/p75/names75.mjs k/N [--dark] [--scale 1.3]  → /tmp/p75/names-<k>[-1.3].json
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";

const [k, n] = (process.argv[2] ?? "0/1").split("/").map(Number);
const scale = process.argv.includes("--scale") ? Number(process.argv[process.argv.indexOf("--scale") + 1]) : 1;
const { browser, page } = await open({ dark: process.argv.includes("--dark"), scale, viewport: { width: 360, height: 740 } });
const wait = (ms) => page.waitForTimeout(ms);
const go = async (p, ms) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p); await wait(ms); };
const tap = async (id) => { await page.locator(`[data-testid="${id}"]:visible`).first().click().catch(() => {}); await wait(1200); };

// the page-side scan: tappables on screen, their role / name / size; heroes cut; chips overlapping
const SCAN = () => {
  const SMALL = /^(report-filter-|chip-|report-pin|files-|report-about|.*table-view|.*-clear$|.*-x$)/;
  const shown = (e) => { const r = e.getBoundingClientRect(); return e.checkVisibility() && r.width > 0 && r.bottom > 0 && r.top < innerHeight; };
  const taps = [...document.querySelectorAll('[role="button"],[role="link"],[role="tab"],[role="switch"],[role="checkbox"],[tabindex="0"]')].filter(shown);
  const miss = [], noFig = [], small = [];
  for (const e of taps) {
    const id = e.dataset.testid ?? e.closest("[data-testid]")?.dataset.testid ?? "?";
    const name = (e.getAttribute("aria-label") || e.innerText || "").trim();
    if (!name || !e.getAttribute("role")) miss.push(`${id} role=${e.getAttribute("role")} name="${name.slice(0, 30)}"`);
    const fig = (e.innerText.match(/[\d][\d,]*\.\d\d/) || [])[0];
    if (fig && e.getAttribute("aria-label") && !e.getAttribute("aria-label").includes(fig)) noFig.push(`${id} "${e.getAttribute("aria-label").slice(0, 40)}" shows ${fig}`);
    const r = e.getBoundingClientRect();
    if (SMALL.test(id) && (r.width < 43.5 || r.height < 43.5)) small.push(`${id} ${Math.round(r.width)}×${Math.round(r.height)}`);
  }
  const cut = [...document.querySelectorAll('[data-testid$="-value"],[data-testid*="hero"]')].filter(shown).filter((e) => e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2).map((e) => e.dataset.testid);
  const chips = [...document.querySelectorAll('[data-testid^="report-filter-"]')].filter(shown).map((e) => e.getBoundingClientRect());
  const over = chips.some((a, i) => chips.some((b, j) => j > i && a.left < b.right - 1 && b.left < a.right - 1 && a.top < b.bottom - 1 && b.top < a.bottom - 1));
  return { taps: taps.length, miss, noFig, small, cut, over };
};

const list = JSON.parse(fs.readFileSync(process.env.LIST ?? "/tmp/p75/screens.json", "utf8")).filter((_, i) => i % n === k);
const out = {};
for (const [kind, rid, base] of list) {
  await page.keyboard.press("Escape");
  await go("/all-reports", 400);
  await go(`/report/${base ?? rid}`, 3500);
  if (kind === "view") await tap(`dikhao-chip-${rid}`);
  await wait(1200);
  const top = await page.evaluate(SCAN);
  const c = page.locator('[data-testid^="row-b-"]:visible, [data-testid*="-tile-"]:visible').first();
  let sheet = null;
  if (await c.count()) { await c.click().catch(() => {}); await wait(1500); sheet = await page.evaluate(SCAN); }
  out[`${kind}:${rid}`] = { top, sheet };
  const all = [top, sheet].filter(Boolean);
  console.log(`${kind}:${rid}`, all.map((x) => x.taps).join("+"), "miss", all.flatMap((x) => x.miss).length, "noFig", all.flatMap((x) => x.noFig).length, "small", all.flatMap((x) => x.small).length,
    "cut", all.flatMap((x) => x.cut).length, "over", all.some((x) => x.over), JSON.stringify(all.flatMap((x) => [...x.miss, ...x.noFig, ...x.small, ...x.cut]).slice(0, 4)).slice(0, 400));
}
fs.writeFileSync(`/tmp/p75/names-${k}${scale !== 1 ? "-" + scale : ""}${process.argv.includes("--dark") ? "-dark" : ""}.json`, JSON.stringify(out, null, 1));
await browser.close();
