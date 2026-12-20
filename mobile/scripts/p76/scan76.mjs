// Phase 76 Q-1180…1182 (test-side, snapshot answers, zero writes): every report screen (147) as first drawn —
// hero = the largest figure above the fold, raw ISO dates on screen, tile accents (judged against the website answer by look76.py).
// usage: node scripts/p76/scan76.mjs k/N [--dark] → /tmp/p76/scan-<k>.json
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";

const [k, n] = (process.argv[2] ?? "0/1").split("/").map(Number);
const dark = process.argv.includes("--dark");
const list = JSON.parse(fs.readFileSync(new URL("./screens76.json", import.meta.url), "utf8")).filter((_, i) => i % n === k);
const { browser, page, seen } = await open({ dark });
const wait = (ms) => page.waitForTimeout(ms);
const go = async (p, ms) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p); await wait(ms); };

const look = () => page.evaluate(() => {
  const FIG = /^[-−]?₹?\s?[\d,]+(\.\d+)?(\s?%)?$/;
  const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 1 && r.height > 1 && r.bottom > 0 && r.top < innerHeight; };
  const leaves = [...document.querySelectorAll('[data-testid="report"] div[dir="auto"], [data-testid="report"] span[dir="auto"]')].filter((e) => e.innerText.trim() && ![...e.children].some((c) => c.innerText?.trim() && !(c.tagName === "SPAN" && /^[₹−-]$/.test(c.innerText.trim()))));
  const heroes = [...document.querySelectorAll('[data-testid$="-value"]')].filter((e) => parseFloat(getComputedStyle(e).fontSize) >= 38).map((e) => e.dataset.testid);
  const figs = leaves.filter((e) => FIG.test(e.innerText.trim()) && vis(e)).map((e) => ({ t: e.innerText.trim().slice(0, 24), id: e.closest("[data-testid]")?.dataset.testid ?? "", size: parseFloat(getComputedStyle(e).fontSize), top: Math.round(e.getBoundingClientRect().top) }));
  const iso = [...new Set(leaves.map((e) => e.innerText).join("\n").match(/\b\d{4}-\d{2}-\d{2}\b/g) ?? [])];
  const header = document.querySelector('[data-testid="report-sub"], [data-testid="report-subtitle"]')?.innerText ?? "";
  const accents = [...document.querySelectorAll('[data-testid*="-accent-"]')].map((e) => e.dataset.testid);
  const drawn = [...document.querySelectorAll('[data-testid^="block-b-"][data-testid*="-tile-"]')].map((e) => e.dataset.testid).filter((t) => /-tile-\d+$/.test(t));
  return { figs, iso, header, accents, tiles: drawn.length, drawn, heroes, isoAll: [...new Set(document.body.innerText.match(/\b\d{4}-\d{2}-\d{2}\b/g) ?? [])] };
});

const out = {};
for (const [kind, rid, base] of list) {
  try {
    await page.keyboard.press("Escape");
    await go("/all-reports", 400);
    await go(`/report/${base ?? rid}`, 3200);
    if (kind === "view") { await page.locator(`[data-testid="dikhao-chip-${rid}"]:visible`).first().click(); await wait(2200); }
    const l = await look();
    const top = l.figs.reduce((b, f) => (f.size > (b?.size ?? 0) ? f : b), null);
    out[`${kind}:${rid}`] = { ...l, largest: top, asked: seen.filter((s) => /reports\//.test(s)).slice(-1)[0] ?? null };
  } catch (e) {
    out[`${kind}:${rid}`] = { error: String(e).slice(0, 160) };
  }
}
fs.mkdirSync("/tmp/p76", { recursive: true });
fs.writeFileSync(`/tmp/p76/scan-${k}${dark ? "-dark" : ""}.json`, JSON.stringify(out));
console.log("done", Object.keys(out).length);
await browser.close();
