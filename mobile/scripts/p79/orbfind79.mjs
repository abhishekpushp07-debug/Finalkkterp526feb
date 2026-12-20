import { open } from "/app/mobile/scripts/a11y/rig.mjs";
const { browser, page } = await open({});
const nav = (p) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p);
await page.waitForTimeout(3000); await nav("/all-reports"); await page.waitForTimeout(1000); await nav("/report/company-insights"); await page.waitForTimeout(4000);
console.log(await page.evaluate(() => [...document.querySelectorAll('[data-testid*="orb"], [data-testid$="-bar"]')].map((e) => e.dataset.testid).slice(0, 12).join(" ")));
await browser.close();
