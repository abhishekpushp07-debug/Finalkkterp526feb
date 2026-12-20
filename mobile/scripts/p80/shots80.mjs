// F-80 (test-side, snapshot answers, zero writes): P-57 unchecked-control order + hero, R-BUG-655 period line from "1900".
import { open } from "../a11y/rig.mjs";
const { browser, page } = await open({});
const go = async (p, ms = 4000) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p); await page.waitForTimeout(ms); };
await page.waitForTimeout(3000);
await go("/all-reports", 1200);
const second = process.argv.includes("--drill");
if (!second) await go("/report/quick.sites.unchecked-control");
if (!second) console.log("unchecked", await page.evaluate(() => {
  const vis = (e) => e.getBoundingClientRect().width > 0;
  const tiles = [...document.querySelectorAll('[data-testid*="-tile-"]')].filter(vis).map((e) => { const r = e.getBoundingClientRect(); return { id: e.dataset.testid, top: Math.round(r.top), area: Math.round(r.width * r.height) }; }).filter((t) => !/-(label|value|sub|bar|chev|chips?)$/.test(t.id)).slice(0, 8);
  const table = [...document.querySelectorAll('[data-testid$="-table"], [data-testid*="-row-0"]')].filter(vis).map((e) => Math.round(e.getBoundingClientRect().top))[0];
  return { tiles, tableTop: table ?? null };
}));
if (!second) { await page.screenshot({ path: "/app/mobile/reports-check/p80/unchecked-control.jpg", type: "jpeg", quality: 70 }); await browser.close(); process.exit(0); }
await go("/report/expense.summary");
const asks = []; page.on("request", (r) => { if (r.url().includes("/reports/")) asks.push(decodeURIComponent(r.url().split("/v1")[1] ?? "")); });
await page.getByText("Daily kharch", { exact: true }).first().click().catch((e) => console.log("no tap", String(e).slice(0, 80)));
await page.waitForTimeout(4000);
console.log("asks", asks.slice(-3));
console.log("period", await page.evaluate(() => document.body.innerText.match(/.{0,30}(1900|Shuru se).{0,30}/g)));
await page.screenshot({ path: "/app/mobile/reports-check/p80/daily-kharch-1900.jpg", type: "jpeg", quality: 70 });
await browser.close();
