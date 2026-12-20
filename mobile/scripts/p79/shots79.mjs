// Phase 79 (test-side, snapshot answers, zero writes): the 4 reference screens, 390 × 844.
// usage: node scripts/p79/shots79.mjs [--dark] [--set=before|after] [--only=a,b] → reports-check/audit79/<set>/<light|dark>/<name>.jpg
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";

const dark = process.argv.includes("--dark");
const set = process.argv.find((a) => a.startsWith("--set="))?.split("=")[1] ?? "after";
const only = process.argv.find((a) => a.startsWith("--only="))?.split("=")[1]?.split(",");
const dir = `/app/mobile/reports-check/audit79/${set}/${dark ? "dark" : "light"}`;
fs.mkdirSync(dir, { recursive: true });
const { browser, page } = await open({ dark });
// Home's Pinned row needs pins: the recorded catalog (pins []) is answered with 6 of its own reports pinned — test-side only, never a PUT.
const snap = "/app/mobile/.snapshot/ST7301/owner/";
const rec = JSON.parse(fs.readFileSync(snap + JSON.parse(fs.readFileSync(snap + "manifest.json", "utf8")).answers["/catalog"].file, "utf8")).body;
const byId = new Map(rec.groups.flatMap((g) => g.reports).map((r) => [r.id, r]));
const PIN = ["current-status", "register.payments", "total-party-dues", "bank-book", "full.projects.site-performance", "wallet-ledger"].filter((id) => byId.has(id));
const pinned = { ...rec, pinned: { most: 8, reports: PIN.map((id) => byId.get(id)) } };
const H = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" };
if (!process.argv.includes("--no-pins")) await page.route(/\/owner-app\/v1\/catalog$/, (r) => r.fulfill({ status: 200, headers: H, json: pinned }));
const go = async (p, ms = 3500) => {
  if (p.startsWith("/report/")) await go("/all-reports", 700);
  await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p);
  await page.waitForTimeout(ms);
};
const shot = async (name) => { await page.screenshot({ path: `${dir}/${name}.jpg`, type: "jpeg", quality: 72 }); console.log("shot", name); };
const want = (n) => !only || only.includes(n);
// ref 1 — segments: a report with दिखाओ views, then the lens moved to the 2nd view
if (want("ref1-segments")) {
  await go("/report/full.projects.site-performance");
  const chips = page.locator('[data-testid^="dikhao-chip-"]:visible');
  if ((await chips.count()) > 1) await chips.nth(1).click().catch(() => {});
  await page.waitForTimeout(2500);
  await shot("ref1-segments");
}
// ref 2 — a website percent tile with its orb
if (want("ref2-orb")) {
  // F-79c: the orb of a positive website percent ("Bills as % of Net Receipt", drawn capped full), not the negative margins
  await go("/report/company-insights");
  await page.mouse.move(195, 500);
  const orbs = page.getByText("Bills as % of Net Receipt", { exact: true });
  for (let i = 0; i < 80 && (await orbs.count()) === 0; i++) { await page.mouse.wheel(0, 300); await page.waitForTimeout(200); }
  for (let i = 0; i < 12; i++) {
    const b = await orbs.first().boundingBox();
    if (!b || (b.y > 250 && b.y < 550)) break;
    await page.mouse.wheel(0, b.y - 400);
    await page.waitForTimeout(400);
  }
  await page.waitForTimeout(1800);
  await shot("ref2-orb");
}
// ref 3 — group / story cards with liquid orbs
if (want("ref3-cards")) { await go("/all-reports"); await shot("ref3-cards"); }
// ref 4 — Home: greeting, pinned bubbles, grid, tab bar
if (want("ref4-home")) { await go("/home"); await shot("ref4-home"); }
if (want("important")) {
  await go("/home");
  await page.locator('[data-testid="naye-important-pill"]:visible').first().evaluate((e) => e.scrollIntoView({ block: "center" })).catch(() => {});
  await page.waitForTimeout(1200);
  await shot("important");
}
if (want("settings")) { await go("/profile"); await shot("settings"); }
await browser.close();
