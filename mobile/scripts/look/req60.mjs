// Phase 60 pocket 1: when does the report request leave? Page clock (resource timing), 8 Home-tile taps per CPU rate.
// tap→request = from the tap to the request start; screen→request = from the report screen's first frame in the DOM
// to the request start (the app's own part, without the tap / navigation jitter).
// usage: node scripts/look/req60.mjs [label] → /tmp/req60-<label>.json
import fs from "node:fs";
import { chromium, open, V } from "../checking/rig55.mjs";

const label = process.argv[2] ?? "now";
const { EXE } = await import("../offline-checks/run.mjs");
const browser = await chromium.launch({ executablePath: EXE });
const out = {};
const med = (a) => [...a].sort((x, y) => x - y)[Math.floor(a.length / 2)];
for (const rate of [1, 4]) {
  const s = await open({ browser });
  const p = s.page;
  const cdp = await p.context().newCDPSession(p);
  await p.waitForTimeout(1500);
  await cdp.send("Emulation.setCPUThrottlingRate", { rate });
  const runs = [];
  for (let i = 0; i < 8; i++) {
    await p.evaluate(() => { window.__scr = null; const tick = (t) => { if (!window.__scr && document.querySelector('[data-testid="report"]')) window.__scr = t; window.__raf = requestAnimationFrame(tick); }; window.__raf = requestAnimationFrame(tick); });
    const t0 = await p.evaluate(() => performance.now());
    await V(p, "grid-register.payments").click();
    await p.waitForTimeout(rate === 1 ? 1200 : 2500);
    runs.push(await p.evaluate((t0) => {
      cancelAnimationFrame(window.__raf);
      const r = performance.getEntriesByType("resource").find((e) => e.startTime >= t0 && /\/reports\/register\.payments/.test(e.name));
      return { tapToRequest: r ? Math.round(r.startTime - t0) : null, screenToRequest: r && window.__scr ? Math.round(r.startTime - window.__scr) : null, requests: performance.getEntriesByType("resource").filter((e) => e.startTime >= t0 && /\/reports\/register\.payments/.test(e.name)).length };
    }, t0));
    await V(p, "back-button").click(); await p.waitForTimeout(rate === 1 ? 1000 : 2000);
  }
  out[`cpu${rate}x`] = { tapToRequest: med(runs.map((r) => r.tapToRequest)), screenToRequest: med(runs.map((r) => r.screenToRequest)), requestsPerOpen: [...new Set(runs.map((r) => r.requests))], runs };
  console.log(label, `cpu ${rate}×`, JSON.stringify({ tapToRequest: out[`cpu${rate}x`].tapToRequest, screenToRequest: out[`cpu${rate}x`].screenToRequest, requestsPerOpen: out[`cpu${rate}x`].requestsPerOpen, all: runs.map((r) => `${r.tapToRequest}/${r.screenToRequest}`).join(" ") }));
  await s.close();
}
fs.writeFileSync(`/tmp/req60-${label}.json`, JSON.stringify(out, null, 1));
await browser.close();
