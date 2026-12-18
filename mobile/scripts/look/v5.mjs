// Phase 58: look/v5 shots (elegance pass), Light and Dark, snapshot answers (never the website).
// usage: node scripts/look/v5.mjs before|after [name-filter…]  → look/v5/<before|after>/<nn-name>-<light|dark>.png
import fs from "node:fs";
import { chromium, expect, fromSnapshot, open, V } from "../checking/rig55.mjs";

const TAG = process.argv[2] ?? "after";
const dir = `/app/mobile/look/v5/${TAG}/`;
fs.mkdirSync(dir, { recursive: true });
const J = (o, status = 200) => ({ status, headers: { "Access-Control-Allow-Origin": "*" }, contentType: "application/json", body: JSON.stringify(o) });
const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, path);
const { EXE } = await import("../offline-checks/run.mjs");
const browser = await chromium.launch({ executablePath: EXE });
const only = process.argv.slice(3);
// a report → report push in the rig keeps the same route instance (stale title); real taps push a new screen, so go via Home
const go = async (p, path) => { await nav(p, "/home"); await p.waitForTimeout(700); await nav(p, path); };
const block = (p) => expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 30000 });

for (const dark of [false, true]) {
  const mode = dark ? "dark" : "light";
  const shot = async (page, name) => {
    if (only.length && !only.some((o) => name.includes(o))) return;
    await page.waitForTimeout(1200);
    await page.screenshot({ path: `${dir}${name}-${mode}.png`, animations: "disabled", caret: "hide" });
  };
  const step = async (name, fn) => { try { await fn(); } catch (e) { console.log("MISS", name, mode, String(e.message).split("\n")[0]); } };
  const s = await open({ dark, reduce: true, browser });
  const p = s.page;
  await step("home", () => shot(p, "01-home-header"));
  await step("naye", async () => {
    await V(p, "naye").scrollIntoViewIfNeeded();
    await shot(p, "02-naye");
  });
  await step("story", async () => {
    await nav(p, "/home");
    await p.waitForTimeout(800);
    await p.locator('[data-testid^="story-"]:visible').first().click();
    await expect(p.getByTestId("story-viewer")).toBeVisible({ timeout: 15000 });
    await shot(p, "03-story-viewer");
    await p.getByTestId("story-close").click();
    await p.waitForTimeout(600);
  });
  await step("register", async () => {
    await go(p, "/report/register.bills");
    await block(p);
    await p.locator('[data-testid^="row-b-"]:visible').first().scrollIntoViewIfNeeded();
    await p.waitForTimeout(400);
    await shot(p, "04-register-table");
  });
  await step("tiles", async () => {
    await go(p, "/report/current-status");
    await block(p);
    await shot(p, "05-tiles-report");
  });
  await step("audit", async () => {
    await go(p, "/report/audit-trail");
    await block(p);
    await shot(p, "06-long-report-title-bar");
  });
  await step("filter", async () => {
    await go(p, "/report/register.bills");
    await block(p);
    await V(p, "report-filters").click();
    await expect(p.getByTestId("filter-panel")).toBeVisible({ timeout: 10000 });
    await shot(p, "07-filter-sheet");
    await p.keyboard.press("Escape");
    await p.keyboard.press("Escape");
  });
  await p.route(/\/checking\/[^/]+\/[^/]+\/open$/, async (route) => {
    const m = route.request().url().match(/\/checking\/([^/]+)\/([^/]+)\/open$/);
    const d = fromSnapshot("ST7301", "owner", `/checking/${m[1]}/${m[2]}`).body;
    return route.fulfill(J({ ...d, can_decide: true, read_only: false, remaining_seconds: 0, min_review_seconds: 30, _fixture: "look" }));
  });
  await step("checking", async () => {
    await nav(p, "/checking");
    await expect(V(p, "checking-card-0")).toBeVisible({ timeout: 30000 });
    await shot(p, "08-checking-list");
    await V(p, "checking-card-0").click();
    await expect(p.getByTestId("decision-bar")).toBeVisible({ timeout: 15000 });
    await shot(p, "09-entry-sheet");
    await p.keyboard.press("Escape");
  });
  await step("masters", async () => {
    await nav(p, "/masters");
    await expect(p.getByTestId("masters")).toBeVisible({ timeout: 20000 });
    await shot(p, "10-masters-list");
    await nav(p, "/master/unit/form");
    await expect(p.getByTestId("master-form")).toBeVisible({ timeout: 20000 });
    await shot(p, "11-master-form");
  });
  await step("settings", async () => {
    await nav(p, "/profile");
    await expect(V(p, "settings")).toBeVisible({ timeout: 20000 });
    await shot(p, "12-settings");
    await nav(p, "/account");
    await expect(V(p, "account")).toBeVisible({ timeout: 20000 });
    await p.waitForTimeout(1500);
    await shot(p, "13-account");
  });
  await step("error", async () => {
    await p.route(/\/reports\/company-insights(\?|$)/, (route) => route.fulfill(J({ detail: "Report is being updated (fixture)" }, 500)));
    await go(p, "/report/company-insights");
    await expect(V(p, "report-error")).toBeVisible({ timeout: 20000 });
    await shot(p, "14-error-state");
  });
  await s.close();
  // Darshan keypad (lock) + Welcome sheet (signed out)
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: mode, reducedMotion: "reduce" });
  const { install } = await import("../offline-checks/run.mjs");
  await install(ctx, [], { persona: "owner", company: "ST7301" });
  const w = await ctx.newPage();
  const hold = async () => { await w.mouse.move(195, 420); await w.mouse.down(); await w.waitForTimeout(2300); await w.mouse.up(); };
  await step("welcome", async () => {
    await w.goto((await import("../checking/rig55.mjs")).URL0, { waitUntil: "domcontentloaded", timeout: 90000 });
    await expect(w.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 60000 });
    await hold();
    await expect(w.getByTestId("welcome")).toBeVisible({ timeout: 15000 });
    await shot(w, "15-welcome-sheet");
  });
  await step("lock", async () => {
    await w.evaluate(() => sessionStorage.setItem("sign_in", JSON.stringify({ code: "ST7301", phone: "9111107301" })));
    await w.reload();
    await expect(w.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 60000 });
    await hold();
    await expect(w.getByTestId("keypad-key-4")).toBeVisible();
    await shot(w, "16-lock-keypad");
  });
  await ctx.close();
  // extras: empty Checking (TE3200 recorded empty) and the report skeleton (answer held back)
  const t = await open({ dark, reduce: true, browser, company: "TE3200" });
  await step("empty", async () => {
    await t.page.route(/status=flagged/, (route) => route.fulfill(J({ total: 0, page: 1, limit: 25, next: null, can_decide: true, types: [], entries: [] })));
    await t.page.getByTestId("tab-checking").click();
    await expect(V(t.page, "checking-empty")).toBeVisible({ timeout: 20000 });
    await shot(t.page, "x1-empty-state");
  });
  await step("skeleton", async () => {
    await t.page.route(/\/reports\/register\.bills(\?|$)/, () => {});
    await nav(t.page, "/report/register.bills");
    await t.page.waitForTimeout(1500);
    await shot(t.page, "x2-skeleton");
  });
  await t.close();
}
await browser.close();
console.log("shots", fs.readdirSync(dir).length, dir);
