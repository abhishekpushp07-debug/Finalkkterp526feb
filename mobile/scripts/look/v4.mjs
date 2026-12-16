// Phase 35: look/v4 shots of the Flux polish 2 surfaces, Light and Dark, snapshot answers (never the website).
// usage: node scripts/look/v4.mjs before|after  → look/v4/<before|after>/<nn-name>-<light|dark>.png
import fs from "node:fs";
import { chromium, expect, fromSnapshot, open, V } from "../checking/rig55.mjs";

const TAG = process.argv[2] ?? "after";
const dir = `/app/mobile/look/v4/${TAG}/`;
fs.mkdirSync(dir, { recursive: true });
const J = (o, status = 200) => ({ status, headers: { "Access-Control-Allow-Origin": "*" }, contentType: "application/json", body: JSON.stringify(o) });
const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, path);
const { EXE } = await import("../offline-checks/run.mjs");
const browser = await chromium.launch({ executablePath: EXE });
const only = process.argv.slice(3);

for (const dark of [false, true]) {
  const mode = dark ? "dark" : "light";
  const shot = async (page, name) => {
    if (only.length && !only.some((o) => name.includes(o))) return;
    await page.waitForTimeout(1200);
    await page.screenshot({ path: `${dir}${name}-${mode}.png`, animations: "disabled", caret: "hide" });
  };
  const s = await open({ dark, reduce: true, browser });
  const p = s.page;
  await shot(p, "01-home-strip-tiles");
  await p.getByTestId("grid-all-reports").click();
  await expect(V(p, "all-reports-search")).toBeVisible();
  await shot(p, "02-all-reports-search");
  await p.goBack();
  await p.waitForTimeout(600);
  await nav(p, "/report/current-status");
  await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 20000 });
  await shot(p, "03-report-header");
  await V(p, "report-filters").click().catch(() => {});
  if (await p.getByTestId("filter-panel").count()) {
    await shot(p, "04-filter-panel");
    if (await p.getByTestId("filter-sites").count()) {
      await p.getByTestId("filter-sites").click();
      await expect(p.getByTestId("multi-picker")).toBeVisible();
      await shot(p, "05-filter-option-rows");
      await p.getByTestId("multi-picker-done").click();
    }
    const date = p.locator('[data-testid="filter-date_from"]');
    if (await date.count()) {
      await date.click();
      await p.waitForTimeout(500);
      await shot(p, "06-date-picker");
    }
  }
  await p.keyboard.press("Escape");
  await p.keyboard.press("Escape");
  await nav(p, "/home");
  await p.waitForTimeout(800);
  const story = p.locator('[data-testid^="story-"]:visible').first();
  if (await story.count()) {
    await story.click();
    await expect(p.getByTestId("story-viewer")).toBeVisible({ timeout: 15000 });
    await shot(p, "07-story-viewer");
    await p.getByTestId("story-close").click();
    await p.waitForTimeout(600);
  }
  await p.getByTestId("books-open").scrollIntoViewIfNeeded();
  await p.getByTestId("books-open").click();
  await expect(p.getByTestId("book-estimate-pages")).toBeVisible({ timeout: 20000 });
  await shot(p, "08-books");
  await nav(p, "/masters");
  await expect(p.getByTestId("masters")).toBeVisible();
  await shot(p, "09-masters-list");
  await nav(p, "/master/unit/form");
  await expect(p.getByTestId("master-form")).toBeVisible({ timeout: 20000 });
  await shot(p, "10-master-form");
  // entry sheet with the decision bar (fixture can_decide, clock 0) = Check pill
  await p.route(/\/checking\/[^/]+\/[^/]+\/open$/, async (route) => {
    const m = route.request().url().match(/\/checking\/([^/]+)\/([^/]+)\/open$/);
    const d = fromSnapshot("ST7301", "owner", `/checking/${m[1]}/${m[2]}`).body;
    return route.fulfill(J({ ...d, can_decide: true, read_only: false, remaining_seconds: 0, min_review_seconds: 30, _fixture: "look" }));
  });
  await nav(p, "/checking");
  await expect(V(p, "checking-card-0")).toBeVisible({ timeout: 30000 });
  await shot(p, "11-checking-list");
  await V(p, "checking-card-0").click();
  await expect(p.getByTestId("decision-bar")).toBeVisible({ timeout: 15000 });
  await shot(p, "12-entry-sheet-check-pill");
  await p.keyboard.press("Escape");
  // error state (fixture: a report answer 500 with the website's line)
  await p.route(/\/reports\/company-insights(\?|$)/, (route) => route.fulfill(J({ detail: "Report is being updated (fixture)" }, 500)));
  await nav(p, "/report/company-insights");
  await expect(V(p, "report-error")).toBeVisible({ timeout: 20000 });
  await shot(p, "13-error-state");
  await s.close();
  // empty state: TE3200's recorded empty Checking
  const t = await open({ dark, reduce: true, browser, company: "TE3200" });
  await t.page.route(/status=flagged/, (route) => route.fulfill(J({ total: 0, page: 1, limit: 25, next: null, can_decide: true, types: [], entries: [] })));
  await t.page.getByTestId("tab-checking").click();
  await expect(V(t.page, "checking-empty")).toBeVisible({ timeout: 20000 });
  await shot(t.page, "14-empty-state");
  await t.close();
  // Darshan keypad + Welcome sheet (signed out)
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: mode, reducedMotion: "reduce" });
  const { install } = await import("../offline-checks/run.mjs");
  await install(ctx, [], { persona: "owner", company: "ST7301" });
  const w = await ctx.newPage();
  await w.goto((await import("../checking/rig55.mjs")).URL0, { waitUntil: "domcontentloaded", timeout: 90000 });
  await w.evaluate(() => sessionStorage.setItem("sign_in", JSON.stringify({ code: "ST7301", phone: "9111107301" })));
  await w.reload();
  await expect(w.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 60000 });
  await w.mouse.move(195, 420);
  await w.mouse.down();
  await w.waitForTimeout(2300);
  await w.mouse.up();
  await expect(w.getByTestId("keypad-key-4")).toBeVisible();
  await shot(w, "15-darshan-keypad");
  await w.evaluate(() => sessionStorage.clear());
  await w.reload();
  await expect(w.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 60000 });
  await w.mouse.move(195, 420);
  await w.mouse.down();
  await w.waitForTimeout(2300);
  await w.mouse.up();
  await expect(w.getByTestId("welcome")).toBeVisible({ timeout: 15000 });
  await shot(w, "16-welcome-sheet");
  await ctx.close();
}
await browser.close();
console.log("shots", fs.readdirSync(dir).length, dir);
