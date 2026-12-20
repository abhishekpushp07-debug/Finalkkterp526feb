// Phase 68 pictures (test-side, snapshot answers): node scripts/p68/shot68.mjs <name> <path> [dark] [scrollPx] [tapTestID]
// → reports-check/audit68/<name>.png
import fs from "node:fs";
import { chromium, expect, open } from "../checking/rig55.mjs";

const { EXE } = await import("../offline-checks/run.mjs");
const [name, path, dark, down, tap] = process.argv.slice(2);
const dir = process.env.OUTDIR ?? "/app/mobile/reports-check/audit68";
fs.mkdirSync(dir, { recursive: true });
const browser = await chromium.launch({ executablePath: EXE });
const s = await open({ browser, dark: dark === "dark", viewport: { width: Number(process.env.W ?? 390), height: Number(process.env.H ?? 844) } });
const nav = (p) => s.page.evaluate((x) => { history.pushState({}, "", x); dispatchEvent(new PopStateEvent("popstate")); }, p);
await nav("/all-reports"); await s.page.waitForTimeout(400);
await nav(path);
await expect(s.page.locator('[data-testid="report-list"]:visible').first()).toBeVisible({ timeout: 30000 });
await s.page.waitForTimeout(2500);
if (tap) { await s.page.locator(`[data-testid="${tap}"]:visible`).first().click(); await s.page.waitForTimeout(500); }
if (Number(down)) { await s.page.mouse.move(195, 500); await s.page.mouse.wheel(0, Number(down)); await s.page.waitForTimeout(900); }
await s.page.screenshot({ path: `${dir}/${name}.png` });
await browser.close();
console.log("saved", `${dir}/${name}.png`);
