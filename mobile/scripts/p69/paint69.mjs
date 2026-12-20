// Phase 69 Q-1043 / JRN-1042 / JRN-1043 (test-side, snapshot answers, read-only).
// (1) First paint: 20 opens from All Reports on a slow network (every report answer held 1.5 s): ms from the tap to the
//     first frame that shows the skeleton (or the report). Must ≤ 200 (plan 100).
// (2) Failure: a report answer forced to 500 (every try): the website line or "Thodi der baad dobara kholiye", the
//     "Dobara kholiye" button, the Filters pill kept; after the website is back, "Dobara kholiye" reads it again.
// usage: node scripts/p69/paint69.mjs → /tmp/paint69.json
import fs from "node:fs";
import { chromium, expect, open, V } from "../checking/rig55.mjs";

const { EXE } = await import("../offline-checks/run.mjs");
let fail = false;
const prep = (page) => page.route(/\/owner-app\/v1\/reports\//, async (r) => {
  if (fail) return r.fulfill({ status: 500, headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" }, body: "" });
  await new Promise((ok) => setTimeout(ok, 1500));
  return r.fallback();
});
const nav = (page, p) => page.evaluate((x) => { history.pushState({}, "", x); dispatchEvent(new PopStateEvent("popstate")); }, p);
const browser = await chromium.launch({ executablePath: EXE });
const s = await open({ browser, prep });
const p = s.page;
const out = { opens: [] };
await nav(p, "/all-reports");
await expect(p.locator('[data-testid^="all-reports-line-"]').first()).toBeVisible({ timeout: 30000 });
const keys = (await p.locator('[data-testid^="all-reports-line-"]').evaluateAll((es) => es.map((e) => e.dataset.testid))).slice(0, 20);
for (const k of keys) {
  await nav(p, "/all-reports");
  const line = p.locator(`[data-testid="${k}"]`).first();
  await line.scrollIntoViewIfNeeded();
  await p.waitForTimeout(300);
  const ms = await line.evaluate((el) => new Promise((done) => {
    const t0 = performance.now();
    const seen = () => [...document.querySelectorAll('[data-testid="report-skeleton"],[data-testid="report-list"],[data-testid="required-gate"],[data-testid="either-gate"]')].some((e) => e.checkVisibility());
    const look = () => (seen() ? done(Math.round(performance.now() - t0)) : performance.now() - t0 > 3000 ? done(9999) : requestAnimationFrame(look));
    el.click();
    requestAnimationFrame(look);
  }));
  out.opens.push([k.replace("all-reports-line-", ""), ms]);
  await p.waitForTimeout(400);
}
const ms = out.opens.map((x) => x[1]).sort((a, b) => a - b);
out.median = ms[Math.floor(ms.length / 2)];
out.worst = ms[ms.length - 1];
console.log(`first paint: ${ms.length} opens · median ${out.median} ms · worst ${out.worst} ms`, JSON.stringify(out.opens));
// (2) failure
fail = true;
await nav(p, "/all-reports"); await p.waitForTimeout(300);
await nav(p, "/report/register.payments");
const err = V(p, "report-error");
await expect(err).toBeVisible({ timeout: 30000 });
out.fail = { line: await V(p, "report-error-line").innerText(), button: await V(p, "report-error-try-again").innerText(), filters: await V(p, "report-filters").count() };
await p.screenshot({ path: "/app/mobile/reports-check/audit69/failure.png" });
fail = false;
await V(p, "report-error-try-again").click();
await expect(p.locator('[data-testid^="block-b-"]').first()).toBeVisible({ timeout: 30000 });
out.fail.recovered = true;
console.log("failure:", JSON.stringify(out.fail));
await browser.close();
fs.writeFileSync("/tmp/paint69.json", JSON.stringify(out, null, 1));
