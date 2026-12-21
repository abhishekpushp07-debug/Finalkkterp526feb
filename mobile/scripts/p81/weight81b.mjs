// F-81b (test-side, snapshot answers): lens labels — chosen 700 / others 500, light + dark, and no chip moves on choosing.
import { open } from "../a11y/rig.mjs";
const go = async (page, p, ms = 4500) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p); await page.waitForTimeout(ms); };
const look = (page, pre) => page.evaluate((pre) => [...document.querySelectorAll(`[data-testid^="${pre}"][aria-selected]`)].filter((e) => e.getBoundingClientRect().width > 0 && !/-count$/.test(e.dataset.testid)).map((e) => {
  const t = [...e.querySelectorAll("div,span")].find((x) => x.childNodes[0]?.nodeType === 3 && x.textContent.trim()); const st = t ? getComputedStyle(t) : {};
  const r = e.getBoundingClientRect(); return { id: e.dataset.testid, sel: e.getAttribute("aria-selected"), w: st.fontWeight, syn: st.fontSynthesis, x: Math.round(r.x), wd: Math.round(r.width) };
}), pre);
let bad = 0;
const judge = (name, a) => { const off = a.filter((c) => (c.sel === "true") !== (c.w === "700") || (c.sel !== "true" && c.w !== "500")); bad += off.length; console.log(name, a.length, "chips, wrong weight", off.length, off.slice(0, 2).map((c) => `${c.id}:${c.sel}:${c.w}`)); };
for (const dark of [false, true]) {
  const { browser, page } = await open({ dark });
  const T = dark ? "dark" : "light";
  await page.waitForTimeout(3000);
  await go(page, "/report/expense.summary");
  const a = await look(page, "dikhao-chip-"); judge(`${T} dikhao`, a);
  const other = a.find((c) => c.sel !== "true");
  await page.locator(`[data-testid="${other.id}"]:visible`).click(); await page.waitForTimeout(2500);
  const b = await look(page, "dikhao-chip-"); judge(`${T} dikhao after tap`, b);
  const moved = a.filter((c) => { const n = b.find((x) => x.id === c.id); return n && (Math.abs(n.x - c.x) > 0 || Math.abs(n.wd - c.wd) > 0); });
  bad += moved.length; console.log(T, "chips moved on choosing", moved.length, moved.slice(0, 3).map((c) => { const n = b.find((x) => x.id === c.id); return `${c.id} x ${c.x}→${n.x} w ${c.wd}→${n.wd}`; }));
  await page.screenshot({ path: `/app/mobile/reports-check/f81b/dikhao-${T}.jpg`, type: "jpeg", quality: 65, clip: { x: 0, y: 60, width: 390, height: 140 } });
  await go(page, "/checking", 4000);
  judge(`${T} checking-view`, await look(page, "checking-view-")); judge(`${T} checking-type`, await look(page, "checking-type-"));
  await browser.close();
}
console.log("TOTAL problems", bad); process.exit(0);
