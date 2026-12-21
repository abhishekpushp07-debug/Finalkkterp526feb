// Phase 83 Q-1323 (test-side, prod web export + snapshot answers): JS heap over a scripted session (shortened loop:
// MIN minutes, default 5, of Home → report → back → All Reports scroll → Checking → Home), heap after a forced GC.
// usage: MIN=5 node scripts/p83/heap83.mjs
process.env.MODE = process.env.MODE ?? "prod";
const { base, open, toHome } = await import("../speed/measure.mjs");
const MIN = Number(process.env.MIN ?? 5);
const url = await base();
const s = await open(url);
await toHome(s.page);
const page = s.page;
const cdp = await page.context().newCDPSession(page);
const heap = async () => { await cdp.send("HeapProfiler.collectGarbage"); const m = await cdp.send("Runtime.getHeapUsage"); return Math.round((m.usedSize / 1048576) * 10) / 10; };
const go = async (p, ms) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p); await page.waitForTimeout(ms); };
const tiles = await page.locator('[data-testid^="grid-"]:not([data-testid="grid-all-reports"])').evaluateAll((es) => es.map((e) => e.dataset.testid.slice(5)).slice(0, 8));
const marks = [{ min: 0, mb: await heap() }];
const t0 = Date.now();
let loops = 0, k = 0;
while (Date.now() - t0 < MIN * 60000) {
  await go(`/report/${tiles[k++ % tiles.length]}`, 2500);
  await page.mouse.move(195, 500);
  for (let i = 0; i < 6; i++) { await page.mouse.wheel(0, 400); await page.waitForTimeout(100); }
  await page.goBack(); await page.waitForTimeout(1200);
  await go("/all-reports", 1800);
  for (let i = 0; i < 6; i++) { await page.mouse.wheel(0, 500); await page.waitForTimeout(100); }
  await go("/checking", 2000);
  await go("/home", 1500);
  loops++;
  const min = Math.floor((Date.now() - t0) / 60000);
  if (min > marks[marks.length - 1].min) marks.push({ min, mb: await heap() });
}
marks.push({ min: MIN, mb: await heap() });
console.log("HEAP83", JSON.stringify({ minutes: MIN, loops, marks, peakMB: Math.max(...marks.map((m) => m.mb)) }));
await s.browser.close();
process.exit(0);
