// Phase 75 REQ-1164 / JRN-1163 (test-side, snapshot answers): with "reduce motion" on, the report header folds at once (no
// in-between heights) and a pressed card changes at once (no spring frames); the report still opens, scrolls and drills.
// usage: node scripts/p75/calm75.mjs [--motion]   (--motion: the same with motion on, to see the in-between frames it has)
import { open } from "../a11y/rig.mjs";

const reduce = !process.argv.includes("--motion");
const { browser, page } = await open({ reduce, viewport: { width: 390, height: 844 } });
const go = (p) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p);
await go("/report/register.payments");
await page.waitForTimeout(4000);
// header height every frame for 600 ms after one scroll step down
const heights = await page.evaluate(() => new Promise((done) => {
  const head = document.querySelector('[data-testid="back-button"]')?.parentElement?.parentElement;
  const l = document.querySelector('[data-testid="report-list"]'); let e = l; while (e && !(e.scrollHeight > e.clientHeight + 10 && getComputedStyle(e).overflowY !== "visible")) e = e.firstElementChild;
  const seen = []; const t0 = performance.now();
  e.scrollTop += 400;
  const f = () => { seen.push(Math.round(head.getBoundingClientRect().height)); if (performance.now() - t0 < 600) requestAnimationFrame(f); else done(seen); };
  requestAnimationFrame(f);
}));
const steps = [...new Set(heights)];
await page.evaluate(() => { const l = document.querySelector('[data-testid="report-list"]'); let e = l; while (e && !(e.scrollHeight > e.clientHeight + 10 && getComputedStyle(e).overflowY !== "visible")) e = e.firstElementChild; e.scrollTop = 0; });
await page.waitForTimeout(800);
// a card's transform for the frames after a press
const card = page.locator('[data-testid^="row-b-"]:visible').first();
await card.evaluate((e) => e.scrollIntoView({ block: "center" }));
await page.waitForTimeout(600);
const b = await card.boundingBox();
await page.mouse.move(b.x + 30, b.y + b.height / 2);
const press = page.evaluate(([x, y]) => new Promise((done) => { const out = []; const t0 = performance.now(); const f = () => { const el = document.elementFromPoint(x, y)?.closest('[role="button"]'); const t = el && [el, ...el.querySelectorAll('*')].map((n) => getComputedStyle(n).transform).find((v) => v !== 'none'); out.push(t || 'none'); if (performance.now() - t0 < 300) requestAnimationFrame(f); else done(out); }; requestAnimationFrame(f); }), [b.x + 30, b.y + b.height / 2]);
await page.mouse.down();
const frames = [...new Set(await press)];
await page.mouse.up();
await page.waitForTimeout(1500);
const sheet = (await page.locator('[data-testid="facts-sheet"]:visible').count()) ? "facts sheet" : page.url().includes("/report/register.payments") && !page.url().includes("?") ? "nothing" : "went to " + new URL(page.url()).pathname;
console.log(reduce ? "reduce motion ON" : "motion ON", "· header heights seen:", JSON.stringify(steps), "· press transforms seen:", frames.length, JSON.stringify(frames.slice(0, 4)), "· the tap:", sheet);
await browser.close();
