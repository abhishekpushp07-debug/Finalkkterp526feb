// Phase 84 (test-side, snapshot answers, zero writes): the 20 light critique screens — 10 reports, 6 app screens, "+" sheet,
// filter panel, facts sheet and the Darshan keypad (PIN lock), 390 × 844.
// usage: node scripts/p84/shots84.mjs [--dark] [--set=before|after] [--only=a,b] → reports-check/light84/<set>[-dark]/<name>.jpg
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";

const dark = process.argv.includes("--dark");
const set = process.argv.find((a) => a.startsWith("--set="))?.split("=")[1] ?? "after";
const only = process.argv.find((a) => a.startsWith("--only="))?.split("=")[1]?.split(",");
const BANK = encodeURIComponent(JSON.stringify({ bank: "655a7ef4-1c96-4f8e-9ea6-37d462d5d757" }));
const REPORTS = [
  ["bank-book", `/report/bank-book?p=${BANK}`], ["party-summary", "/report/quick.people.party-summary"],
  ["site-performance", "/report/full.projects.site-performance"], ["total-party-dues", "/report/total-party-dues"],
  ["current-status", "/report/current-status"], ["payments-register", "/report/register.payments"],
  ["cash-flow", "/report/full.financial.cash-flow"], ["staff-salary-advance", "/report/salary.staff-ledger-summary"],
  ["credit-analysis", "/report/full.parties.credit-analysis"], ["company-insights", "/report/company-insights"],
];
const SCREENS = [["home", "/home"], ["bill", "/bill"], ["payment", "/payment"], ["checking", "/checking"], ["all-reports", "/all-reports"], ["settings", "/profile"]];
const dir = `/app/mobile/reports-check/light84/${set}${dark ? "-dark" : ""}`;
fs.mkdirSync(dir, { recursive: true });
const want = (n) => !only || only.includes(n);
const { browser, page } = await open({ dark });
const go = async (p, ms = 3500) => {
  if (p.startsWith("/report/")) await go("/all-reports", 700);
  await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p);
  await page.waitForTimeout(ms);
};
const shot = async (name) => { await page.screenshot({ path: `${dir}/${name}.jpg`, type: "jpeg", quality: 72 }); console.log("shot", name); };
const tapThen = async (name, path, sel) => {
  if (!want(name)) return;
  await go(path);
  await page.locator(sel).first().click().catch(() => {});
  await page.waitForTimeout(1500);
  await shot(name);
};
for (const [name, path] of [...REPORTS, ...SCREENS]) if (want(name)) { await go(path); await shot(name); }
await tapThen("plus-sheet", "/home", '[data-testid="tab-plus"]:visible');
await tapThen("filter-panel", "/report/quick.people.party-summary", '[data-testid="report-filters"]:visible');
await tapThen("facts-sheet", `/report/bank-book?p=${BANK}`, '[data-testid$="-tile-5"]:visible');
await browser.close();
if (want("keypad")) {
  const lock = await open({ dark, signIn: false });
  await lock.page.evaluate(() => sessionStorage.setItem("sign_in", JSON.stringify({ code: "ST7301", phone: "9111107301" })));
  await lock.page.reload();
  await lock.page.getByTestId("darshan-photo-01").waitFor({ state: "visible", timeout: 60000 }).catch(() => {});
  await lock.page.mouse.move(195, 420);
  await lock.page.mouse.down();
  await lock.page.waitForTimeout(2300);
  await lock.page.mouse.up();
  await lock.page.getByTestId("keypad").waitFor({ state: "visible", timeout: 60000 }).catch(() => {});
  await lock.page.waitForTimeout(2500);
  await lock.page.screenshot({ path: `${dir}/keypad.jpg`, type: "jpeg", quality: 72 });
  console.log("shot keypad");
  await lock.browser.close();
}
