// Phase 85 (test-side, snapshot answers, zero writes): Q-1360 help coverage, Q-1361 "Naya kya hai" once over 3 reopen
// cycles, Q-1362 no hold mention on the pre-sign-in screens; shots → reports-check/help85/.
// usage: node scripts/p85/help85.mjs [--dark]
import fs from "node:fs";
import { open, unlock } from "../a11y/rig.mjs";

const dark = process.argv.includes("--dark");
const dir = "/app/mobile/reports-check/help85";
fs.mkdirSync(dir, { recursive: true });
const MUST = ["darshan", "card-tap", "chevron", "pin", "files", "chips", "hisse", "table", "dikhao", "check-all", "checking", "lock", "back", "offline"];
const HOLD = /\b(hold|2[\s-]?second|do second|dabaye rakh|ungli rakh|rakhe rahiye|lamba daba)/i;
const out = { mode: dark ? "dark" : "light" };
const { browser, page } = await open({ dark, signIn: false });
const wait = (ms) => page.waitForTimeout(ms);
const text = () => page.evaluate(() => document.body.innerText);
const shot = (n) => page.screenshot({ path: `${dir}/${out.mode}-${n}.jpg`, type: "jpeg", quality: 72 });
const sheet = () => page.locator('[data-testid="whats-new"]:visible').count();

// Q-1362: Darshan, the Welcome sheet (3 tabs), link code, PIN lock — signed out, before any sign-in
const pre = [];
await page.getByTestId("darshan-photo-01").waitFor({ timeout: 60000 }).catch(() => {});
await wait(1500); pre.push(["darshan", await text()]);
await page.mouse.move(195, 420); await page.mouse.down(); await wait(2300); await page.mouse.up(); await wait(1500);
pre.push(["after-hold", await text()]);
for (const t of ["welcome-tab-new", "welcome-tab-join", "welcome-link-code"]) {
  await page.getByTestId(t).first().click({ timeout: 5000 }).catch(() => {}); await wait(900); pre.push([t, await text()]);
}
out.preScreens = pre.length; out.preHold = pre.filter(([, t]) => HOLD.test(t)).map(([n, t]) => [n, t.match(HOLD)[0]]);

// Q-1361: an older version on the phone → the sheet once after the PIN; then 3 reopen cycles (reload + PIN) → never again
await page.evaluate(() => localStorage.setItem("news_seen", JSON.stringify("1.0.0·phase-84")));
const counts = [];
for (let i = 0; i < 4; i++) {
  await unlock(page);
  await wait(2500);
  const n = await sheet();
  counts.push(n);
  if (n && i === 0) { await shot("whats-new"); await page.getByTestId("whats-new-ok").click(); await wait(800); }
}
out.newsShown = counts; out.newsOnce = counts[0] === 1 && counts.slice(1).every((n) => n === 0);
out.stored = await page.evaluate(() => localStorage.getItem("news_seen"));

// Q-1360: Settings → Madad: every card of the checklist, the "Naya kya hai" re-open from there
await page.evaluate(() => { history.pushState({}, "", "/profile"); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); });
await wait(2500); await page.getByTestId("profile-help").first().click(); await wait(2500);
const keys = await page.evaluate(() => [...document.querySelectorAll('[data-testid^="help-card-"]')].map((e) => e.dataset.testid).filter((t) => /^help-card-[a-z-]+$/.test(t) && !t.endsWith("-title")).map((t) => t.slice(10)));
out.cards = keys.length; out.missing = MUST.filter((k) => !keys.includes(k));
out.arts = await page.locator('[data-testid^="help-art-"]').count();
await shot("help-top");
await page.getByTestId("help-card-offline").scrollIntoViewIfNeeded().catch(() => {});
await wait(900); await shot("help-lower");
await page.getByTestId("help-whats-new").first().click(); await wait(1500);
out.reopen = await sheet(); await shot("help-reopen");
console.log("HELP85", JSON.stringify(out));
await browser.close();
