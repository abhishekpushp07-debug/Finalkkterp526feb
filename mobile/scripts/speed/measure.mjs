// Phase 33 (test-side, not shipped): speed + weight measurements on the snapshot answers (never the website).
// MODE=prod  -> the web export in /tmp/dharm-web served on localhost (minified, like a release)
// MODE=dev   -> the Expo dev preview (what the offline suite opens)
// CPU=4      -> Chrome CPU throttling (low-end phone profile)
// TRIALS=5   -> cold trials; the median is reported
// Any request that is not the app itself or a snapshot answer is aborted and listed (`escaped`).
import fs from "node:fs";
import http from "node:http";
import path from "node:path";

process.env.RIG_ONLY = "1";
const { install, EXE } = await import("../offline-checks/run.mjs");
const { createRequire } = await import("node:module");
const { chromium, expect } = createRequire("/usr/lib/node_modules/")("@playwright/test");

const MODE = process.env.MODE ?? "prod";
const CPU = Number(process.env.CPU ?? 1);
const TRIALS = Number(process.env.TRIALS ?? 5);
const DIST = process.env.DIST ?? "/tmp/dharm-web";
const DEV_URL = JSON.parse(fs.readFileSync("/app/.emergent/scripts/checks/p28-elastic-pull.meta.json", "utf8")).url;
const TYPES = { ".js": "application/javascript", ".html": "text/html", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".ttf": "font/ttf", ".ico": "image/x-icon", ".json": "application/json", ".svg": "image/svg+xml" };

let server;
export async function base() {
  if (MODE === "dev") return DEV_URL;
  server = http.createServer((q, r) => {
    let f = path.join(DIST, decodeURIComponent(q.url.split("?")[0]));
    if (!f.startsWith(DIST) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) f = path.join(DIST, "index.html");
    r.writeHead(200, { "Content-Type": TYPES[path.extname(f)] ?? "application/octet-stream" });
    fs.createReadStream(f).pipe(r);
  });
  await new Promise((ok) => server.listen(0, "127.0.0.1", ok));
  return `http://127.0.0.1:${server.address().port}`;
}

const median = (a) => { const b = [...a].sort((x, y) => x - y); return b.length ? Math.round(b[Math.floor((b.length - 1) / 2)]) : null; };

// In the page: the time of the last pointerdown (and on what), and a rAF wait for a condition.
const MARKS = () => {
  window.__tap = { t: 0, id: "" };
  addEventListener("pointerdown", (e) => { window.__tap = { t: performance.now(), id: e.target.closest?.("[data-testid]")?.dataset.testid ?? "" }; }, true);
  window.__when = (src) => new Promise((ok) => { const f = new Function("return (" + src + ")"); const tick = () => (f() ? ok(performance.now()) : setTimeout(tick, 4)); tick(); });
  performance.setResourceTimingBufferSize(10000);
  window.__first = {};
  const watch = () => { if (document.querySelector('[data-testid="darshan-photo-01"]') && window.__vis('[data-testid="darshan-photo-01"]')) window.__first.darshan = performance.now(); else requestAnimationFrame(watch); };
  requestAnimationFrame(watch);
  window.__vis = (sel) => [...document.querySelectorAll(sel)].some((e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight && getComputedStyle(e).visibility !== "hidden"; });
};

export async function open(url, { dark = false, init = null, reduce = false } = {}) {
  const browser = await chromium.launch({ executablePath: EXE });
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, baseURL: url, colorScheme: dark ? "dark" : "light", reducedMotion: reduce ? "reduce" : "no-preference", ignoreHTTPSErrors: true });
  const own = new URL(url).host;
  const escaped = [];
  await context.route((u) => u.host !== own, (r) => { escaped.push(r.request().url()); return r.abort(); });
  const seen = [];
  await install(context, seen, { persona: "owner", company: "ST7301" });
  if (init) await context.addInitScript(init);
  await context.addInitScript(MARKS);
  await context.addInitScript(() => sessionStorage.setItem("sign_in", JSON.stringify({ code: "ST7301", phone: "9111107301" })));
  const page = await context.newPage();
  page.setDefaultTimeout(60000);
  page.on("crash", () => console.log("PAGE CRASH"));
  page.on("pageerror", (e) => console.log("PAGE ERROR", String(e).slice(0, 200)));
  const cdp = await context.newCDPSession(page);
  await cdp.send("Performance.enable");
  if (CPU > 1) await cdp.send("Emulation.setCPUThrottlingRate", { rate: CPU });
  const js = { bytes: 0, files: 0, pages: 0, names: [] };
  page.on("request", (r) => { if (/bank-book.*offset=/.test(r.url())) js.pages++; });
  page.on("response", async (r) => {
    if (r.request().resourceType() !== "script") return;
    try { const n = (await r.body()).length; js.bytes += n; js.files++; js.names.push(r.url().split("/").pop().replace(/-[0-9a-f]{32}/, "") + ":" + n); } catch { /* aborted */ }
  });
  return { browser, context, page, cdp, escaped, seen, js };
}

export async function mem(cdp) {
  await cdp.send("HeapProfiler.collectGarbage").catch(() => {});
  const { metrics } = await cdp.send("Performance.getMetrics");
  const m = Object.fromEntries(metrics.map((x) => [x.name, x.value]));
  return { heapMB: +(m.JSHeapUsedSize / 1048576).toFixed(1), nodes: m.Nodes, listeners: m.JSEventListeners };
}

/** Time spent waiting on answers since `t0` (union of the API requests' intervals up to `t1`). The offline rig answers
 * after SNAP_DELAY_MS (250 ms, a network-like delay), so `total − wait` is the app's own time. */
export const apiWait = (page, t0, t1) => page.evaluate(([t0, t1]) => {
  const iv = performance.getEntriesByType("resource").filter((e) => e.name.includes("/api/") && e.startTime >= t0 - 1 && e.startTime <= t1).map((e) => [e.startTime, Math.min(e.responseEnd, t1)]).sort((a, b) => a[0] - b[0]);
  let sum = 0, end = -1;
  for (const [a, b] of iv) { if (b <= end) continue; sum += b - Math.max(a, end); end = b; }
  return Math.round(sum);
}, [t0, t1]);

const when = async (page, src, ms = 60000) => {
  const t = await page.evaluate(([s, ms]) => Promise.race([window.__when(s), new Promise((ok) => setTimeout(() => ok(-1), ms))]), [src, ms]);
  if (t < 0) throw new Error("timed out waiting for " + src);
  return t;
};

/** Cold start to the first Darshan photo, then hold + PIN to a ready Home. */
export async function toHome(page) {
  await page.goto("/", { waitUntil: "commit", timeout: 90000 });
  await page.waitForFunction(() => window.__first?.darshan, null, { timeout: 90000, polling: 200 });
  const darshan = await page.evaluate(() => window.__first.darshan);
  const fonts = await page.evaluate(() => { const f = performance.getEntriesByType("resource").filter((e) => /\.(ttf|otf|woff2?)/.test(e.name)); return { n: f.length, kb: Math.round(f.reduce((a, e) => a + (e.encodedBodySize || e.decodedBodySize || 0), 0) / 1024), doneMs: Math.round(Math.max(0, ...f.map((e) => e.responseEnd))) }; });
  await page.mouse.move(195, 420);
  await page.mouse.down();
  await page.waitForTimeout(2300);
  await page.mouse.up();
  for (const d of "4643") await page.getByTestId("keypad-key-" + d).click();
  const homeShell = await when(page, `__vis('[data-testid="home"]')`);
  const homeReady = await when(page, `__vis('[data-testid="home"]') && !__vis('[data-testid="home-skeleton"]')`);
  const tap = await page.evaluate(() => window.__tap.t);
  return { darshan, fonts, pinToShell: homeShell - tap, pinToReady: homeReady - tap, pinWait: await apiWait(page, tap, homeReady) };
}

/** Tap a Home control, wait for the new report list with drawn content and no skeleton. */
export async function toReport(page, testID) {
  const before = await page.locator('[data-testid="report-list"]').count();
  await page.getByTestId(testID).click();
  const t = await when(page, `document.querySelectorAll('[data-testid="report-list"]').length > ${before} && !__vis('[data-testid="report-skeleton"]') && __vis('[data-testid^="block-"],[data-testid^="row-"]')`);
  const tap = await page.evaluate(() => window.__tap.t);
  return { ms: t - tap, wait: await apiWait(page, tap, t) };
}

/** Bank Book, bank S4T19358 (2,270 entries; the snapshot has the first 600). */
export async function bankBook(page) {
  const V = (s) => page.locator(s + ":visible");
  await page.getByTestId("other-book-bank-book").click();
  await V('[data-testid="required-gate-pick"]').click();
  await expect(V('[data-testid="filter-panel"]').or(V('[data-testid="filter-picker"]')).first()).toBeVisible();
  if (!(await V('[data-testid="filter-picker"]').count())) await V('[data-testid="filter-row-bank"]').click();
  await V('[data-testid^="filter-picker-item-"]').filter({ hasText: "S4T19358 Bank" }).first().click();
  await page.waitForTimeout(400);
  if (await V('[data-testid="filter-apply"]').count()) await V('[data-testid="filter-apply"]').click();
  const t = await when(page, `__vis('[data-testid^="row-"]')`);
  const tap = await page.evaluate(() => window.__tap.t);
  return { ms: t - tap, wait: await apiWait(page, tap, t) };
}

/** Scripted scroll of the visible report list: `px` per frame for `ms`; frame times from rAF. */
export async function scroll(page, { ms = 5000, px = 40 } = {}) {
  return page.evaluate(async ({ ms, px }) => {
    const lists = [...document.querySelectorAll('[data-testid="report-list"]')].filter((e) => e.getBoundingClientRect().width > 0);
    const list = lists[lists.length - 1];
    const sc = [list, ...list.querySelectorAll("div")].find((e) => e.scrollHeight > e.clientHeight + 10 && /auto|scroll/.test(getComputedStyle(e).overflowY));
    const rows0 = document.querySelectorAll('[data-testid^="row-"]').length;
    const gaps = [];
    let last = performance.now();
    const t0 = last;
    await new Promise((ok) => { const f = (now) => { gaps.push(now - last); last = now; sc.scrollTop += px; if (now - t0 < ms) requestAnimationFrame(f); else ok(); }; requestAnimationFrame(f); });
    gaps.shift();
    const s = [...gaps].sort((a, b) => a - b);
    const dur = gaps.reduce((a, b) => a + b, 0);
    return { frames: gaps.length, fps: +((gaps.length * 1000) / dur).toFixed(1), p95ms: +s[Math.floor(s.length * 0.95)].toFixed(1), maxms: +s[s.length - 1].toFixed(1), long: gaps.filter((g) => g > 34).length, scrolled: sc.scrollTop, rowsDrawn: Math.max(rows0, document.querySelectorAll('[data-testid^="row-"]').length) };
  }, { ms, px });
}

if (process.argv[1] && process.argv[1].endsWith("measure.mjs")) {
  const url = await base();
  const runs = [];
  for (let i = 0; i < TRIALS; i++) {
    const s = await open(url);
    try {
      const h = await toHome(s.page);
      const jsAtHome = { ...s.js, names: [...s.js.names] };
      const mHome = await mem(s.cdp);
      const firstTile = await s.page.locator('[data-testid^="grid-"]:not([data-testid="grid-all-reports"])').first().getAttribute("data-testid");
      const rep = await toReport(s.page, firstTile);
      await s.page.goBack();
      await expect(s.page.getByTestId("home")).toBeVisible();
      await s.page.waitForTimeout(500);
      const rep2 = await toReport(s.page, firstTile);
      await s.page.goBack();
      await expect(s.page.getByTestId("home")).toBeVisible();
      await s.page.waitForTimeout(500);
      const bb = await bankBook(s.page);
      await s.page.waitForTimeout(800);
      const pages0 = s.js.pages;
      const fps = await scroll(s.page);
      fps.pagesAsked = s.js.pages - pages0;
      const mEnd = await mem(s.cdp);
      if (process.env.CHUNKS) console.log("CHUNKS home", jsAtHome.names.join(" "), "| later", s.js.names.slice(jsAtHome.names.length).join(" "));
      runs.push({ ...h, tile: firstTile, homeToReport: rep.ms, reportWait: rep.wait, homeToReportWarm: rep2.ms, reportWarmWait: rep2.wait, homeToBankBook: bb.ms, bankBookWait: bb.wait, fps, jsAtHome: { bytes: jsAtHome.bytes, files: jsAtHome.files }, mHome, mEnd, escaped: s.escaped.length });
      console.log(JSON.stringify(runs[runs.length - 1]));
    } catch (e) {
      console.log("TRIAL FAIL", i, String(e).slice(0, 300));
      await s.page.screenshot({ path: `/tmp/speed-fail-${i}.png` });
    } finally {
      if (s.escaped.length) console.log("ESCAPED", [...new Set(s.escaped)].slice(0, 10));
      await s.browser.close();
    }
  }
  const k = (f) => median(runs.map(f));
  console.log("SUMMARY " + JSON.stringify({
    mode: MODE, cpu: CPU, trials: runs.length,
    coldToDarshanMs: k((r) => r.darshan), fontsLoadedMs: k((r) => r.fonts.doneMs), fontKB: k((r) => r.fonts.kb), pinToHomeShellMs: k((r) => r.pinToShell), pinToHomeReadyMs: k((r) => r.pinToReady), pinAnswerWaitMs: k((r) => r.pinWait),
    homeToReportMs: k((r) => r.homeToReport), reportAnswerWaitMs: k((r) => r.reportWait), homeToReportWarmMs: k((r) => r.homeToReportWarm), reportWarmAnswerWaitMs: k((r) => r.reportWarmWait),
    homeToBankBookMs: k((r) => r.homeToBankBook), bankBookAnswerWaitMs: k((r) => r.bankBookWait),
    scrollFps: k((r) => r.fps.fps), scrollP95ms: k((r) => r.fps.p95ms), scrollLongFrames: k((r) => r.fps.long), rowsDrawn: k((r) => r.fps.rowsDrawn),
    jsBytesAtHome: k((r) => r.jsAtHome.bytes), jsFilesAtHome: k((r) => r.jsAtHome.files),
    heapHomeMB: k((r) => r.mHome.heapMB * 10) / 10, heapEndMB: k((r) => r.mEnd.heapMB * 10) / 10, nodesEnd: k((r) => r.mEnd.nodes),
    escaped: runs.reduce((a, r) => a + r.escaped, 0),
  }));
  server?.close();
}
