// Phase 76 (test-side, snapshot answers, zero writes): the critique set — 10 reports and 10 app screens, 390 × 844.
// usage: node scripts/p76/shots76.mjs [--dark] [--set=before|after] [--only=name,name] → reports-check/audit76/<set>/<light|dark>/<name>.jpg
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";

const dark = process.argv.includes("--dark");
const set = process.argv.find((a) => a.startsWith("--set="))?.split("=")[1] ?? "after";
const only = process.argv.find((a) => a.startsWith("--only="))?.split("=")[1]?.split(",");
const BANK = encodeURIComponent(JSON.stringify({ bank: "655a7ef4-1c96-4f8e-9ea6-37d462d5d757" }));
export const REPORTS = [
  ["bank-book", `/report/bank-book?p=${BANK}`], ["party-summary", "/report/quick.people.party-summary"],
  ["site-performance", "/report/full.projects.site-performance"], ["total-party-dues", "/report/total-party-dues"],
  ["current-status", "/report/current-status"], ["payments-register", "/report/register.payments"],
  ["cash-flow", "/report/full.financial.cash-flow"], ["staff-ledger", "/report/salary.staff-ledger-summary"],
  ["credit-analysis", "/report/full.parties.credit-analysis"], ["company-insights", "/report/company-insights"],
];
const SCREENS = [["home", "/home"], ["bill", "/bill"], ["payment", "/payment"], ["checking", "/checking"], ["all-reports", "/all-reports"],
  ["story-ledgers", "/story/ledgers"], ["settings", "/account"]];
const dir = `/app/mobile/reports-check/audit76/${set}/${dark ? "dark" : "light"}`;
fs.mkdirSync(dir, { recursive: true });
const { browser, page } = await open({ dark });
const go = async (p, ms = 3500) => {
  if (p.startsWith("/report/")) await go("/all-reports", 700); // a report after a report: leave first, so the screen remounts
  await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p);
  await page.waitForTimeout(ms);
};
const shot = async (name) => { await page.screenshot({ path: `${dir}/${name}.jpg`, type: "jpeg", quality: 70 }); console.log("shot", name); };
const want = (n) => !only || only.includes(n);
for (const [name, path] of [...REPORTS, ...SCREENS]) if (want(name)) { await go(path); await shot(name); }
if (want("plus-sheet")) {
  await go("/home");
  await page.getByTestId("tab-plus").first().click().catch(() => {});
  await page.waitForTimeout(1500);
  await shot("plus-sheet");
}
if (want("filter-panel")) {
  await go("/report/quick.people.party-summary");
  await page.locator('[data-testid="report-filters"]:visible').first().click().catch(() => {});
  await page.waitForTimeout(1500);
  await shot("filter-panel");
}
if (want("facts-sheet")) {
  await go(`/report/bank-book?p=${BANK}`);
  const t = page.locator('[data-testid$="-tile-5"]:visible').first();
  await t.click().catch(() => {});
  await page.waitForTimeout(1500);
  await shot("facts-sheet");
}
await browser.close();
