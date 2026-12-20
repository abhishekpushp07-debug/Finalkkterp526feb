import { open } from "/app/mobile/scripts/a11y/rig.mjs";
const { browser, page } = await open({});
await page.waitForTimeout(3000);
for (const p of ["/all-reports", "/report/full.financial.cash-flow"]) { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p); await page.waitForTimeout(1500); }
await page.waitForTimeout(3500);
await page.locator('[data-testid="report-filters"]:visible').first().click();
await page.waitForTimeout(2000);
console.log(await page.evaluate(() => [...document.querySelectorAll('[data-testid*="filter"]')].filter((e) => e.offsetParent).map((e) => e.dataset.testid + "/" + (e.getAttribute("role") || "")).slice(0, 40).join(" ")));
console.log(await page.evaluate(() => [...document.querySelectorAll('[data-testid$="-lens"]')].map((e) => e.dataset.testid).join(" ")));
await browser.close();
