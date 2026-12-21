// Phase 80 (test-side, snapshot): a close crop of the दिखाओ lens row (and Cards / Table) for the light / dark look.
// usage: node scripts/p80/lenszoom80.mjs [--dark] → reports-check/audit80/lens-<theme>.png
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";
const dark = process.argv.includes("--dark");
const { browser, page } = await open({ dark });
const go = async (p, ms) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p); await page.waitForTimeout(ms); };
await page.waitForTimeout(3000); await go("/all-reports", 1200); await go("/report/full.projects.site-performance", 4000);
const lens = page.locator('[data-testid="lens-dikhao-chip"]:visible').first();
const b = await lens.boundingBox();
fs.mkdirSync("/app/mobile/reports-check/audit80", { recursive: true });
await page.waitForTimeout(800);
await page.screenshot({ path: `/app/mobile/reports-check/audit80/lens-${dark ? "dark" : "light"}.png`, clip: { x: 0, y: Math.max(0, b.y - 24), width: 390, height: b.height + 48 }, scale: "device" });
console.log("lens", Math.round(b.width), "x", Math.round(b.height), "light droplet", await lens.evaluate((e) => e.innerHTML.includes("DDF1F3") || e.innerHTML.toLowerCase().includes("ddf1f3")));
await browser.close();
