// Phase 59 pocket 17: frame rate on the web build (Chromium, snapshot answers) during push, morph, sheet drag and story
// open, normal and with the CPU slowed 4× (CDP). fps = frames drawn in the 400 ms after the action / 0.4 s; also the
// longest frame (edges included). Web = the Metro dev bundle, and Reanimated on web runs on the JS thread that also
// mounts the new screen; on a phone the same animations run on the UI thread. 3 runs each, the median is reported. usage: node scripts/look/fps59.mjs → /tmp/fps59.json
import fs from "node:fs";
import { chromium, expect, open, V } from "../checking/rig55.mjs";

const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, path);
const { EXE } = await import("../offline-checks/run.mjs");
const browser = await chromium.launch({ executablePath: EXE });
const out = {};
const measure = async (p, act, sel) => {
  await p.evaluate((sel) => {
    window.__f = []; window.__m = [];
    const op = () => { const r = [...document.querySelectorAll(sel || "#none")].pop(); if (!r) return 0; let m = 1; for (const e of [r, ...r.children, ...[...r.children].flatMap((c) => [...c.children])]) m = Math.min(m, Number(getComputedStyle(e).opacity)); return m; };
    window.__g = [];
    const tick = (t) => { window.__f.push(t); if (document.querySelector('[data-testid="morph-ghost"]')) window.__g.push(t); if (sel) window.__m.push([t, op()]); if (window.__f.length < 2000) window.__raf = requestAnimationFrame(tick); };
    window.__raf = requestAnimationFrame(tick);
  }, sel);
  await p.waitForTimeout(100);
  const t0 = await p.evaluate(() => performance.now());
  // Phase 60: request timing, node clock: from the tap to the report request leaving the page
  const asked = [];
  const seen = (r) => { if (/\/reports\/[\w.-]+/.test(r.url())) asked.push(Date.now()); };
  p.on("request", seen);
  const tap = Date.now();
  await act();
  await p.waitForTimeout(650);
  p.off("request", seen);
  const reqNodeMs = asked.length ? asked[0] - tap : null;
  return { reqNodeMs, ...(await p.evaluate((t0) => {
    // page clock: when the report request started (resource timing), from the tap
    const r = performance.getEntriesByType("resource").find((e) => e.startTime >= t0 && /\/reports\/[\w.-]+/.test(e.name));
    const reqMs = r ? Math.round(r.startTime - t0) : null;
    cancelAnimationFrame(window.__raf);
    const f = window.__f.filter((t) => t >= t0 && t <= t0 + 400);
    // the edges count too: from the tap to the first frame, and from the last frame to the window's end
    const all = [t0, ...f, t0 + 400];
    let worst = 0;
    for (let i = 1; i < all.length; i++) worst = Math.max(worst, all[i] - all[i - 1]);
    // during the motion itself: the frames while the new screen is between hidden and fully shown
    const mv = window.__m.filter(([t, o]) => t >= t0 && o > 0.001 && o < 0.999).map(([t]) => t);
    const motionFps = mv.length > 2 ? Math.round(((mv.length - 1) / (mv[mv.length - 1] - mv[0])) * 1000) : null;
    let mw = 0;
    for (let i = 1; i < mv.length; i++) mw = Math.max(mw, mv[i] - mv[i - 1]);
    // Phase 60: the tile → title flight itself = the frames while the flying title is drawn
    const g = window.__g.filter((t) => t >= t0);
    const flightFps = g.length > 2 ? Math.round(((g.length - 1) / (g[g.length - 1] - g[0])) * 1000) : null;
    let gw = 0;
    for (let i = 1; i < g.length; i++) gw = Math.max(gw, g[i] - g[i - 1]);
    return { reqMs, flightFps, flightWorst: Math.round(gw), fps: f.length / 0.4, worst: Math.round(worst), motionFps, motionWorst: Math.round(mw) };
  }, t0)) };
};
const med = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];
for (const rate of [1, 4]) {
  const s = await open({ browser });
  const p = s.page;
  const cdp = await p.context().newCDPSession(p);
  await p.waitForTimeout(1500);
  await cdp.send("Emulation.setCPUThrottlingRate", { rate });
  const runs = { push: [], morph: [], sheet: [], story: [] };
  for (let r = 0; r < 3; r++) {
    runs.push.push(await measure(p, () => V(p, "grid-all-reports").click(), '[data-testid="all-reports"]'));
    await V(p, "back-button").click(); await p.waitForTimeout(900);
    runs.morph.push(await measure(p, () => V(p, "grid-register.payments").click(), '[data-testid="report"]'));
    await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 30000 });
    await V(p, "report-filters").click();
    await expect(V(p, "filter-panel-handle")).toBeVisible({ timeout: 10000 });
    await p.waitForTimeout(700);
    const h = await V(p, "filter-panel-handle").boundingBox();
    runs.sheet.push(await measure(p, async () => {
      await p.mouse.move(h.x + h.width / 2, h.y + 8); await p.mouse.down();
      for (let i = 1; i <= 10; i++) await p.mouse.move(h.x + h.width / 2, h.y + 8 + i * 12);
      await p.mouse.move(h.x + h.width / 2, h.y + 8); await p.mouse.up();
    }));
    await p.keyboard.press("Escape"); await p.waitForTimeout(700);
    await V(p, "back-button").click(); await p.waitForTimeout(900);
    await nav(p, "/home"); await p.waitForTimeout(500);
    runs.story.push(await measure(p, () => p.locator('[data-testid^="story-"]:visible').first().click(), '[data-testid="story-viewer"]'));
    await p.getByTestId("story-close").click(); await p.waitForTimeout(900);
  }
  out[`cpu${rate}x`] = Object.fromEntries(Object.entries(runs).map(([k, v]) => [k, { fps: med(v.map((x) => x.fps)), worstMs: med(v.map((x) => x.worst)), motionFps: med(v.map((x) => x.motionFps ?? 0)), motionWorstMs: med(v.map((x) => x.motionWorst ?? 0)), reqMs: v.map((x) => x.reqMs), flightFps: med(v.map((x) => x.flightFps ?? 0)), flightWorstMs: med(v.map((x) => x.flightWorst ?? 0)), runs: v }]));
  console.log(`cpu ${rate}×`, JSON.stringify(Object.fromEntries(Object.entries(out[`cpu${rate}x`]).map(([k, v]) => [k, `window ${v.fps} fps (worst ${v.worstMs} ms) · motion ${v.motionFps} fps (worst ${v.motionWorstMs} ms) · flight ${v.flightFps} fps (worst ${v.flightWorstMs} ms) · request +${v.reqMs.join("/")} ms`]))));
  await s.close();
}
fs.writeFileSync(process.env.FPS_OUT || "/tmp/fps59.json", JSON.stringify(out, null, 1));
await browser.close();
