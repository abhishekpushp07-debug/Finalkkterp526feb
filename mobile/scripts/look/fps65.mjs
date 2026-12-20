// Phase 65 Q-964: frame rate while scrolling a 500-row report with the new card anatomy (web build, snapshot answers,
// CPU 1× and 4× via CDP). The recorded Payments Register answer is stretched to 500 rows (its own rows repeated); the
// app is scrolled with the mouse wheel (120 px every 50 ms for 3 s). fps = frames drawn / seconds; also the longest
// frame. fps = 60 Hz screen slots that got a new frame (headless rAF is not vsync-capped). 3 runs each, the median is reported. usage: node scripts/look/fps65.mjs → /tmp/fps65.json
import fs from "node:fs";
import { chromium, expect, open, V } from "../checking/rig55.mjs";

const { EXE } = await import("../offline-checks/run.mjs");
const snap = "/app/mobile/.snapshot/ST7301/owner/";
const rec = JSON.parse(fs.readFileSync(snap + JSON.parse(fs.readFileSync(snap + "manifest.json", "utf8")).answers["/reports/register.payments"].file, "utf8")).body;
const big = structuredClone(rec);
const table = big.blocks.find((b) => b.type === "table" && b.rows.length);
table.rows = Array.from({ length: 500 }, (_, i) => table.rows[i % table.rows.length]);
table.page = { ...(table.page ?? {}), offset: 0, limit: 500, total: 500, more: false };
const H = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" };
const prep = (page) => page.route(/\/owner-app\/v1\/reports\/register\.payments$/, (r) => r.fulfill({ status: 200, headers: H, json: big }));
const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, path);

async function run(p) {
  await p.evaluate(() => { window.__f = []; const t = (x) => { window.__f.push(x); if (window.__f.length < 5000) requestAnimationFrame(t); }; requestAnimationFrame(t); });
  const box = await V(p, "report-list").boundingBox();
  await p.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  const t0 = await p.evaluate(() => performance.now());
  for (let i = 0; i < 60; i++) { await p.mouse.wheel(0, 120); await p.waitForTimeout(50); }
  return p.evaluate((t0) => {
    const f = window.__f.filter((x) => x >= t0); let worst = 0;
    for (let i = 1; i < f.length; i++) worst = Math.max(worst, f[i] - f[i - 1]);
    // headless rAF is not tied to a 60 Hz screen, so count the 16.7 ms screen slots that got a new frame (capped at 60)
    const slots = new Set(f.map((x) => Math.floor(x / (1000 / 60)))).size;
    const secs = (f[f.length - 1] - f[0]) / 1000;
    return { fps: Math.round(Math.min(60, slots / secs) * 10) / 10, raw: Math.round((f.length / secs) * 10) / 10, worst: Math.round(worst), long: f.filter((x, i) => i && x - f[i - 1] > 50).length, at: f.filter((x, i) => i && x - f[i - 1] > 50).map((x) => Math.round(x - f[0])), frames: f.length };
  }, t0);
}

const browser = await chromium.launch({ executablePath: EXE });
const out = {};
for (const rate of [1, 4]) {
  const s = await open({ browser, prep });
  const p = s.page;
  const cdp = await p.context().newCDPSession(p);
  const runs = [];
  for (let r = 0; r < 3; r++) {
    await nav(p, "/all-reports"); await p.waitForTimeout(400);
    await nav(p, "/report/register.payments");
    await expect(p.locator('[data-testid^="row-"]:visible').first()).toBeVisible({ timeout: 30000 });
    await p.waitForTimeout(1200);
    await cdp.send("Emulation.setCPUThrottlingRate", { rate });
    runs.push(await run(p));
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: 1 });
  }
  const rows = await p.locator('[data-testid^="row-"]').count();
  runs.sort((a, b) => a.fps - b.fps);
  out[`cpu${rate}x`] = { ...runs[1], runs, drawnRowsAtEnd: rows };
  console.log(`cpu ${rate}× median ${runs[1].fps} fps (worst frame ${runs[1].worst} ms)`, JSON.stringify(runs.map((x) => x.fps)));
  await s.close();
}
await browser.close();
fs.writeFileSync("/tmp/fps65.json", JSON.stringify(out, null, 1));
