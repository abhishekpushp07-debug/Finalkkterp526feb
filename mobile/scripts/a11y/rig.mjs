// Test-side rig for the Phase 32/33 audits: the offline suite's snapshot answers (never the website), signed in as the
// ST7301 Owner through the Darshan door, like the saved checks do.
import fs from "node:fs";
import { createRequire } from "node:module";

process.env.RIG_ONLY = "1";
const { install, EXE } = await import("../offline-checks/run.mjs");
const require = createRequire("/usr/lib/node_modules/");
export const { chromium, expect } = require("@playwright/test");
export const URL0 = JSON.parse(fs.readFileSync("/app/.emergent/scripts/checks/p28-elastic-pull.meta.json", "utf8")).url;

export async function open({ dark = false, scale = 1, viewport = { width: 390, height: 844 }, cpu = 1, signIn = true, reduce = false } = {}) {
  const browser = await chromium.launch({ executablePath: EXE });
  const context = await browser.newContext({ viewport, baseURL: URL0, colorScheme: dark ? "dark" : "light", reducedMotion: reduce ? "reduce" : "no-preference" });
  const seen = [];
  const who = { persona: "owner", company: "ST7301" };
  await install(context, seen, who);
  const page = await context.newPage();
  page.setDefaultTimeout(30000);
  if (cpu > 1) {
    const cdp = await context.newCDPSession(page);
    await cdp.send("Emulation.setCPUThrottlingRate", { rate: cpu });
  }
  // Font scale on web: the root font size (RN-web sizes are px, so the scale is applied as a CSS zoom on text only)
  // RN-web ignores the OS font scale, so it is simulated like Android does it: every text's font size and line height
  // multiplied by the scale (inline px styles, re-applied as React re-renders).
  if (scale !== 1) await context.addInitScript((z) => {
    const fix = (e) => {
      const st = e.style;
      if (!st || !st.fontSize || !st.fontSize.endsWith("px")) return;
      const key = st.fontSize + "|" + st.lineHeight;
      if (e.__fsDone === key) return;
      const fs = parseFloat(st.fontSize) * z;
      st.fontSize = fs + "px";
      if (st.lineHeight.endsWith("px")) st.lineHeight = parseFloat(st.lineHeight) * z + "px";
      e.__fsDone = st.fontSize + "|" + st.lineHeight;
    };
    const all = (root) => { if (root.nodeType === 1) { fix(root); root.querySelectorAll("[style]").forEach(fix); } };
    new MutationObserver((ms) => ms.forEach((m) => (m.type === "attributes" ? fix(m.target) : m.addedNodes.forEach(all)))).observe(document, { subtree: true, childList: true, attributes: true, attributeFilter: ["style"] });
    // RN-web's atomic classes (r-fontSize-…, r-lineHeight-…): the rules themselves are scaled once each
    const done = new WeakSet();
    const rules = () => {
      for (const sh of document.styleSheets) {
        let list;
        try { list = sh.cssRules; } catch { continue; }
        for (const r of list) {
          if (done.has(r) || !r.style) continue;
          done.add(r);
          for (const p of ["font-size", "line-height"]) {
            const v = r.style.getPropertyValue(p);
            if (v.endsWith("px")) r.style.setProperty(p, parseFloat(v) * z + "px", r.style.getPropertyPriority(p));
          }
        }
      }
    };
    setInterval(rules, 150);
    window.__scaleNow = rules;
  }, scale);
  await page.goto(URL0, { waitUntil: "domcontentloaded", timeout: 90000 });
  if (signIn) await unlock(page);
  return { browser, context, page, seen };
}

export async function unlock(page) {
  await page.evaluate((k) => sessionStorage.setItem("sign_in", JSON.stringify({ code: "ST7301", phone: k })), "9111107301");
  await page.reload();
  await expect(page.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 60000 });
  await page.mouse.move(195, 420);
  await page.mouse.down();
  await page.waitForTimeout(2300);
  await page.mouse.up();
  for (const d of "4643") await page.getByTestId("keypad-key-" + d).click();
  await expect(page.getByTestId("home")).toBeVisible({ timeout: 30000 });
}

/** Every visible interactive element: its accessible name, role, size, and testID. */
export const interactive = (page) => page.evaluate(() => {
  const vis = (e) => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.opacity !== "0" && r.bottom > 0 && r.top < innerHeight; };
  const els = [...document.querySelectorAll('[role="button"],[role="link"],[role="tab"],[role="switch"],[role="checkbox"],[role="radio"],button,a[href],input,textarea,[tabindex="0"]')].filter(vis);
  const name = (e) => (e.getAttribute("aria-label") || (e.getAttribute("aria-labelledby") && document.getElementById(e.getAttribute("aria-labelledby"))?.innerText) || e.innerText || e.getAttribute("placeholder") || e.getAttribute("title") || "").trim().replace(/\s+/g, " ");
  return els.map((e) => { const r = e.getBoundingClientRect(); return { id: e.getAttribute("data-testid"), tag: e.tagName.toLowerCase(), role: e.getAttribute("role") || e.tagName.toLowerCase(), name: name(e).slice(0, 60), w: Math.round(r.width), h: Math.round(r.height), selected: e.getAttribute("aria-selected"), checked: e.getAttribute("aria-checked"), live: e.closest("[aria-live]")?.getAttribute("aria-live") ?? null }; });
});

export const testIds = (page) => page.evaluate(() => [...document.querySelectorAll("[data-testid]")].filter((e) => e.getBoundingClientRect().width > 0).map((e) => e.getAttribute("data-testid")));
