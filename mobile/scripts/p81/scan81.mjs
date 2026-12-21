// Phase 81 Q-1283 (test-side, snapshot answers): every number on screen must be traceable to a website answer the page got.
// Numbers in answers = every digit run in the answer bodies (+ the 12-hour form of hours, + day-of-month without a zero).
import { open, unlock } from "../a11y/rig.mjs";

const { browser, page } = await open({ dark: process.argv.includes("--dark"), signIn: false });
const known = new Set();
page.on("response", async (r) => {
  if (!r.url().includes("/api/")) return;
  try {
    const t = await r.text();
    for (const m of t.matchAll(/\d[\d.]*/g)) {
      const v = m[0].replace(/\.$/, "");
      known.add(String(Number(v)));
      v.split(".").forEach((p) => known.add(String(Number(p))));
      const h = Number(v);
      if (Number.isInteger(h) && h >= 12 && h <= 23) known.add(String(h - 12 || 12));
    }
  } catch { /* a file / aborted */ }
});
const go = async (p, ms = 4000) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p); await page.waitForTimeout(ms); };
// the app's own fixed words that hold digits (not data): limits, the brand's guide numbers in copy
const FIXED = new Set(["10000", "8", "2"]);
async function scan(name) {
  const texts = await page.evaluate(() => [...document.querySelectorAll("body *")].filter((e) => e.childNodes.length && [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) && e.getBoundingClientRect().width > 0 && getComputedStyle(e).visibility !== "hidden" && Number(getComputedStyle(e).opacity) > 0).map((e) => [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent).join("")));
  const bad = [];
  let n = 0;
  for (const t of texts) for (const m of t.matchAll(/\d+(?:,\d+)*(?:\.\d+)?/g)) {
    n++;
    const v = String(Number(m[0].replace(/,/g, "")));
    if (!known.has(v) && !FIXED.has(v)) bad.push(`${m[0]} in "${t.slice(0, 50)}"`);
  }
  console.log(name, "numbers", n, "not traceable", bad.length, bad.slice(0, 6));
  return bad.length;
}
await unlock(page);
await page.waitForTimeout(3500);
let bad = await scan("home");
await page.evaluate(() => globalThis.__cheer81());
await page.waitForTimeout(500);
bad += await scan("home+cheer");
await go("/all-reports", 2500);
bad += await scan("all-reports");
await go("/checking", 4000);
bad += await scan("checking");
await go("/report/tax-summary", 5000);
bad += await scan("report");
console.log("TOTAL not traceable", bad);
await browser.close();
process.exit(0);
