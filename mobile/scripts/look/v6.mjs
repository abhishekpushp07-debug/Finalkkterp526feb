// Phase 59: look/v6 motion frames (snapshot answers, never the website). For each motion, frames at fixed times after
// the action, Light and Dark, plus a strip per motion. usage: node scripts/look/v6.mjs → look/v6/<motion>-<mode>-<ms>.png
import fs from "node:fs";
import { chromium, expect, open, V } from "../checking/rig55.mjs";

const dir = "/app/mobile/look/v6/";
fs.mkdirSync(dir, { recursive: true });
const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, path);
const { EXE } = await import("../offline-checks/run.mjs");
const browser = await chromium.launch({ executablePath: EXE });
const AT = [0, 60, 120, 200, 300, 500];
const frames = async (page, name, act) => {
  const t0 = Date.now();
  await act();
  for (const ms of AT) {
    const wait = t0 + ms - Date.now();
    if (wait > 0) await page.waitForTimeout(wait);
    await page.screenshot({ path: `${dir}${name}-${String(ms).padStart(3, "0")}.png`, animations: "allow", caret: "hide" });
  }
};
const step = async (name, fn) => { try { await fn(); } catch (e) { console.log("MISS", name, String(e.message).split("\n")[0]); } };
for (const dark of [false, true]) {
  const mode = dark ? "dark" : "light";
  const s = await open({ dark, browser });
  const p = s.page;
  await p.waitForTimeout(1500);
  await step("push", () => frames(p, `push-morph-${mode}`, () => V(p, "grid-register.payments").click()));
  await p.waitForTimeout(1500);
  await step("back", () => frames(p, `back-${mode}`, () => V(p, "back-button").click()));
  await p.waitForTimeout(1000);
  await step("sheet", async () => {
    await V(p, "grid-register.payments").click();
    await expect(p.locator('[data-testid^="row-b-"]:visible').first()).toBeVisible({ timeout: 30000 });
    await frames(p, `sheet-open-${mode}`, () => V(p, "report-filters").click());
    const h = await V(p, "filter-panel-handle").boundingBox();
    await frames(p, `sheet-drag-${mode}`, async () => {
      await p.mouse.move(h.x + h.width / 2, h.y + 10);
      await p.mouse.down();
      for (let i = 1; i <= 6; i++) await p.mouse.move(h.x + h.width / 2, h.y + 10 + i * 30, { steps: 2 });
    });
    await p.mouse.up();
    await p.waitForTimeout(800);
    await p.keyboard.press("Escape");
    await p.waitForTimeout(600);
  });
  await step("chooser", async () => {
    const chip = p.locator('[data-testid^="dikhao-chip-"]:visible').nth(1);
    if (await chip.count()) await frames(p, `chooser-${mode}`, () => chip.click());
  });
  await step("story", async () => {
    await nav(p, "/home");
    await p.waitForTimeout(1200);
    await frames(p, `story-open-${mode}`, () => p.locator('[data-testid^="story-"]:visible').first().click());
    await p.getByTestId("story-close").click();
    await p.waitForTimeout(800);
  });
  await step("theme", async () => {
    await nav(p, "/profile");
    await expect(V(p, "settings")).toBeVisible({ timeout: 20000 });
    await frames(p, `theme-switch-${mode}`, () => V(p, "settings-theme-switch").click());
  });
  await s.close();
}
await browser.close();
// strips: one row of frames per motion
const { execFileSync } = await import("node:child_process");
execFileSync("python3", ["-c", `
import glob, os
from PIL import Image
d='${dir}'
groups={}
for f in sorted(glob.glob(d+'*-[0-9][0-9][0-9].png')):
    groups.setdefault(os.path.basename(f)[:-8], []).append(f)
for k, fs in groups.items():
    ims=[Image.open(f).resize((195,422)) for f in fs]
    W=Image.new('RGB',(195*len(ims),422),'white')
    for i,im in enumerate(ims): W.paste(im,(i*195,0))
    W.save(d+'strip-'+k+'.png')
print(len(groups),'strips')
`], { stdio: "inherit" });
console.log("frames", fs.readdirSync(dir).length, dir);
