// Phase 67 Q-1000 / Q-1001 / JRN-1002 (test-side, snapshot answers, read-only). Audit Trail is answered from its recorded
// first page (100 lines, total 51,861); every next page (offset=N) gets the same recorded lines again, so the app pages for
// real. Checks: (1) inline paging keeps the place: the line on screen when the next page is asked is at the same y after it
// lands (≤ 1 px); (2) the head says "N of 51,861 lines" with N = lines received; (3) fps scrolling with 2,000 lines loaded,
// CPU 1× and 4× (3 runs, median; 60 Hz slots as fps65); (4) JS heap after 5,000 lines (after a forced GC).
// usage: node scripts/p67/fps67.mjs → /tmp/fps67.json
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { chromium, count, expect, open, V } from "../checking/rig55.mjs";

const { EXE } = await import("../offline-checks/run.mjs");
const snap = "/app/mobile/.snapshot/ST7301/owner/";
const rec = JSON.parse(fs.readFileSync(snap + JSON.parse(fs.readFileSync(snap + "manifest.json", "utf8")).answers["/reports/audit-trail"].file, "utf8")).body;
const H = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" };
const TOTAL = rec.blocks[1].page.total;
const asked = [];
function pageOf(url) {
  const offset = Number(new URL(url).searchParams.get("offset") ?? 0);
  asked.push(offset);
  const body = structuredClone(rec);
  body.blocks[1].page = { ...body.blocks[1].page, offset, more: offset + 100 < TOTAL };
  return offset ? { ...body, blocks: [body.blocks[1]] } : body;
}
const prep = (page) => page.route(/\/owner-app\/v1\/reports\/audit-trail(\?|$)/, (r) => r.fulfill({ status: 200, headers: H, json: pageOf(r.request().url()) }));
const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, path);
const SC = `(() => { const l = [...document.querySelectorAll('[data-testid="report-list"]')].find(e => e.offsetParent !== null);
  return [l, ...l.querySelectorAll('div')].find(e => { const s = getComputedStyle(e); return (s.overflowY === 'auto' || s.overflowY === 'scroll') && e.scrollHeight > e.clientHeight + 2; }); })()`;
const lines = (p) => p.locator('[data-testid="table-b-1-total"]').first().innerText().catch(() => "");

/** Scroll to the end until `n` lines are in; for the first pages also check that the line on screen did not move. */
async function load(p, n, place) {
  for (let k = 0; k < 400 && asked.length * 100 < n; k++) {
    const before = asked.length;
    const at = await p.evaluate(`(() => { const sc = ${SC}; sc.scrollTop = sc.scrollHeight; return null; })()`);
    await p.waitForTimeout(120);
    const mark = await p.evaluate(() => { const r = [...document.querySelectorAll('[data-testid^="row-b-1-r"]')].filter((e) => /r\d+$/.test(e.dataset.testid) && e.getBoundingClientRect().top > 200 && e.getBoundingClientRect().top < 700)[0]; return r ? [r.dataset.testid, r.getBoundingClientRect().top] : null; });
    for (let w = 0; w < 80 && asked.length === before; w++) await p.waitForTimeout(100);
    if (asked.length === before) return at;
    await p.waitForTimeout(260);
    if (place && mark && place.length < 8) place.push([mark[0], Math.abs((await p.locator(`[data-testid="${mark[0]}"]`).first().boundingBox())?.y - mark[1])]);
  }
}

async function fps(p) {
  await p.evaluate(() => { window.__f = []; const t = (x) => { window.__f.push(x); if (window.__f.length < 5000) requestAnimationFrame(t); }; requestAnimationFrame(t); });
  const t0 = await p.evaluate(() => performance.now());
  for (let i = 0; i < 60; i++) { await p.mouse.wheel(0, 120); await p.waitForTimeout(50); }
  return p.evaluate((t0) => {
    const f = window.__f.filter((x) => x >= t0); let worst = 0;
    for (let i = 1; i < f.length; i++) worst = Math.max(worst, f[i] - f[i - 1]);
    const slots = new Set(f.map((x) => Math.floor(x / (1000 / 60)))).size;
    const secs = (f[f.length - 1] - f[0]) / 1000;
    return { fps: Math.round(Math.min(60, slots / secs) * 10) / 10, worst: Math.round(worst) };
  }, t0);
}

// Q-1000 is metered on the web export (WEB=/tmp/dharm-web, built with `npx expo export -p web`); without WEB, the dev preview.
const WEB = process.env.WEB;
const TYPES = { ".html": "text/html", ".js": "application/javascript", ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg", ".ttf": "font/ttf", ".json": "application/json", ".webp": "image/webp" };
const server = WEB && http.createServer((req, res) => {
  let f = path.join(WEB, decodeURIComponent(req.url.split("?")[0]));
  if (!fs.existsSync(f) || fs.statSync(f).isDirectory()) f = path.join(WEB, "index.html");
  res.writeHead(200, { "content-type": TYPES[path.extname(f)] ?? "application/octet-stream" });
  fs.createReadStream(f).pipe(res);
}).listen(8767);
const url = WEB ? "http://localhost:8767" : undefined;
const browser = await chromium.launch({ executablePath: EXE, args: ["--js-flags=--expose-gc"] });
const out = { place: [], heads: [] };
for (const rate of (process.env.RATES ?? "1,4").split(",").map(Number)) {
  const s = await open({ browser, prep, ...(url ? { url } : {}) });
  const p = s.page;
  asked.length = 0;
  await nav(p, "/all-reports"); await p.waitForTimeout(400);
  await nav(p, "/report/audit-trail");
  await expect(V(p, "row-b-1-r0")).toBeVisible({ timeout: 30000 });
  await p.waitForTimeout(1000);
  await load(p, 2000, rate === 1 ? out.place : null);
  out.heads.push(await lines(p));
  await p.evaluate(`(() => { const sc = ${SC}; sc.scrollTop = sc.scrollHeight * 0.4; })()`);
  await p.waitForTimeout(800);
  const box = await V(p, "report-list").boundingBox();
  await p.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
  const cdp = await p.context().newCDPSession(p);
  const runs = [];
  for (let r = 0; r < 3; r++) {
    await cdp.send("Emulation.setCPUThrottlingRate", { rate });
    runs.push(await fps(p));
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: 1 });
    await p.mouse.wheel(0, -7200); await p.waitForTimeout(600);
  }
  runs.sort((a, b) => a.fps - b.fps);
  out[`cpu${rate}x`] = { ...runs[1], runs, linesLoaded: asked.length * 100 };
  console.log(`cpu ${rate}× median ${runs[1].fps} fps (worst frame ${runs[1].worst} ms)`, JSON.stringify(runs.map((x) => x.fps)), "lines", asked.length * 100);
  if (rate === 1 && !process.env.RATES) {
    await load(p, 5000, null);
    out.heads.push(await lines(p));
    await cdp.send("HeapProfiler.collectGarbage");
    const heap = await cdp.send("Runtime.getHeapUsage");
    out.heap = { lines: asked.length * 100, usedMB: Math.round((heap.usedSize / 1048576) * 10) / 10, drawnRows: await p.locator('[data-testid^="row-b-1-r"]').count() };
    console.log("heap after", out.heap.lines, "lines:", out.heap.usedMB, "MB · rows drawn", out.heap.drawnRows);
  }
  await s.close();
}
await browser.close();
server?.close();
const want = (n) => `${count(n)} of ${count(TOTAL)} lines`;
out.headsOk = out.heads.every((h) => h.endsWith(` of ${count(TOTAL)} lines`)) && out.heads.includes(want(2000));
out.placeOk = out.place.length > 0 && out.place.every(([, d]) => d <= 1);
console.log("heads", JSON.stringify(out.heads), out.headsOk ? "ok" : "WRONG", "· place kept", JSON.stringify(out.place), out.placeOk ? "ok" : "MOVED");
out.meter = WEB ? "web export" : "dev preview";
fs.writeFileSync(WEB ? "/tmp/fps67.export.json" : "/tmp/fps67.json", JSON.stringify(out, null, 1));
