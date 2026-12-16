// Phase 33 pockets 12–14 (test-side): 50 open/back cycles (memory), Bank Book paging to the snapshot's end, and the
// Universal Report book maker (chapters + page estimate). Snapshot answers only. usage: [CPU=4] node scripts/speed/flows.mjs
import { createRequire } from "node:module";
const { open, toHome, mem, base, bankBook, apiWait } = await import("./measure.mjs");
const { expect } = createRequire("/usr/lib/node_modules/")("@playwright/test");

const CYCLES = Number(process.env.CYCLES ?? 50);
const url = await base();
const s = await open(url);
const p = s.page;
const out = {};
await toHome(p);
await expect(p.getByTestId("home")).toBeVisible();
await p.waitForTimeout(1000);

// 12. Open a report and come back, 50 times (three different Home targets in turn)
const targets = ["grid-current-status", "other-book-bank-book", "books-open"];
const heap = [await mem(s.cdp)];
const t0 = Date.now();
for (let i = 0; i < CYCLES; i++) {
  const id = targets[i % targets.length];
  await p.getByTestId(id).click();
  await expect(p.getByTestId("home")).toBeHidden({ timeout: 20000 }).catch(() => {});
  await p.waitForTimeout(700);
  await p.goBack();
  await expect(p.getByTestId("home")).toBeVisible({ timeout: 20000 });
  await p.waitForTimeout(300);
  if ((i + 1) % 10 === 0) heap.push(await mem(s.cdp));
}
out.cycles = { n: CYCLES, seconds: Math.round((Date.now() - t0) / 1000), heap };

// 14. Universal Report book maker: tap → chapters listed → page estimate shown
await p.getByTestId("books-open").click();
const tTap = await p.evaluate(() => window.__tap.t);
const tChapters = await p.evaluate(() => window.__when(`__vis('[data-testid="book-chapters-count"]')`));
const tEstimate = await p.evaluate(() => Promise.race([window.__when(`__vis('[data-testid="book-estimate-pages"]') || __vis('[data-testid="book-estimate-error"]')`), new Promise((ok) => setTimeout(() => ok(-1), 20000))]));
await p.waitForTimeout(1500);
const estimateAsks = await p.evaluate((t) => performance.getEntriesByType("resource").filter((e) => e.name.includes("universal/estimate") && e.startTime >= t - 1).length, tTap);
out.universal = { estimateAsks, toChapters: Math.round(tChapters - tTap), toEstimate: tEstimate < 0 ? "none in 20 s" : Math.round(tEstimate - tTap), answerWait: await apiWait(p, tTap, tEstimate < 0 ? tChapters : tEstimate), estimate: await p.locator('[data-testid="book-estimate-pages"]:visible').innerText().catch(() => null), estimateError: await p.locator('[data-testid="book-estimate-error"]:visible').innerText().catch(() => null) };
await p.goBack();
await expect(p.getByTestId("home")).toBeVisible();
await p.waitForTimeout(500);

// 13. Bank Book (S4T19358, 2,270 entries; the snapshot holds 600): one scroll to the end; the list then pages by
// itself while the end stays in reach. Per page: the answer wait, and the app's gap (answer in → next ask out), which is
// drawing 100 more rows plus the end-reached check.
out.bankBookFirstRow = await bankBook(p);
await p.waitForTimeout(600);
out.paging = await p.evaluate(async () => {
  const lists = [...document.querySelectorAll('[data-testid="report-list"]')].filter((e) => e.getBoundingClientRect().width > 0);
  const list = lists[lists.length - 1];
  const sc = [list, ...list.querySelectorAll("div")].find((e) => e.scrollHeight > e.clientHeight + 10 && /auto|scroll/.test(getComputedStyle(e).overflowY));
  const t = performance.now();
  for (let k = 0; k < 6; k++) { sc.scrollTop = sc.scrollHeight; await new Promise((r) => setTimeout(r, 700)); }
  const e = performance.getEntriesByType("resource").filter((x) => x.name.includes("bank-book") && x.name.includes("offset=") && x.startTime >= t - 1).sort((a, b) => a.startTime - b.startTime);
  const pages = e.map((x, i) => ({ offset: decodeURIComponent(x.name).match(/offset=(\d+)/)?.[1], answerMs: Math.round(x.responseEnd - x.startTime), appGapMs: e[i + 1] ? Math.round(e[i + 1].startTime - x.responseEnd) : null }));
  return { pages, rowsInDom: document.querySelectorAll('[data-testid^="row-"]').length, showMore: !!document.querySelector('[data-testid$="-foot-show-more"]'), error: !!document.querySelector('[data-testid="report-error"]') };
});
out.memEnd = await mem(s.cdp);
out.escaped = s.escaped.length;
console.log(JSON.stringify(out));
await s.browser.close();
process.exit(0);
