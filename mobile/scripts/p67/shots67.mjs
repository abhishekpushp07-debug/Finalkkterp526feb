// Phase 67 before / after pictures (test-side, snapshot answers, read-only): Bank Book (a bank chosen), Salary Register
// (cards and Table view), Audit Trail scrolled (sticky head), an empty register (website empty text / app line + chips),
// light and dark. usage: node scripts/p67/shots67.mjs before|after → reports-check/audit67/<when>/*.png
import fs from "node:fs";
import { chromium, expect, open, V } from "../checking/rig55.mjs";

const { EXE } = await import("../offline-checks/run.mjs");
const when = process.argv[2] ?? "after";
const dir = `/app/mobile/reports-check/audit67/${when}`;
fs.mkdirSync(dir, { recursive: true });
const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, path);
const SCREENS = [
  ["bank-book", `/report/bank-book?p=${encodeURIComponent(JSON.stringify({ bank: "655a7ef4-1c96-4f8e-9ea6-37d462d5d757" }))}`, 900],
  ["salary-register", "/report/register.salary", 2600],
  ["audit-trail", "/report/audit-trail", 1400],
  ["empty-daily-kharch", "/report/register.daily-kharch", 0],
  ["empty-pc-summary", "/report/pc.summary", 0],
];

async function shoot(page, name, path, down) {
  await nav(page, "/all-reports"); await page.waitForTimeout(400);
  await nav(page, path);
  await expect(page.locator('[data-testid="report-list"]:visible').first()).toBeVisible({ timeout: 30000 });
  await page.waitForTimeout(2500);
  if (down) { await page.mouse.move(195, 500); await page.mouse.wheel(0, down); await page.waitForTimeout(900); }
  await page.screenshot({ path: `${dir}/${name}.png` });
  const grid = V(page, "report-sticky-table-view");
  if (when === "after" && name.startsWith("salary-register") && (await grid.count())) {
    await grid.first().click(); await page.waitForTimeout(900);
    await page.screenshot({ path: `${dir}/${name}.table-view.png` });
    await page.mouse.move(250, 600); await page.mouse.down(); await page.mouse.move(60, 610, { steps: 8 }); await page.mouse.up();
    await page.waitForTimeout(500);
    await page.screenshot({ path: `${dir}/${name}.table-view.scrolled.png` });
  }
}

const browser = await chromium.launch({ executablePath: EXE });
for (const dark of [false, true]) {
  const s = await open({ browser, dark });
  for (const [name, path, down] of SCREENS) {
    if (dark && !["bank-book", "salary-register"].includes(name)) continue;
    try { await shoot(s.page, dark ? `${name}.dark` : name, path, down); } catch (e) { console.log("FAIL", name, String(e).slice(0, 160)); }
  }
  await s.close();
}
await browser.close();
console.log("shots", fs.readdirSync(dir).length, dir);
