// Phase 81 JRN-1287 (test-side): reduce-motion → every delight is an instant change (no in-between frames).
import { open } from "../a11y/rig.mjs";
const { browser, page } = await open({ reduce: true });
console.log("glow after sign-in", await page.locator('[data-testid="diya-glow"]').count());
await page.waitForTimeout(3000);
await page.evaluate(() => globalThis.__cheer81());
const probe = () => page.evaluate(() => { const c = document.querySelector('[data-testid="celebrate"]'); if (!c) return "none"; const o = [...c.querySelectorAll("div")].map((d) => Number(getComputedStyle(d).opacity)); return { pill: getComputedStyle(c.querySelector('[data-testid="celebrate-line"]').closest("div").parentElement).opacity, drops: o.filter((x) => x > 0 && x < 1).length }; });
for (const ms of [30, 300, 1200]) { await page.waitForTimeout(ms === 30 ? 30 : ms - 30); console.log("cheer", ms, JSON.stringify(await probe())); }
await page.waitForTimeout(1400);
console.log("cheer gone at ~2.6 s", await page.locator('[data-testid="celebrate"]').count());
await page.evaluate(() => globalThis.__fluxPull(80)); await page.waitForTimeout(60);
await page.evaluate(() => globalThis.__fluxPull(0)); await page.waitForTimeout(80);
console.log("splash ring opacity", await page.evaluate(() => [...document.querySelectorAll('[data-testid="pull-splash"] div')].map((d) => getComputedStyle(d).opacity).join(",")));
await browser.close(); process.exit(0);
