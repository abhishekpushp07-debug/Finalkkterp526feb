// Phase 78 (test-side, snapshot): the expense.summary "total me nahi" section and the "Abhi ka" line, light.
// usage: node scripts/p78/look78.mjs → reports-check/p78/*.jpg
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";
const { browser, page } = await open({});
fs.mkdirSync("/app/mobile/reports-check/p78", { recursive: true });
await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, "/report/expense.summary");
await page.waitForTimeout(3500);
await page.screenshot({ path: "/app/mobile/reports-check/p78/expense-top.jpg", type: "jpeg", quality: 60 });
const b = page.locator('[data-testid$="-not-in-total"]').first();
await page.mouse.move(195, 500);
for (let i = 0; i < 60 && !(await b.count()); i++) { await page.mouse.wheel(0, 700); await page.waitForTimeout(200); }
await b.scrollIntoViewIfNeeded().catch(() => {});
await page.waitForTimeout(800);
await page.screenshot({ path: "/app/mobile/reports-check/p78/expense-not-in-total.jpg", type: "jpeg", quality: 60 });
console.log("badge", await b.count(), "as-of", await page.locator('[data-testid="report-as-of"]').count());
await browser.close();
