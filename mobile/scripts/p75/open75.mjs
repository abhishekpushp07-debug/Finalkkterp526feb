// Phase 75 Q-1162 (test-side, snapshot answers, read-only): ms from opening a report (from All Reports) to the first frame
// that shows a figure (a tile value or a table line), 20 reports, CPU 4×. Measured in the page (performance.now + frames).
// usage: node scripts/p75/open75.mjs [--prod]  → /tmp/p75/open75[-prod].json   (--prod: the minified web export, as a release;
// build it first: npx expo export --platform web --output-dir /tmp/dharm-web)
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";
import * as speed from "../speed/measure.mjs";

const prod = process.argv.includes("--prod");

const IDS = ["current-status", "register.payments", "register.bills", "bank-book", "cash-day-book", "total-party-dues", "expense.summary",
  "salary.staff-ledger-summary", "quick.people.staff-advance", "stock-ledger", "real-stock-status", "register.challans", "tds-register",
  "tax-summary", "company-insights", "p2.deal-summary", "register.daily-kharch", "category-kharch", "full.parties.credit-analysis", "register.loans"];
const { browser, page } = prod ? await prodPage() : await open({ cpu: 4, viewport: { width: 390, height: 844 } });

async function prodPage() {
  const o = await speed.open(await speed.base());
  await speed.toHome(o.page);
  const cdp = await o.page.context().newCDPSession(o.page);
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  return o;
}
const go = (p) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p);
const out = [];
for (const id of IDS) {
  await go("/all-reports");
  await page.waitForTimeout(1500);
  const ms = await page.evaluate((id) => new Promise((done) => {
    const t0 = performance.now();
    history.pushState({}, "", `/report/${id}`);
    dispatchEvent(new PopStateEvent("popstate", { state: history.state }));
    const look = () => {
      const fig = [...document.querySelectorAll('[data-testid$="-value"],[data-testid^="row-b-"]')].some((e) => e.checkVisibility() && /\d/.test(e.innerText));
      if (fig) done(Math.round(performance.now() - t0));
      else if (performance.now() - t0 > 15000) done(null);
      else requestAnimationFrame(look);
    };
    requestAnimationFrame(look);
  }), id);
  out.push({ id, ms });
  console.log(id, ms);
}
const v = out.map((x) => x.ms).filter((x) => x !== null).sort((a, b) => a - b);
const median = v.length ? (v[(v.length - 1) >> 1] + v[v.length >> 1]) / 2 : null;
console.log(`median ${median} ms · worst ${v[v.length - 1]} ms · missing ${out.length - v.length}`);
fs.mkdirSync("/tmp/p75", { recursive: true });
fs.writeFileSync(`/tmp/p75/open75${prod ? "-prod" : ""}.json`, JSON.stringify({ out, median }, null, 1));
await browser.close();
if (prod) process.exit(0); // the export's local server keeps running otherwise
