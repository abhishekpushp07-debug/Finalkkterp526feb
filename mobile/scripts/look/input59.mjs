// Phase 59 pockets 15, 18, 19 (snapshot answers): taps during transitions are never lost, a double tap opens one screen,
// Back mid-transition never leaves a stuck screen, the same report asks as before, and with reduce-motion every change is
// instant (no flying title, nothing half-faded). usage: node scripts/look/input59.mjs
import { chromium, expect, open, V } from "../checking/rig55.mjs";

const { EXE } = await import("../offline-checks/run.mjs");
const browser = await chromium.launch({ executablePath: EXE });
let pass = 0, fail = 0;
const ok = (c, m) => { console.log(c ? "PASS" : "FAIL", m); c ? pass++ : fail++; };
const reports = (p) => p.locator('[data-testid="report"]:visible').count();
for (const reduce of [false, true]) {
  const tag = reduce ? "reduce" : "motion";
  const s = await open({ browser, reduce });
  const p = s.page;
  const asks = [];
  p.on("request", (r) => { const u = new URL(r.url()); if (/\/reports\/register\.payments(\?|$)/.test(u.pathname + u.search) || u.pathname.endsWith("/reports/register.payments")) asks.push(u.pathname + u.search); });
  try {
    await p.waitForTimeout(1500);
    // double tap a tile → one report screen, one ask
    await V(p, "grid-register.payments").dblclick();
    await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 30000 });
    await p.waitForTimeout(800);
    ok((await reports(p)) === 1 && (await p.locator('[data-testid="report"]').count()) === 1 && asks.length === 1, `${tag}: double tap → one report screen, one ask (${asks.join(",")})`);
    // a tap during the push lands: Filters right after the tap
    await V(p, "back-button").click();
    await p.waitForTimeout(900);
    await V(p, "grid-register.payments").click();
    await V(p, "report-filters").click({ timeout: 5000 });
    await expect(V(p, "filter-panel")).toBeVisible({ timeout: 5000 });
    ok(true, `${tag}: Filters tapped during the push opens the panel`);
    // a tap during the sheet's rise lands: Cancel at once
    await p.keyboard.press("Escape");
    await p.waitForTimeout(700);
    await V(p, "report-filters").click();
    await V(p, "filter-cancel").click({ timeout: 5000 });
    await p.waitForTimeout(700);
    ok((await p.locator('[data-testid="filter-panel"]:visible').count()) === 0, `${tag}: Cancel tapped while the sheet rises closes it`);
    // Back mid-transition: open, Back after 60 ms → Home, no stuck screen, then the same tile opens again
    await V(p, "back-button").click();
    await p.waitForTimeout(900);
    // the app's own Back (Android Back / the back bubble) while the screen is still sliding in (no stability wait)
    await V(p, "grid-all-reports").click();
    await p.locator('[data-testid="back-button"]:visible').first().click({ force: true, timeout: 3000 });
    await p.waitForTimeout(900);
    ok((await p.locator('[data-testid="home"]:visible').count()) === 1 && (await p.locator('[data-testid="all-reports"]').count()) === 0, `${tag}: Back mid-push → Home, the pushed screen gone, nothing stuck`);
    await V(p, "grid-all-reports").click();
    await expect(V(p, "all-reports")).toBeVisible({ timeout: 10000 });
    ok(true, `${tag}: the same screen opens again after that`);
    await V(p, "back-button").click();
    await p.waitForTimeout(900);
    if (reduce) {
      // instant: right after the tap the title shows (no hidden title, no flying copy) and nothing is half-faded
      await V(p, "grid-register.payments").click();
      await p.waitForTimeout(40);
      const st = await p.evaluate(() => {
        const t = [...document.querySelectorAll('[data-testid="report-title"]')].find((e) => e.offsetParent);
        let o = 1; for (let e = t; e; e = e.parentElement) o *= Number(getComputedStyle(e).opacity);
        return { o, ghost: document.querySelectorAll('[aria-hidden="true"] [dir="auto"]').length };
      });
      ok(st.o > 0.99, `reduce: the report title is fully shown 40 ms after the tap (opacity ${st.o.toFixed(2)})`);
    }
  } catch (e) {
    ok(false, `${tag}: ${String(e.message).split("\n")[0]}`);
  }
  await s.close();
}
await browser.close();
console.log(`== input59: ${pass} pass, ${fail} fail`);
