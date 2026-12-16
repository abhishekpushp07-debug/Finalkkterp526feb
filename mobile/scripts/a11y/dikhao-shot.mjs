// usage: node scripts/a11y/dikhao-shot.mjs [--dark] [--w=360] → reports-check/dikhao-<mode>.png (snapshot data)
import { open } from "./rig.mjs";
const dark = process.argv.includes("--dark");
const w = Number(process.argv.find((a) => a.startsWith("--w="))?.split("=")[1] ?? 390);
const { browser, page, seen } = await open({ dark, viewport: { width: w, height: 844 } });
const go = async (p, ms = 3500) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p); await page.waitForTimeout(ms); };
// by taps (a history jump would remount the shell): Home → All reports → the Payments Analysis line
await page.getByTestId("grid-all-reports").click();
await page.waitForTimeout(2500);
const line = page.locator('[data-testid="all-reports-line-more-full-reports-full.financial.payments-analysis"], [data-testid$="-full.financial.payments-analysis"]').first();
for (let k = 0; k < 40 && !(await line.isVisible().catch(() => false)); k++) { await page.mouse.move(195, 500); await page.mouse.wheel(0, 500); await page.waitForTimeout(250); }
await line.click();
await page.waitForTimeout(4000);
const tag = `${dark ? "dark" : "light"}-${w}`;
await page.screenshot({ path: `/app/mobile/reports-check/dikhao-${tag}.png` });
const chips = await page.evaluate(() => [...document.querySelectorAll('[data-testid^="dikhao-chip-"]')].map((e) => `${e.dataset.testid.slice(12)}|${e.getAttribute("aria-selected")}|${e.innerText}`));
console.log(JSON.stringify(chips));
await page.getByTestId("dikhao-chip-quick.payments.by-bank").click();
await page.waitForTimeout(3500);
await page.screenshot({ path: `/app/mobile/reports-check/dikhao-${tag}-by-bank.png` });
console.log(page.url(), JSON.stringify(seen.filter((s) => /reports\/|MISSED/.test(s)).slice(-4)));
await browser.close();
