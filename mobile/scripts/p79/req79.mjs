// F-79c (test-side): which /reports/ asks a deep link makes. usage: node scripts/p79/req79.mjs <path>
import { open } from "../a11y/rig.mjs";
const { browser, page } = await open({});
page.on("request", (r) => { if (r.url().includes("/reports/")) console.log("ASK", decodeURIComponent(r.url().split("/v1")[1] ?? r.url())); });
const nav = (p) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p);
await page.waitForTimeout(3000); await nav("/all-reports"); await page.waitForTimeout(800); await nav(process.argv[2]); await page.waitForTimeout(4000);
console.log("URL", page.url());
await browser.close();
