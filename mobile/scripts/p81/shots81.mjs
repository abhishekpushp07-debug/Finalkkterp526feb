// Phase 81 (test-side, snapshot answers, zero website writes): delight evidence + frame strips → reports-check/delight81/.
// usage: node scripts/p81/shots81.mjs <scene> [--dark] [--reduce]   scenes: greet glow cheer pull pin file empty
import fs from "node:fs";
import { open, unlock } from "../a11y/rig.mjs";

const OUT = "/app/mobile/reports-check/delight81";
const scene = process.argv[2];
const dark = process.argv.includes("--dark");
const reduce = process.argv.includes("--reduce");
const tag = `${scene}${dark ? "-dark" : ""}${reduce ? "-reduce" : ""}`;
fs.mkdirSync(OUT, { recursive: true });
const V = (page, id) => page.locator(`[data-testid="${id}"]:visible`);
const go = async (page, p, ms = 3000) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p); await page.waitForTimeout(ms); };
const shot = (page, name) => page.screenshot({ path: `${OUT}/${name}.jpg`, type: "jpeg", quality: 62 });
async function strip(page, name, at) {
  const t0 = Date.now();
  for (const ms of at) { const w = ms - (Date.now() - t0); if (w > 0) await page.waitForTimeout(w); await shot(page, `${name}-f${ms}`); }
}
const log = (...a) => console.log(tag, ...a);

async function greet() {
  for (const [h, iso] of [[9, "2026-12-20T09:00:00"], [14, "2026-12-20T14:00:00"], [18, "2026-12-20T18:00:00"], [22, "2026-12-20T22:00:00"]]) {
    const { browser, page } = await open({ signIn: false, dark, reduce });
    await page.clock.setFixedTime(new Date(iso));
    await unlock(page);
    await page.waitForTimeout(2500);
    log(h, await V(page, "home-greeting-line").innerText());
    if (h === 9 || h === 22) await shot(page, `${tag}-${h}h`);
    await browser.close();
  }
}

async function glow() {
  const { browser, page } = await open({ signIn: false, dark, reduce });
  await page.evaluate(() => sessionStorage.setItem("sign_in", JSON.stringify({ code: "ST7301", phone: "9111107301" })));
  await page.reload();
  await page.getByTestId("darshan-photo-01").waitFor({ timeout: 60000 });
  await page.mouse.move(195, 420); await page.mouse.down(); await page.waitForTimeout(2300); await page.mouse.up();
  for (const d of "464") await page.getByTestId("keypad-key-" + d).click();
  const watch = page.evaluate(() => new Promise((ok) => { let t0 = 0; const f = () => { const g = document.querySelector('[data-testid="diya-glow"]'); if (g && !t0) t0 = performance.now(); if (t0 && !g) return ok(Math.round(performance.now() - t0)); if (!t0 && performance.now() > 20000) return ok(-1); requestAnimationFrame(f); }; requestAnimationFrame(f); }));
  await page.getByTestId("keypad-key-3").click();
  await strip(page, tag, [80, 300, 520, 760, 1100]);
  log("glow shown ms", await watch);
  await go(page, "/all-reports", 1500); await go(page, "/home", 1500);
  log("glow again after tab hop", await page.locator('[data-testid="diya-glow"]').count());
  await browser.close();
}

const J = (r, o) => (r.request().method() === "OPTIONS" ? r.fallback() : r.fulfill({ status: 200, contentType: "application/json", headers: { "access-control-allow-origin": "*", "access-control-allow-headers": "*", "access-control-allow-methods": "*" }, body: JSON.stringify(o) }));

/** JRN-1281: open 1 = the recorded count (> 0); open 2 = a fixture 0 → one burst; open 3 still 0 → none. */
async function cheer() {
  const { browser, page } = await open({ dark, reduce });
  let zero = false;
  await page.route(/\/checking\?limit=1/, (r) => (zero ? J(r, { total: 0, types: [] }) : r.fallback()));
  await page.waitForTimeout(3500);
  log("open 1 pending", await V(page, "checking-total").innerText().catch(() => "?"), "burst", await page.locator('[data-testid="celebrate"]').count());
  zero = true;
  await unlock(page);
  await page.locator('[data-testid="celebrate"]').waitFor({ state: "attached", timeout: 15000 }).catch(() => log("no burst on open 2"));
  await strip(page, tag, [30, 200, 420, 760, 1500]);
  log("open 2 line", await page.locator('[data-testid="celebrate-line"]').innerText().catch(() => "none"));
  await page.waitForTimeout(2600);
  log("open 2 after 3 s burst", await page.locator('[data-testid="celebrate"]').count());
  await unlock(page);
  await page.waitForTimeout(4000);
  log("open 3 pending", await V(page, "checking-total").innerText().catch(() => "?"), "burst", await page.locator('[data-testid="celebrate"]').count());
  await browser.close();
}

async function pull() {
  const { browser, page } = await open({ dark, reduce });
  await page.waitForTimeout(3000);
  for (const where of ["home", "report"]) {
    if (where === "report") await go(page, "/report/expense.summary", 4500);
    await page.evaluate(() => globalThis.__fluxPull(80));
    await page.waitForTimeout(700);
    await shot(page, `${tag}-${where}-stretch`);
    await page.evaluate(() => globalThis.__fluxPull(0));
    await strip(page, `${tag}-${where}-splash`, [40, 140, 260, 420]);
  }
  await browser.close();
}

/** The burst alone (dev hook, no data change), frame strip from the moment it starts. */
async function burst() {
  const { browser, page } = await open({ dark, reduce });
  await page.waitForTimeout(3500);
  await page.evaluate(() => globalThis.__cheer81());
  await strip(page, tag, [60, 220, 420, 700, 1400]);
  await page.waitForTimeout(2600);
  log("burst after 4 s", await page.locator('[data-testid="celebrate"]').count());
  await browser.close();
}

const RID = "expense.summary";
const REP = { id: RID, name: "Expense Summary", group: "expense", level_of: null, about: "", available: true, filters: [], files: [] };

/** JRN-1283: the pin answer is a fixture in the browser (nothing leaves it): pop on the report button, then the bubble lands on Home. */
async function pin() {
  const { browser, page } = await open({ dark, reduce });
  let on = false;
  await page.route(/\/pins(\?|$)/, (r) => { if (r.request().method() === "PUT") on = true; return J(r, { most: 8, reports: on ? [REP] : [] }); });
  await page.waitForTimeout(3000);
  await go(page, "/report/" + RID, 4500);
  await V(page, "report-pin").click();
  await strip(page, `${tag}-report`, [60, 200, 380, 600]);
  await V(page, "back-button").click();
  await strip(page, `${tag}-home`, [80, 220, 400, 700]);
  log("pinned row", await page.locator('[data-testid="pinned-line-' + RID + '"]').count());
  await browser.close();
}

/** JRN-1284: the file answer is a fixture (a few bytes as Excel); the chip ripples when its run ends. */
async function file() {
  const { browser, page } = await open({ dark, reduce });
  await page.route(/\/files\/excel/, (r) => (r.request().method() === "OPTIONS" ? r.fallback() : r.fulfill({ status: 200, headers: { "access-control-allow-origin": "*", "access-control-expose-headers": "*", "content-disposition": 'attachment; filename="sample.xlsx"' }, contentType: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", body: Buffer.from("PK sample") })));
  await page.waitForTimeout(3000);
  await go(page, "/report/tax-summary", 5000);
  const pill = V(page, "report-files-pill");
  if (!(await pill.count())) { log("no files pill on", RID); await browser.close(); return; }
  await pill.click();
  await page.waitForTimeout(900);
  const done = page.waitForResponse(/\/files\/excel/);
  await V(page, "files-sheet-excel").click();
  await done;
  await strip(page, tag, [20, 160, 320, 520, 800]);
  log("line", await page.locator('[data-testid="files-sheet-excel-error"]').innerText().catch(() => "none"));
  await browser.close();
}

/** JRN-1285: search with no result, Checking with nothing pending (fixture list), Home with no pins (recorded). */
async function empty() {
  const { browser, page } = await open({ dark, reduce });
  await page.route(/\/checking\?page=/, (r) => J(r, { total: 0, page: 1, limit: 20, next: null, can_decide: true, types: [], entries: [] }));
  await page.waitForTimeout(3000);
  await shot(page, `${tag}-home`);
  await go(page, "/all-reports", 2500);
  await V(page, "all-reports-search").fill("zzqx");
  await page.waitForTimeout(1200);
  await shot(page, `${tag}-search`);
  log("search", await V(page, "all-reports-empty-line").innerText(), "|", await V(page, "all-reports-empty-kind").innerText());
  await go(page, "/checking", 3500);
  await shot(page, `${tag}-checking`);
  log("checking", await V(page, "checking-empty-line").innerText().catch(() => "?"), "|", await V(page, "checking-empty-kind").innerText().catch(() => "?"));
  await browser.close();
}

const scenes = { greet, glow, cheer, burst, pull, pin, file, empty };
if (!scenes[scene]) { console.log("scene?", Object.keys(scenes)); process.exit(1); }
await scenes[scene]();
process.exit(0);
