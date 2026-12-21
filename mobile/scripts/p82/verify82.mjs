// Phase 82 (test-side, snapshot answers, zero website writes): Back order, offline 20 screens, slow 8 s, resume after 2 min.
// usage: node scripts/p82/verify82.mjs <back|offline|slow|resume>
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";

const OUT = "/app/mobile/reports-check/android82";
fs.mkdirSync(OUT, { recursive: true });
const scene = process.argv[2];
const V = (page, s) => page.locator(`${s}:visible`);
const go = async (page, p, ms = 4000) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p); await page.waitForTimeout(ms); };
const where = (page) => page.evaluate(() => location.pathname);
const shot = (page, n) => page.screenshot({ path: `${OUT}/${n}.jpg`, type: "jpeg", quality: 60 });

async function back() {
  const { browser, page } = await open({});
  await page.waitForTimeout(3000);
  const steps = [];
  const wrong = (cond, what) => { console.log(`${cond ? "ok" : "WRONG"} ${what}`); return cond ? 0 : 1; };
  let bad = 0;
  await go(page, "/report/total-party-dues", 5000);
  await V(page, '[data-testid="row-b-2-r0"]').click(); await page.waitForTimeout(4500);
  const drillAt = await where(page);
  const drilled = drillAt !== "/report/total-party-dues";
  const row = V(page, '[data-testid^="row-b-"][data-testid$="-r0"]').first();
  const box = await row.boundingBox();
  await page.mouse.move(box.x + 30, box.y + 10); await page.mouse.down(); await page.waitForTimeout(800); await page.mouse.up();
  await page.waitForTimeout(900);
  const sheet = await V(page, '[data-testid="facts-sheet"]').count();
  if (!sheet) { await row.click(); await page.waitForTimeout(900); }
  bad += wrong((await V(page, '[data-testid="facts-sheet"]').count()) > 0, `facts sheet open on ${drillAt} (drilled ${drilled})`);
  await page.keyboard.press("Escape"); await page.waitForTimeout(900);
  bad += wrong((await V(page, '[data-testid="facts-sheet"]').count()) === 0 && (await where(page)) === drillAt, "Back 1 → facts sheet closed, same screen");
  await V(page, '[data-testid="report-filters"]').first().click().catch(() => null); await page.waitForTimeout(1200);
  const panel = await V(page, '[data-testid="filter-panel"]').count();
  if (panel) { await page.keyboard.press("Escape"); await page.waitForTimeout(900); bad += wrong((await V(page, '[data-testid="filter-panel"]').count()) === 0 && (await where(page)) === drillAt, "Back → filter panel closed, same screen"); }
  // a screen's Back = the stack's pop (router.back), as the Android Back does for a pushed screen
  await V(page, '[data-testid="back-button"]').last().click(); await page.waitForTimeout(2500);
  if (drilled) bad += wrong((await where(page)) === "/report/total-party-dues", `Back → report (${await where(page)})`);
  if (drilled) { await V(page, '[data-testid="back-button"]').last().click(); await page.waitForTimeout(2500); }
  bad += wrong(/^\/(home)?$/.test(await where(page)), `Back → Home (${await where(page)})`);
  await V(page, '[data-testid="tab-plus"]').click(); await page.waitForTimeout(900);
  bad += wrong((await V(page, '[data-testid="plus-sheet"]').count()) > 0, '"+" sheet open');
  await page.keyboard.press("Escape"); await page.waitForTimeout(900);
  bad += wrong((await V(page, '[data-testid="plus-sheet"]').count()) === 0 && /^\/(home)?$/.test(await where(page)), 'Back → "+" sheet closed, still Home');
  console.log(steps.join("\n")); console.log("BACK wrong", bad);
  await browser.close();
}

const SCREENS = process.env.ONLY_NEW ? [] : ["/home", "/all-reports", "/checking", "/bill", "/payment", "/profile", "/masters", "/report/expense.summary", "/report/register.bills", "/report/tax-summary", "/report/loan-interest", "/report/lender-statements", "/report/pc.site-wise", "/report/salary-tds-pending", "/report/register.payments", "/report/register.challans", "/report/current-status", "/report/category-kharch", "/report/wallet-ledger", "/report/quick.suppliers.due-summary"];

/** Q-1302: per screen — opened online, network off (strip, still readable), a new screen opened offline (line, not blank), back on. */
async function offline() {
  const { browser, context, page } = await open({});
  let errors = 0; page.on("pageerror", () => errors++);
  // the snapshot rig answers in the browser, so "offline" also fails every API call here (as the phone would)
  let off = false;
  const cut = async (on) => { off = on; await context.setOffline(on); };
  await page.route(/\/api\//, (r) => (off ? r.abort("internetdisconnected") : r.fallback()));
  await page.waitForTimeout(3000);
  let bad = 0;
  for (const [i, p] of SCREENS.entries()) {
    await go(page, p, 4500);
    await cut(true); await page.waitForTimeout(700);
    const strip = await V(page, '[data-testid="offline-strip"]').count();
    const text = (await page.evaluate(() => document.body.innerText)).replace(/Internet nahi hai/g, "").trim().length;
    const crash = await page.getByText(/Something went wrong|Kuch gadbad/).count();
    await cut(false); await page.waitForTimeout(1200);
    const ok = strip > 0 && text > 80 && !crash;
    if (!ok) bad++;
    if (i < 2) await shot(page, `offline-${i}`);
    console.log(ok ? "ok" : "BAD", p, "strip", strip, "text", text, "crash", crash);
  }
  // a screen opened while offline: the calm line, then on its own when the network is back
  await cut(true);
  await go(page, "/report/register.govt-receipts", 6000);
  const line = await V(page, '[data-testid="report-error"]').count();
  await shot(page, "offline-new-screen");
  await cut(false); await page.waitForTimeout(6000); await shot(page, "offline-back-online");
  const back = await V(page, '[data-testid^="block-"], [data-testid^="row-"]').count();
  console.log("new screen offline: line", line, "→ online, content", back > 0, "| page errors", errors);
  console.log("OFFLINE bad", bad + (line && back ? 0 : 1) + errors, "of", SCREENS.length);
  await browser.close();
}

/** REQ-1304: a report answer held 12 s (in the browser) → the 8 s line + Dobara. */
async function slow() {
  const { browser, page } = await open({});
  await page.waitForTimeout(3000);
  await page.route(/\/reports\/register\.trip(\?|$)/, async (r) => { await new Promise((ok) => setTimeout(ok, 12000)); return r.fallback(); });
  await go(page, "/report/register.trip", 9000);
  const t = await V(page, '[data-testid="report-skeleton-slow"]').innerText().catch(() => "none");
  const again = await V(page, '[data-testid="report-skeleton-slow-again"]').count();
  await shot(page, "slow-8s");
  console.log("SLOW at 9 s:", t, "| Dobara", again);
  await browser.close();
}

/** REQ-1305: hidden > 2 min (Date moved on, visibility events) → PIN → the same screen. */
async function resume() {
  const { browser, page } = await open({});
  await page.waitForTimeout(3000);
  await go(page, "/report/tax-summary", 5000);
  const hide = (h) => page.evaluate((h) => { Object.defineProperty(document, "visibilityState", { configurable: true, get: () => (h ? "hidden" : "visible") }); Object.defineProperty(document, "hidden", { configurable: true, get: () => h }); document.dispatchEvent(new Event("visibilitychange")); }, h);
  await hide(true); await page.waitForTimeout(300);
  await page.evaluate(() => { const real = Date.now; const k = real() ; Date.now = () => real() - k + k + 3 * 60 * 1000; });
  await hide(false); await page.waitForTimeout(2500);
  const locked = await V(page, '[data-testid="darshan-photo-01"]').count();
  await page.mouse.move(195, 420); await page.mouse.down(); await page.waitForTimeout(2300); await page.mouse.up();
  for (const d of "4643") await page.getByTestId("keypad-key-" + d).click();
  await page.waitForTimeout(6000);
  console.log("RESUME locked", locked > 0, "→ after PIN at", await where(page), "report on screen", await V(page, '[data-testid="report-list"]').count() > 0);
  await browser.close();
}

await ({ back, offline, slow, resume })[scene]();
process.exit(0);
