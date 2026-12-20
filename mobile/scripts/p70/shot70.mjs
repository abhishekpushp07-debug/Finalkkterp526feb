// Phase 70 pictures + presentation probe (test-side, snapshot answers, read-only), every Finance screen light + dark at 360×740.
// Probe per screen: hero figures cut (text wider than its box), anything past the right edge, a title that does not fit.
// usage: python3 scripts/p70/list70.py && node scripts/p70/shot70.mjs (Phase 71+: LIST=… DIR=… SHOTS=…) → reports-check/review70/<name>.<light|dark>.png, /tmp/p70/shots.json
import fs from "node:fs";
import { chromium, expect, open } from "../checking/rig55.mjs";

const { EXE } = await import("../offline-checks/run.mjs");
const list = JSON.parse(fs.readFileSync(process.env.LIST ?? "/tmp/p70/screens.json", "utf8"));
const only = process.env.ONLY ? process.env.ONLY.split(",") : null;
const dir = process.env.DIR ?? "/app/mobile/reports-check/review70";
fs.mkdirSync(dir, { recursive: true });
const nav = (page, x) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, x);
const PROBE = () => {
  const vis = (e) => e.checkVisibility() && e.getBoundingClientRect().height > 0;
  const els = [...document.querySelectorAll("[data-testid]")].filter(vis);
  const cut = els.filter((e) => /-(amount|value)$/.test(e.dataset.testid) && e.scrollWidth > e.clientWidth + 1).map((e) => `${e.dataset.testid} "${e.innerText}"`);
  const past = els.filter((e) => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 && !e.closest('[data-testid$="-grid"],[data-testid^="grid-"],[data-testid^="dikhao-"],[data-testid^="report-hisse"],[data-testid="report-chips"]'); }).map((e) => e.dataset.testid);
  const t = document.querySelector('[data-testid="report-title"]');
  const sub = document.querySelector('[data-testid="report-sub"]');
  const label3 = els.filter((e) => /-tile-\d+$/.test(e.dataset.testid)).filter((e) => { const l = e.querySelector("div[dir], div"); const txt = [...e.querySelectorAll("div")].find((d) => d.children.length === 0 && d.innerText.trim()); return txt && txt.getBoundingClientRect().height > 36; }).length;
  const stacked = els.filter((e) => /-item-\d+$/.test(e.dataset.testid) && getComputedStyle(e).flexDirection === "column").length;
  const fix = { titleTwo: !!t && getComputedStyle(t).fontSize === "16px", subFit: !!sub && parseFloat(getComputedStyle(sub).fontSize) < 10.9, label3, stacked, countAlone: !!document.querySelector('[data-testid="report-open-count"]') && !document.querySelector('[data-testid="report-about"]') };
  return { cut, past: [...new Set(past)].slice(0, 6), titleCut: !!t && t.scrollWidth > t.clientWidth + 1, fix };
};
const browser = await chromium.launch({ executablePath: EXE });
const out = {};
for (const theme of ["light", "dark"]) {
  const s = await open({ browser, dark: theme === "dark", viewport: { width: 360, height: 740 } });
  for (const x of list) {
    if (only && !only.includes(x.name)) continue;
    const r = (out[x.name] ??= {});
    try {
      await nav(s.page, "/all-reports"); await s.page.waitForTimeout(300);
      await nav(s.page, x.path);
      if (x.chip) { await s.page.locator(`[data-testid="dikhao-chip-${x.chip}"]:visible`).first().click({ timeout: 20000 }); }
      await expect(s.page.locator('[data-testid="report-list"]:visible,[data-testid="required-gate"]:visible,[data-testid="either-gate"]:visible').first()).toBeVisible({ timeout: 30000 });
      await s.page.waitForTimeout(1800);
      await s.page.screenshot({ path: `${dir}/${x.name}.${theme}.png` });
      const top = await s.page.evaluate(PROBE);
      await s.page.mouse.move(180, 500); await s.page.mouse.wheel(0, 1400); await s.page.waitForTimeout(700);
      const low = await s.page.evaluate(PROBE);
      r[theme] = { cut: [...new Set([...top.cut, ...low.cut])], past: [...new Set([...top.past, ...low.past])], titleCut: top.titleCut, fix: { ...top.fix, label3: Math.max(top.fix.label3, low.fix.label3), stacked: Math.max(top.fix.stacked, low.fix.stacked) } };
    } catch (e) { r[theme] = { error: String(e.message ?? e).slice(0, 160) }; }
    console.log(theme, x.name, JSON.stringify(r[theme]));
  }
  await s.close();
}
await browser.close();
fs.writeFileSync(process.env.SHOTS ?? "/tmp/p70/shots.json", JSON.stringify(out, null, 1));
