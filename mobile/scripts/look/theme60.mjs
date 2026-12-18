// Phase 60 pocket 3: the Light ↔ Dark crossfade sampled every 30 ms (snapshot answers). For every sample: each figure
// on screen (a text leaf with a digit) must read exactly as before the switch (never an in-between value), and every
// text leaf must stay readable: its contrast at that instant, with the fading pane of the old ground composited over
// text and background alike (pane opacity read in the page), must stay ≥ 4.5:1 (≥ 3:1 for large text).
// usage: node scripts/look/theme60.mjs → /tmp/theme60.json + look/v6/theme60-*.png
import fs from "node:fs";
import { chromium, expect, open, V } from "../checking/rig55.mjs";

const { EXE } = await import("../offline-checks/run.mjs");
const browser = await chromium.launch({ executablePath: EXE });
const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, path);
const parse = (c) => { const m = c.match(/[\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m[3] ?? 1 }; };
const lin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const lum = (c) => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
const mix = (top, o, under) => ({ r: top.r * o + under.r * (1 - o), g: top.g * o + under.g * (1 - o), b: top.b * o + under.b * (1 - o) });

// text leaves, their colour and the painted background under them (from a shot with the text hidden)
async function leaves(p) {
  const list = await p.evaluate(() => [...document.querySelectorAll('div[dir="auto"],span[dir="auto"]')].filter((e) => {
    if (!e.innerText.trim() || [...e.children].some((c) => c.innerText?.trim())) return false;
    const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.bottom <= 0 || r.top >= innerHeight) return false;
    const h = document.elementFromPoint(Math.min(r.left + r.width / 2, innerWidth - 1), Math.min(Math.max(r.top + r.height / 2, 1), innerHeight - 1));
    return !!h && (e.contains(h) || h.contains(e));
  }).map((e) => { const cs = getComputedStyle(e); const r = e.getBoundingClientRect(); let op = 1; for (let n = e; n; n = n.parentElement) op *= Number(getComputedStyle(n).opacity);
    return { t: e.innerText.slice(0, 28), color: cs.color, clip: cs.backgroundClip === "text" || cs.webkitBackgroundClip === "text", size: parseFloat(cs.fontSize), weight: Number(cs.fontWeight) || 400, op, x: r.left, y: r.top, w: r.width, h: r.height }; }));
  const hide = await p.addStyleTag({ content: "*{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important}" });
  await p.waitForTimeout(150);
  const png = await p.screenshot();
  await hide.evaluate((e) => e.remove());
  const bgs = await p.evaluate(async ({ b64, boxes }) => {
    const img = new Image(); img.src = "data:image/png;base64," + b64; await img.decode();
    const cv = document.createElement("canvas"); cv.width = img.width; cv.height = img.height; const cx = cv.getContext("2d"); cx.drawImage(img, 0, 0);
    return boxes.map((b) => {
      const x0 = Math.max(0, b.x), y0 = Math.max(0, b.y), x1 = Math.min(innerWidth, b.x + b.w), y1 = Math.min(innerHeight, b.y + b.h);
      if ((x1 - x0) * (y1 - y0) < 0.5 * b.w * b.h) return null;
      const d = cx.getImageData(Math.round(x0), Math.round(y0), Math.max(1, Math.round(x1 - x0)), Math.max(1, Math.round(y1 - y0))).data;
      const n = new Map();
      for (let i = 0; i < d.length; i += 4) { const k = `${d[i] >> 3},${d[i + 1] >> 3},${d[i + 2] >> 3}`; n.set(k, (n.get(k) ?? 0) + 1); }
      const [top] = [...n.entries()].sort((a, c) => c[1] - a[1])[0];
      const [r, g, bb] = top.split(",").map((v) => (Number(v) << 3) + 4);
      return { r, g, b: bb };
    });
  }, { b64: png.toString("base64"), boxes: list });
  return list.map((t, i) => ({ ...t, bg: bgs[i] })).filter((t) => !t.clip && t.bg);
}

async function run(name, p, flip) {
  // figures before the switch
  const figs = () => p.evaluate(() => [...document.querySelectorAll('div[dir="auto"],span[dir="auto"]')].filter((e) => /\d/.test(e.innerText) && ![...e.children].some((c) => c.innerText?.trim()) && e.getBoundingClientRect().width > 0).map((e) => e.innerText));
  const before = await figs();
  // in-page sampler every 30 ms: the fading pane's opacity and colour, and every figure on screen
  await p.evaluate(() => {
    window.__s = []; const t0 = performance.now();
    const pane = () => document.querySelector('[data-testid="theme-fade"]');
    window.__iv = setInterval(() => {
      const e = pane(); const cs = e && getComputedStyle(e);
      window.__s.push({ t: Math.round(performance.now() - t0), o: e ? Number(cs.opacity) : 0, pane: e ? cs.backgroundColor : null,
        figs: [...document.querySelectorAll('div[dir="auto"],span[dir="auto"]')].filter((x) => /\d/.test(x.innerText) && ![...x.children].some((c) => c.innerText?.trim()) && x.getBoundingClientRect().width > 0).map((x) => x.innerText) });
    }, 30);
  });
  await flip();
  // a few real frames for the eye (a shot takes ~40 ms, so these are not every 30 ms)
  for (let i = 0; i < 6; i++) await p.screenshot({ path: `/app/mobile/look/v6/theme60-${name}-${i}.png` });
  await p.waitForTimeout(500);
  const samples = await p.evaluate(() => { clearInterval(window.__iv); return window.__s; });
  const after = await figs();
  const allowed = new Set([...before, ...after]);
  const odd = samples.flatMap((s) => s.figs.filter((f) => !allowed.has(f)).map((f) => `${s.t}ms "${f}"`));
  // readability: the new theme's texts under the pane at each sampled opacity
  const texts = await leaves(p);
  let worst = { r: 99, need: 4.5 };
  // with no pane on screen a sample is the new theme as drawn (o = 0)
  for (const s of [...samples.filter((x) => x.pane && x.o > 0), { t: "settled", o: 0, pane: "rgb(0,0,0)" }]) {
    const pane = parse(s.pane);
    for (const t of texts) {
      const c = parse(t.color); const a = c.a * t.op;
      const fg = mix(c, a, t.bg);
      const r = ratio(mix(pane, s.o, fg), mix(pane, s.o, t.bg));
      const need = t.size >= 24 || (t.size >= 18.66 && t.weight >= 700) ? 3 : 4.5;
      if (r / need < worst.r / worst.need) worst = { r, need, t: t.t, at: s.t, o: s.o };
    }
  }
  // the highest pane opacity at which every text still meets its bar (what the fade may start at)
  let oMax = 1;
  const paneC = samples.find((x) => x.pane)?.pane;
  if (paneC) for (const t of texts) {
    const c = parse(t.color); const fg = mix(c, c.a * t.op, t.bg); const need = t.size >= 24 || (t.size >= 18.66 && t.weight >= 700) ? 3 : 4.5;
    for (let o = 0; o <= 1.0001; o += 0.01) if (ratio(mix(parse(paneC), o, fg), mix(parse(paneC), o, t.bg)) < need) { oMax = Math.min(oMax, Math.max(0, o - 0.01)); break; }
  }
  const panes = samples.filter((s) => s.o > 0).map((s) => `${s.t}:${s.o.toFixed(2)}`);
  return { oMax: Number(oMax.toFixed(2)), samples: samples.length, paneFrames: panes, figures: before.length, odd, worst: { ...worst, r: Number(worst.r.toFixed(2)) } };
}

const out = {};
for (const dark of [false, true]) {
  const s = await open({ browser, dark });
  const p = s.page;
  const to = dark ? "light" : "dark";
  // Home: the system switches (figures on screen)
  await p.waitForTimeout(1500);
  out[`home-system-to-${to}`] = await run(`home-to-${to}`, p, () => p.emulateMedia({ colorScheme: to }));
  await p.emulateMedia({ colorScheme: dark ? "dark" : "light" }); await p.waitForTimeout(800);
  // a report full of figures
  await nav(p, "/report/register.payments");
  await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 30000 }); await p.waitForTimeout(1200);
  out[`report-system-to-${to}`] = await run(`report-to-${to}`, p, () => p.emulateMedia({ colorScheme: to }));
  await p.emulateMedia({ colorScheme: dark ? "dark" : "light" }); await p.waitForTimeout(800);
  // Settings: the switch itself
  await nav(p, "/profile"); await expect(V(p, "settings-theme-switch")).toBeVisible({ timeout: 20000 }); await p.waitForTimeout(1200);
  out[`settings-switch-to-${to}`] = await run(`settings-to-${to}`, p, () => V(p, "settings-theme-switch").click());
  await V(p, "settings-theme-switch").click(); await p.waitForTimeout(800);
  await s.close();
}
fs.writeFileSync("/tmp/theme60.json", JSON.stringify(out, null, 1));
for (const [k, v] of Object.entries(out)) console.log(k, `oMax ${v.oMax} · samples ${v.samples} · pane ${v.paneFrames.join(" ")} · figures ${v.figures} · in-between ${v.odd.length} · worst ${v.worst.r}:1 (needs ${v.worst.need}) "${v.worst.t}" at ${v.worst.at} (pane ${v.worst.o})`);
await browser.close();
