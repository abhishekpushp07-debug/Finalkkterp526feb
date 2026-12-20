// usage: node scripts/a11y/contrast.mjs [--dark] [--door] [--reports [k/N]]  → /tmp/contrast-[door-|reports-k-]<mode>.json
// --reports (Phase 75 REQ-1160): the 147 report screens of /tmp/p75/screens.json (main + दिखाओ views; shard k of N), each at
// its top (header, chips, Hisse) and one screen lower, plus the facts sheet of the first card or line that opens one.
// --door (Phase 60 pocket 2): signed out: the Welcome sheet (3 tabs), the link-code keypad and the PIN lock screen.
// Contrast re-sweep on snapshot data: every visible text leaf, its colour (alpha-blended) against the background
// actually painted behind it (the most common screen pixel inside its box, read from a screenshot). Gradient-clipped
// text (transparent fill: the wordmark) is skipped. Flags < 4.5:1 (< 3:1 for ≥ 18.66 px bold / 24 px text).
import fs from "node:fs";
import { open } from "./rig.mjs";

const dark = process.argv.includes("--dark");
const door = process.argv.includes("--door");
const rep = process.argv.includes("--reports") ? (process.argv[process.argv.indexOf("--reports") + 1] ?? "0/1").split("/").map(Number) : null;
const tag = (door ? "door-" : rep ? `reports-${rep[0]}-` : "") + (dark ? "dark" : "light");
const { browser, page } = await open({ dark, signIn: !door });
const wait = (ms) => page.waitForTimeout(ms);
const go = async (p, ms = 3000) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p); await wait(ms); };
const SCREENS = [["home", null], ["checking", "/checking"], ["bill", "/bill"], ["payment", "/payment"], ["profile", "/profile"], ["all-reports", "/all-reports"],
  ["report", "/report/register.payments"], ["master-list", "/master/item"], ["master-form", "/master/item/form"], ["book-maker", "/book/make"], ["story", "/story/wallet"], ["banks", "/master/party/banks"],
  // Phase 56 pocket 21: the account screen and the wallet ledger's `above` cells (late tags are on the Checking screen)
  ["account", "/account"], ["audit-trail", "/report/audit-trail"], ["home-naye", "/home"], ["current-status", "/report/current-status"], ["filter-sheet", null], ["checking-2", "/checking"], ["entry-sheet", null], ["wallet-ledger", "/report/wallet-ledger?p=" + encodeURIComponent(JSON.stringify({ wallet: "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70" }))]];

const texts = () => page.evaluate((door) => {
  const onTop = (e) => { const r = e.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.bottom <= 0 || r.top >= innerHeight) return false; const h = document.elementFromPoint(Math.min(r.left + r.width / 2, innerWidth - 1), Math.min(Math.max(r.top + r.height / 2, 1), innerHeight - 1)); return !!h && (e.contains(h) || h.contains(e)); };
  return [...document.querySelectorAll('div[dir="auto"],span[dir="auto"]')].filter((e) => e.innerText.trim() && ![...e.children].some((c) => c.innerText?.trim()) && onTop(e) && !e.closest(door ? '[data-testid^="darshan-photo"]' : '[data-testid^="darshan"],[data-testid^="keypad"]')).map((e) => {
    const cs = getComputedStyle(e); const rg = document.createRange(); rg.selectNodeContents(e); const b = rg.getBoundingClientRect();
    let op = 1; for (let n = e; n; n = n.parentElement) op *= Number(getComputedStyle(n).opacity);
    return { t: e.innerText.slice(0, 28), id: e.closest("[data-testid]")?.getAttribute("data-testid"), color: cs.color, clip: cs.backgroundClip === "text" || cs.webkitBackgroundClip === "text", size: parseFloat(cs.fontSize), weight: Number(cs.fontWeight) || (/(Bold|SemiBold)/.test(cs.fontFamily) ? 700 : 400), op, x: Math.max(0, b.left), y: Math.max(0, b.top), w: b.width, h: b.height };
  });
}, door);

const parse = (c) => { const m = c.match(/[\d.]+/g).map(Number); return { r: m[0], g: m[1], b: m[2], a: m[3] ?? 1 }; };
const lin = (v) => { v /= 255; return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; };
const lum = (c) => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b);
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };

const hold = async () => { await page.getByTestId("darshan-photo-01").waitFor({ state: "visible", timeout: 60000 }); await wait(800); await page.mouse.move(195, 420); await page.mouse.down(); await wait(2300); await page.mouse.up(); await wait(1500); };
const tap = async (id) => { await page.locator(`[data-testid="${id}"]:visible`).first().click(); await wait(1200); };
const DOOR = [["welcome-signin", async () => { await hold(); await page.getByTestId("welcome").waitFor({ state: "visible" }); await wait(800); }], ["welcome-new", () => tap("welcome-tab-new")], ["welcome-join", () => tap("welcome-tab-join")], ["link-code", () => tap("welcome-link-code")],
  ["lock", async () => { await page.evaluate(() => sessionStorage.setItem("sign_in", JSON.stringify({ code: "ST7301", phone: "9111107301" }))); await page.reload(); await hold(); await page.getByTestId("keypad").waitFor({ state: "visible" }); }],
  ["lock-typed", async () => { await tap("keypad-key-4"); await tap("keypad-key-6"); }]];
const REPORTS = rep ? JSON.parse(fs.readFileSync("/tmp/p75/screens.json", "utf8")).filter((_, i) => i % rep[1] === rep[0]).flatMap(([kind, rid, base]) => {
  const open = async () => { await page.keyboard.press("Escape"); await go("/all-reports", 400); await go(`/report/${base ?? rid}`, 3500); if (kind === "view") await tap(`dikhao-chip-${rid}`); await wait(1500); };
  const lower = async () => { await page.evaluate(() => { const l = document.querySelector('[data-testid="report-list"]'); let e = l; while (e && !(e.scrollHeight > e.clientHeight + 10 && getComputedStyle(e).overflowY !== "visible")) e = e.firstElementChild; if (e) e.scrollTop += innerHeight * 0.8; }); await wait(900); };
  const sheet = async () => { const c = page.locator('[data-testid^="row-b-"]:visible, [data-testid*="-tile-"]:visible').first(); if (await c.count()) { await c.click().catch(() => {}); await wait(1500); } };
  return [[`${kind}:${rid}`, open], [`${kind}:${rid}#lower`, lower], [`${kind}:${rid}#sheet`, sheet]];
}) : null;
const out = {};
for (const [name, path] of door ? DOOR : REPORTS ?? SCREENS) {
  if (typeof path === "function") await path(); else if (path) await go(path); else await wait(2500);
  if (name === "filter-sheet") { await page.locator('[data-testid="report-filters"]:visible').first().click(); await wait(2000); }
  if (name === "entry-sheet") { await page.locator('[data-testid="checking-card-0"]:visible').first().click(); await wait(3500); }
  if (name === "checking-2") { await page.keyboard.press("Escape"); await wait(800); }
  if (name === "home-naye") { await page.locator('[data-testid="naye"]').scrollIntoViewIfNeeded(); await wait(1200); }
  const list = await texts();
  // --door: the background is read from a shot with every text hidden (no glyph edges or text shadows in the sample:
  // white 26 px digits on dark glass read their own anti-aliased edges as the "background")
  const hide = door ? await page.addStyleTag({ content: "*{color:transparent!important;-webkit-text-fill-color:transparent!important;text-shadow:none!important}" }) : null;
  if (hide) await wait(150);
  const png = await page.screenshot();
  if (hide) { await hide.evaluate((e) => e.remove()); await wait(100); }
  // the background under each text box: the most common pixel (quantised) inside it, read in the page from the shot
  const bgs = await page.evaluate(async ({ b64, boxes }) => {
    const img = new Image(); img.src = "data:image/png;base64," + b64; await img.decode();
    const cv = document.createElement("canvas"); cv.width = img.width; cv.height = img.height; const cx = cv.getContext("2d"); cx.drawImage(img, 0, 0);
    const k = img.width / innerWidth;
    return boxes.map((b) => {
      // Phase 58: only the part on the screen (outside it getImageData gives transparent black: the 1.33:1 cases);
      // a text more than half outside the screen is scroll content cut by the edge, not read there → skipped
      const x0 = Math.max(0, b.x), y0 = Math.max(0, b.y), x1 = Math.min(innerWidth, b.x + b.w), y1 = Math.min(innerHeight, b.y + b.h);
      if ((x1 - x0) * (y1 - y0) < 0.5 * b.w * b.h) return null;
      const w = Math.max(1, Math.round((x1 - x0) * k)), h = Math.max(1, Math.round((y1 - y0) * k));
      const d = cx.getImageData(Math.round(x0 * k), Math.round(y0 * k), w, h).data;
      const n = new Map();
      // Phase 58: glyph pixels (close to the text's own colour) are not the background (bold / tight boxes made the
      // text colour the "most common pixel": 1.03:1 / 1.33:1 sampler cases)
      const near = (i) => b.fg && Math.abs(d[i] - b.fg[0]) + Math.abs(d[i + 1] - b.fg[1]) + Math.abs(d[i + 2] - b.fg[2]) < 60;
      for (let i = 0; i < d.length; i += 4) { if (near(i)) continue; const key = `${d[i] >> 3},${d[i + 1] >> 3},${d[i + 2] >> 3}`; n.set(key, (n.get(key) ?? 0) + 1); }
      const [top] = [...n.entries()].sort((a, c) => c[1] - a[1])[0] ?? [];
      if (!top) return null;
      const [r, g, bb] = top.split(",").map((v) => (Number(v) << 3) + 4);
      return { r, g, b: bb, a: 1 };
    });
  }, { b64: png.toString("base64"), boxes: list.map(({ x, y, w, h, color }) => ({ x, y, w, h, fg: color.match(/[\d.]+/g).slice(0, 3).map(Number) })) });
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
  const ratios = list.map((t, i) => { if (t.clip || !bgs[i]) return null; const c = parse(t.color); const bg = bgs[i]; const a = c.a * t.op; return { id: t.id, t: t.t, r: ratio({ r: c.r * a + bg.r * (1 - a), g: c.g * a + bg.g * (1 - a), b: c.b * a + bg.b * (1 - a) }, bg) }; }).filter(Boolean);
  const min = ratios.sort((a, b) => a.r - b.r)[0];
  out[name] = { texts: list.length, low, min };
  console.log(name, list.length, low.length, "min", min ? `${min.r.toFixed(2)} ${min.id} "${min.t}"` : "-", JSON.stringify(low.slice(0, 8)).slice(0, 900));
}
fs.writeFileSync(`/tmp/contrast-${tag}.json`, JSON.stringify(out, null, 1));
await browser.close();
