// Phase 83 JRN-1322 (test-side, snapshot answers): a report scrolled down → > 2 min away → PIN → same report, same place.
import { open } from "../a11y/rig.mjs";

const RID = process.argv[2] ?? "register.bills";
const { browser, page } = await open({});
const go = async (p, ms) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p); await page.waitForTimeout(ms); };
// the first row whose top is below the title bar (≈ what the eye sees first)
const firstRow = () => page.evaluate(() => [...document.querySelectorAll('[data-testid^="row-"]')].map((e) => [e.dataset.testid, e.getBoundingClientRect()]).filter(([, r]) => r.height > 0 && r.top > 120).sort((a, b) => a[1].top - b[1].top).map(([t, r]) => `${t}@${Math.round(r.top)}`)[0]);
await page.waitForTimeout(3000);
await go(`/report/${RID}`, 5000);
await page.mouse.move(195, 500);
for (let i = 0; i < 8; i++) { await page.mouse.wheel(0, 260); await page.waitForTimeout(120); }
await page.waitForTimeout(900);
const before = await firstRow();
const hide = (h) => page.evaluate((h) => { Object.defineProperty(document, "visibilityState", { configurable: true, get: () => (h ? "hidden" : "visible") }); Object.defineProperty(document, "hidden", { configurable: true, get: () => h }); document.dispatchEvent(new Event("visibilitychange")); }, h);
await hide(true); await page.waitForTimeout(300);
await page.evaluate(() => { const real = Date.now; Date.now = () => real() + 3 * 60 * 1000; });
await hide(false); await page.waitForTimeout(2500);
const locked = await page.locator('[data-testid="darshan-photo-01"]:visible').count();
await page.mouse.move(195, 420); await page.mouse.down(); await page.waitForTimeout(2300); await page.mouse.up();
for (const d of "4643") await page.getByTestId("keypad-key-" + d).click();
const t0 = Date.now();
await page.locator('[data-testid="home"]').first().waitFor({ state: "attached", timeout: 20000 }).catch(() => null);
const homeMs = Date.now() - t0;
await page.waitForTimeout(5000);
const after = await firstRow();
const at = await page.evaluate(() => location.pathname);
const same = before && after && before.split("@")[0] === after.split("@")[0] && Math.abs(Number(before.split("@")[1]) - Number(after.split("@")[1])) <= 8;
console.log("RESUME83", JSON.stringify({ locked: locked > 0, at, before, after, samePlace: !!same, homeAfterPinMs: homeMs }));
await browser.close();
process.exit(0);
