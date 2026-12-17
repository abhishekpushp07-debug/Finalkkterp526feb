// usage: node scripts/a11y/contrast.mjs [--dark]  → /tmp/contrast-<mode>.json
// Contrast re-sweep on snapshot data: every visible text leaf, its colour (alpha-blended) against the background
// actually painted behind it (the most common screen pixel inside its box, read from a screenshot). Gradient-clipped
// text (transparent fill: the wordmark) is skipped. Flags < 4.5:1 (< 3:1 for ≥ 18.66 px bold / 24 px text).
import fs from "node:fs";
import { open } from "./rig.mjs";

const dark = process.argv.includes("--dark");
const tag = dark ? "dark" : "light";
const { browser, page } = await open({ dark });
const wait = (ms) => page.waitForTimeout(ms);
const go = async (p, ms = 3000) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p); await wait(ms); };
const SCREENS = [["home", null], ["checking", "/checking"], ["bill", "/bill"], ["payment", "/payment"], ["profile", "/profile"], ["all-reports", "/all-reports"],
  ["report", "/report/register.payments"], ["master-list", "/master/item"], ["master-form", "/master/item/form"], ["book-maker", "/book/make"], ["story", "/story/wallet"], ["banks", "/master/party/banks"],
  // Phase 56 pocket 21: the account screen and the wallet ledger's `above` cells (late tags are on the Checking screen)
  ["account", "/account"], ["wallet-ledger", "/report/wallet-ledger?p=" + encodeURIComponent(JSON.stringify({ wallet: "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70" }))]];

const texts = () => page.evaluate(() => {
  const onTop = (e) => { const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.bottom <= 0 || r.top >= innerHeight) return false; const h = document.elementFromPoint(Math.min(r.left + r.width / 2, innerWidth - 1), Math.min(Math.max(r.top + r.height / 2, 1), innerHeight - 1)); return !!h && (e.contains(h) || h.contains(e)); };
  return [...document.querySelectorAll('div[dir="auto"],span[dir="auto"]')].filter((e) => e.innerText.trim() && ![...e.children].some((c) => c.innerText?.trim()) && onTop(e) && !e.closest('[data-testid^="darshan"],[data-testid^="keypad"]')).map((e) => {
    const cs = getComputedStyle(e); const rg = document.createRange(); rg.selectNodeContents(e); const b = rg.getBoundingClientRect();
    let op = 1; for (let n = e; n; n = n.parentElement) op *= Number(getComputedStyle(n).opacity);
    return { t: e.innerText.slice(0, 28), id: e.closest("[data-testid]")?.getAttribute("data-testid"), color: cs.color, clip: cs.backgroundClip === "text" || cs.webkitBackgroundClip === "text", size: parseFloat(cs.fontSize), weight: Number(cs.fontWeight) || (/(Bold|SemiBold)/.test(cs.fontFamily) ? 700 : 400), op, x: Math.max(0, b.left), y: Math.max(0, b.top), w: b.width, h: b.height };
  });
});

const parse = (c) => { const m = c.match(/[\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m[3] ?? 1 }; };
const lin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const lum = (c) => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

const out = {};
for (const [name, path] of SCREENS) {
  if (path) await go(path); else await wait(2500);
  const list = await texts();
  const png = await page.screenshot();
  // the background under each text box: the most common pixel (quantised) inside it, read in the page from the shot
  const bgs = await page.evaluate(async ({ b64, boxes }) => {
    const img = new Image(); img.src = "data:image/png;base64," + b64; await img.decode();
    const cv = document.createElement("canvas"); cv.width = img.width; cv.height = img.height; const cx = cv.getContext("2d"); cx.drawImage(img, 0, 0);
    const k = img.width / innerWidth;
    return boxes.map((b) => {
      const w = Math.max(1, Math.round(b.w * k)), h = Math.max(1, Math.round(b.h * k));
      const d = cx.getImageData(Math.round(b.x * k), Math.round(b.y * k), Math.min(w, img.width), Math.min(h, img.height)).data;
      const n = new Map();
      for (let i = 0; i < d.length; i += 4) { const key = `${d[i] >> 3},${d[i + 1] >> 3},${d[i + 2] >> 3}`; n.set(key, (n.get(key) ?? 0) + 1); }
      const [top] = [...n.entries()].sort((a, c) => c[1] - a[1])[0] ?? [];
      if (!top) return null;
      const [r, g, bb] = top.split(",").map((v) => (Number(v) << 3) + 4);
      return { r, g, b: bb, a: 1 };
    });
  }, { b64: png.toString("base64"), boxes: list.map(({ x, y, w, h }) => ({ x, y, w, h })) });
  const low = [];
  list.forEach((t, i) => {
    if (t.clip || !bgs[i]) return;
    const c = parse(t.color); const bg = bgs[i]; const a = c.a * t.op;
    const fg = { r: c.r * a + bg.r * (1 - a), g: c.g * a + bg.g * (1 - a), b: c.b * a + bg.b * (1 - a) };
    const big = t.size >= 24 || (t.size >= 18.66 && t.weight >= 700);
    const need = big ? 3 : 4.5;
    const r = ratio(fg, bg);
    if (r < need) low.push(`${t.id ?? "?"} "${t.t}" ${r.toFixed(2)}:1 (needs ${need}) ${t.color}`);
  });
  out[name] = { texts: list.length, low };
  console.log(name, list.length, low.length, JSON.stringify(low.slice(0, 8)).slice(0, 900));
}
fs.writeFileSync(`/tmp/contrast-${tag}.json`, JSON.stringify(out, null, 1));
await browser.close();
