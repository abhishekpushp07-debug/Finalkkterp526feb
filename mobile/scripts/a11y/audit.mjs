// usage: node scripts/a11y/audit.mjs [--dark] [--scale=2] [--w=390 --h=844] [--shots=dir] [--only=a,b]  → /tmp/a11y-<mode>.json
// Walks the screens on snapshot data. Per screen: interactive elements with no accessible name / no role, tabs and
// switches without a selected / checked state, boxes under 44×44 (visual box: hitSlop is native-only, see A11Y.md),
// clipped text (cut without an ellipsis) and overlapping text. Darshan and its keypad are excluded (secret door).
import fs from "node:fs";
import { open } from "./rig.mjs";

const arg = (k, d) => (process.argv.find((a) => a.startsWith(`--${k}=`))?.split("=")[1] ?? d);
const dark = process.argv.includes("--dark");
const scale = Number(arg("scale", 1));
const shots = arg("shots", "");
const only = arg("only", "").split(",").filter(Boolean);
const vw = Number(arg("w", 390));
const vh = Number(arg("h", 844));
const tag = `${dark ? "dark" : "light"}-${scale}-${vw}x${vh}`;

const { browser, page } = await open({ dark, scale, viewport: { width: vw, height: vh } });
const wait = (ms) => page.waitForTimeout(ms);
const click = async (id, ms = 1800) => { await page.getByTestId(id).first().click({ force: true }); await wait(ms); };
const back = async () => { await page.goBack(); await wait(1500); };
const esc = async () => { await page.keyboard.press("Escape"); await wait(700); };
const firstId = (re) => page.evaluate((src) => [...document.querySelectorAll("[data-testid]")].map((e) => e.getAttribute("data-testid")).find((t) => new RegExp(src).test(t)), re.source);

const scan = () => page.evaluate(() => {
  const SECRET = /^(darshan|keypad)/;
  const onTop = (e) => {
    const r = e.getBoundingClientRect();
    if (r.width < 1 || r.height < 1 || r.bottom <= 0 || r.top >= innerHeight || r.right <= 0 || r.left >= innerWidth) return false;
    const x = Math.min(Math.max(r.left + r.width / 2, 1), innerWidth - 1);
    const y = Math.min(Math.max(r.top + r.height / 2, 1), innerHeight - 1);
    const hit = document.elementFromPoint(x, y);
    return !!hit && (e.contains(hit) || hit.contains(e));
  };
  const secret = (e) => !!e.closest('[data-testid^="darshan"],[data-testid^="keypad"]');
  const name = (e) => (e.getAttribute("aria-label") || e.innerText || e.getAttribute("placeholder") || e.getAttribute("title") || "").trim().replace(/\s+/g, " ");
  const sel = '[role="button"],[role="link"],[role="tab"],[role="switch"],[role="checkbox"],[role="radio"],[role="slider"],button,a[href],input,textarea,[tabindex="0"]';
  const els = [...document.querySelectorAll(sel)].filter((e) => onTop(e) && !secret(e));
  const items = els.map((e) => { const r = e.getBoundingClientRect(); return { id: e.getAttribute("data-testid") ?? e.tagName.toLowerCase(), role: e.getAttribute("role") || e.tagName.toLowerCase(), name: name(e).slice(0, 50), w: Math.round(r.width), h: Math.round(r.height), sel: e.getAttribute("aria-selected"), chk: e.getAttribute("aria-checked"), dis: e.getAttribute("aria-disabled") }; });
  // text: clipped (content wider/taller than its box, no ellipsis/line clamp) and overlapping leaf texts
  const texts = [...document.querySelectorAll('div[dir="auto"],span[dir="auto"]')].filter((e) => e.innerText.trim() && onTop(e) && !secret(e) && ![...e.children].some((c) => c.innerText?.trim()));
  const clipped = texts.filter((e) => {
    const cs = getComputedStyle(e);
    const clamp = cs.webkitLineClamp !== "none" && cs.webkitLineClamp !== "" || cs.textOverflow === "ellipsis";
    return !clamp && (e.scrollWidth > e.clientWidth + 2 || e.scrollHeight > e.clientHeight + 2) && cs.overflow !== "visible";
  }).map((e) => `${e.closest("[data-testid]")?.getAttribute("data-testid")}: ${e.innerText.slice(0, 30)}`);
  const boxes = texts.map((e) => {
    // the text's own glyph box (a Range), not the element's box
    const rg = document.createRange(); rg.selectNodeContents(e); const g = rg.getBoundingClientRect();
    // Phase 58: a text that clips itself (line clamp / overflow hidden) only shows inside its own box
    const cs = getComputedStyle(e);
    if (cs.overflow === "visible") return { e, b: g };
    const o = e.getBoundingClientRect();
    const b = { left: Math.max(g.left, o.left), right: Math.min(g.right, o.right), top: Math.max(g.top, o.top), bottom: Math.min(g.bottom, o.bottom) };
    b.width = Math.max(0, b.right - b.left);
    return { e, b };
  }).filter((t) => t.b.width > 0);
  const overlap = [];
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) {
    const a = boxes[i].b, c = boxes[j].b;
    const ix = Math.min(a.right, c.right) - Math.max(a.left, c.left), iy = Math.min(a.bottom, c.bottom) - Math.max(a.top, c.top);
    if (ix > 3 && iy > 3) overlap.push(`${boxes[i].e.innerText.slice(0, 20)} × ${boxes[j].e.innerText.slice(0, 20)}`);
  }
  const live = [...document.querySelectorAll("[aria-live],[role=alert],[role=status]")].filter(onTop).map((e) => `${e.getAttribute("data-testid")}:${e.getAttribute("aria-live") ?? e.getAttribute("role")}`);
  return { items, clipped, overlap: overlap.slice(0, 12), overlapCount: overlap.length, live };
});

const go = async (p, ms = 2500) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p); await wait(ms); };
// Screens are reached in-app (history + popstate): a reload would lock the door again.
const STEPS = [
  ["home", async () => wait(1500)],
  ["plus", async () => click("tab-plus")],
  ["master-list", async () => { await esc(); await go("/master/item"); }],
  ["master-form", async () => go("/master/item/form")],
  ["checking", async () => go("/checking")],
  ["checking-entry", async () => { const id = await firstId(/^checking-card-[0-9a-f-]+$|^card-[0-9a-f-]+$|^checking-row-/); console.log("card", id); if (id) await click(id, 3500); }],
  ["bill", async () => { await esc(); await go("/bill"); }],
  ["payment", async () => go("/payment")],
  ["profile", async () => go("/profile")],
  ["all-reports", async () => go("/all-reports")],
  ["report", async () => go("/report/register.payments", 3500)],
  ["filters", async () => click("report-filters", 2000)],
  ["book-maker", async () => { await esc(); await go("/book/make", 3000); }],
  // Phase 58: the long report (title-bar Files pill, about line), a tiles report and the account screen
  ["report-long", async () => { await go("/home", 800); await go("/report/audit-trail", 4000); }],
  ["files-sheet", async () => { await page.locator('[data-testid="report-files-pill"]:visible').first().click(); await wait(2000); }],
  ["tiles", async () => { await esc(); await go("/home", 800); await go("/report/current-status", 4000); }],
  ["account", async () => go("/account", 3000)],
  ["story", async () => go("/story/wallet", 3000)],
  ["home-again", async () => go("/home")],
];

const out = {};
for (const [name, go] of STEPS) {
  if (only.length && !only.includes(name)) { try { await go(); } catch {} continue; }
  try {
    await go();
    const r = await scan();
    out[name] = {
      count: r.items.length,
      noName: r.items.filter((e) => !e.name).map((e) => e.id),
      noRole: r.items.filter((e) => e.role === "div").map((e) => e.id),
      small: r.items.filter((e) => e.w < 44 || e.h < 44).map((e) => `${e.id} ${e.w}×${e.h}`),
      noState: r.items.filter((e) => (e.role === "tab" && e.sel === null) || (e.role === "switch" && e.chk === null)).map((e) => e.id),
      clipped: r.clipped, overlapCount: r.overlapCount, overlap: r.overlap, live: r.live,
    };
    if (shots) { fs.mkdirSync(shots, { recursive: true }); await page.screenshot({ path: `${shots}/${tag}-${name}.png` }); }
  } catch (e) {
    out[name] = { error: String(e.message).split("\n")[0].slice(0, 200) };
  }
  console.log(name, JSON.stringify(out[name]).slice(0, 1200));
}
fs.writeFileSync(`/tmp/a11y-${tag}.json`, JSON.stringify(out, null, 1));
await browser.close();
