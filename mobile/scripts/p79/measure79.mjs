// Phase 79 (test-side, snapshot answers, zero writes): Q-1241 All Reports scroll fps at 4× CPU, Q-1242 tap → lens settled
// (20 taps), Q-1243 label crops under the lens / on the new glass for the contrast step (contrast79.py).
// usage: node scripts/p79/measure79.mjs [--dark] [--only=fps,lens,crops] → /tmp/m79-<light|dark>.json + /tmp/c79/<theme>/*.png
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";

const dark = process.argv.includes("--dark");
const theme = dark ? "dark" : "light";
const only = process.argv.find((a) => a.startsWith("--only="))?.split("=")[1]?.split(",");
const want = (n) => !only || only.includes(n);
const out = {};
const nav = (page, p) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p);

async function fps() {
  const { browser, page } = await open({ dark, cpu: 4 });
  await page.waitForTimeout(3000);
  await nav(page, "/all-reports");
  await page.locator('[data-testid="all-reports-list"]:visible').first().waitFor();
  await page.waitForTimeout(4000);
  const runs = [];
  for (let k = 0; k < 3; k++) {
    await page.evaluate(() => { window.__f = []; const t = (x) => { window.__f.push(x); if (window.__f.length < 5000) requestAnimationFrame(t); }; requestAnimationFrame(t); });
    const box = await page.locator('[data-testid="all-reports-list"]:visible').first().boundingBox();
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    const t0 = await page.evaluate(() => performance.now());
    for (let i = 0; i < 60; i++) { await page.mouse.wheel(0, k % 2 ? -160 : 160); await page.waitForTimeout(50); }
    runs.push(await page.evaluate((t0) => {
      const f = window.__f.filter((x) => x >= t0);
      const slots = new Set(f.map((x) => Math.floor(x / (1000 / 60)))).size;
      return Math.min(60, Math.round(slots / ((f[f.length - 1] - f[0]) / 1000)));
    }, t0));
  }
  out.fps = { runs, median: [...runs].sort((a, b) => a - b)[1] };
  await browser.close();
}

/** One tap: from pointerdown to the first frame of 4 in a row where the lens box no longer moves (after it moved). */
const settle = (page, lens) => page.evaluate((lens) => new Promise((res) => {
  const el = document.querySelector(`[data-testid="${lens}"]`);
  const key = () => { const r = el.getBoundingClientRect(); return `${r.x.toFixed(1)}|${r.width.toFixed(1)}|${r.height.toFixed(1)}`; };
  const start = key();
  let t0 = null, last = start, same = 0, first = 0, moved = false;
  addEventListener("pointerdown", () => { t0 = performance.now(); }, { once: true, capture: true });
  const tick = (t) => {
    const k = key();
    if (k !== start) moved = true;
    if (k === last) same += 1; else { same = 0; first = t; last = k; }
    if (t0 !== null && moved && same >= 4) return res(Math.round(first - t0));
    if (t0 !== null && t - t0 > 2000) return res(moved ? 9999 : -1);
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}), lens);

async function taps(page, prefix, n0 = 4) {
  const tabs = page.locator(`[data-testid^="${prefix}-"][role="tab"]:visible`);
  await tabs.first().waitFor({ timeout: 40000 });
  await page.waitForTimeout(2500);
  const n = Math.min(n0, await tabs.count());
  const ms = [];
  for (let i = 0; i < 15; i++) {
    const p = settle(page, `lens-${prefix}`);
    await page.waitForTimeout(30);
    await tabs.nth((i + 1) % n).click();
    const v = await p;
    if (v >= 0) ms.push(v);
    await page.waitForTimeout(250);
  }
  const sorted = [...ms].sort((a, b) => a - b);
  const at = (q) => sorted[Math.min(sorted.length - 1, Math.floor(q * sorted.length))];
  return { ms: ms.join(" "), taps: ms.length, median: at(0.5), p90: at(0.9), max: sorted[sorted.length - 1] };
}

async function lens() {
  const { browser, page } = await open({ dark });
  await page.waitForTimeout(3000);
  await nav(page, "/all-reports");
  await page.waitForTimeout(1500);
  await nav(page, "/report/full.financial.cash-flow");
  await page.waitForTimeout(3500);
  await page.locator('[data-testid="report-filters"]:visible').first().click();
  out.lensPeriod = await taps(page, "filter-period", 5);
  await nav(page, "/checking");
  out.lensChecking = await taps(page, "checking-type", 4);
  await browser.close();
}

async function crops() {
  const { browser, page } = await open({ dark });
  await page.waitForTimeout(3000);
  const dir = `/tmp/c79/${theme}`;
  fs.mkdirSync(dir, { recursive: true });
  const meta = [];
  const grab = async (name, sel) => {
    const els = page.locator(`${sel}:visible`);
    const n = Math.min(4, await els.count());
    for (let i = 0; i < n; i++) {
      const e = els.nth(i);
      const color = await e.evaluate((x) => getComputedStyle(x).color);
      const file = `${dir}/${name}-${i}.png`;
      await e.screenshot({ path: file }).catch(() => null);
      if (fs.existsSync(file)) meta.push({ name: `${name}-${i}`, file, color });
    }
  };
  await nav(page, "/report/full.projects.site-performance"); await page.waitForTimeout(3500);
  await grab("lens-dikhao", '[data-testid^="dikhao-chip-"][aria-selected="true"] div[dir="auto"]');
  await grab("lens-cards", '[data-testid$="-table-view"] div[dir="auto"]');
  await nav(page, "/checking"); await page.waitForTimeout(4000);
  await grab("lens-checking", '[data-testid^="checking-type-"][aria-selected="true"] div[dir="auto"]');
  await nav(page, "/all-reports"); await page.waitForTimeout(3500);
  await grab("group-head", '[data-testid^="all-reports-home-"], [data-testid^="all-reports-more-"]');
  await nav(page, "/profile"); await page.waitForTimeout(2500);
  await grab("lens-theme", '[data-testid="settings-theme-switch"] div[dir="auto"]');
  await nav(page, "/home"); await page.waitForTimeout(3500);
  await page.locator('[data-testid="naye-important-pill"]').first().evaluate((e) => e.scrollIntoView({ block: "center" })).catch(() => {});
  await page.waitForTimeout(800);
  await grab("gloss-pill", '[data-testid="naye-important-pill"] div[dir="auto"]');
  await grab("orb-card", '[data-testid^="naye-card-"] div[dir="auto"]');
  out.crops = meta;
  await browser.close();
}

if (want("fps")) await fps();
if (want("lens")) await lens();
if (want("crops")) await crops();
fs.writeFileSync(`/tmp/m79-${theme}.json`, JSON.stringify(out, null, 1));
console.log(theme, JSON.stringify({ fps: out.fps, period: out.lensPeriod, checking: out.lensChecking, crops: out.crops?.length }));
