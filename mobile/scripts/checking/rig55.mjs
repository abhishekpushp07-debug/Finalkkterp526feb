// Phase 55 rig: the offline suite's answers (snapshot → fixture → guide samples, never the website) signed in as any
// recorded person through the Darshan door. Fixtures a check adds itself go through page.route (they win over the rig).
import fs from "node:fs";
import { createRequire } from "node:module";

process.env.RIG_ONLY = "1";
const { install, EXE } = await import("../offline-checks/run.mjs");
export const { fromSnapshot } = await import("../offline-checks/samples.mjs");
const require = createRequire("/usr/lib/node_modules/");
export const { chromium, expect } = require("@playwright/test");
export const URL0 = JSON.parse(fs.readFileSync("/app/.emergent/scripts/checks/p28-elastic-pull.meta.json", "utf8")).url;
export const PHONE = { owner: "9111107301", supervisor: "9111107302", checker: "9111107303" };

export async function open({ persona = "owner", company = "ST7301", dark = false, viewport = { width: 390, height: 844 }, reduce = false, browser, prep, until = "home", url = URL0 } = {}) {
  const b = browser ?? (await chromium.launch({ executablePath: EXE }));
  const context = await b.newContext({ viewport, baseURL: url, colorScheme: dark ? "dark" : "light", reducedMotion: reduce ? "reduce" : "no-preference" });
  const seen = [];
  const who = { persona: "owner", company };
  await install(context, seen, who);
  const page = await context.newPage();
  page.setDefaultTimeout(30000);
  if (prep) await prep(page);
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e.message ?? e).slice(0, 200)));
  await page.goto(url, { waitUntil: "domcontentloaded", timeout: 90000 });
  await page.evaluate(([code, phone]) => sessionStorage.setItem("sign_in", JSON.stringify({ code, phone })), [company, company === "ST7301" ? PHONE[persona] : "7000000000"]);
  await page.reload();
  await expect(page.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 60000 });
  await page.mouse.move(195, 420);
  await page.mouse.down();
  await page.waitForTimeout(2300);
  await page.mouse.up();
  for (const d of "4643") await page.getByTestId("keypad-key-" + d).click();
  await expect(page.getByTestId(until)).toBeVisible({ timeout: 40000 });
  return { browser: b, context, page, seen, who, errors, close: async () => (browser ? context.close() : b.close()) };
}

/** Test-side display of a website number (REQ-66), only to compare strings; the app's own code is what is tested. */
export function money2(v) {
  if (v === null || v === undefined) return "—";
  const [w, p] = Math.abs(v).toFixed(2).split(".");
  const last = w.slice(-3);
  const rest = w.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `${v < 0 ? "-" : ""}₹${rest ? rest + "," + last : last}.${p}`;
}
export const count = (n) => {
  const w = String(Math.abs(n));
  const last = w.slice(-3);
  const rest = w.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `${n < 0 ? "-" : ""}${rest ? rest + "," + last : last}`;
};
export const V = (page, id) => page.locator(`[data-testid="${id}"]:visible`).first();
