// Phase 43 JRN-430: the default brand's Darshan screens, before / after the brand move (must be pixel-identical).
// usage: node scripts/brand/darshan-shots.mjs before|after [url] → look/brand/<tag>/*.png
import fs from "node:fs";
import { chromium, expect, URL0 } from "../checking/rig55.mjs";

const { install, EXE } = await import("../offline-checks/run.mjs");
const TAG = process.argv[2] ?? "after";
const URL = process.argv[3] ?? URL0;
const dir = `/app/mobile/look/brand/${TAG}/`;
fs.mkdirSync(dir, { recursive: true });
const browser = await chromium.launch({ executablePath: EXE });
for (const mode of ["light", "dark"]) {
  for (const signedIn of [true, false]) {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: mode, reducedMotion: "reduce" });
    await install(ctx, [], { persona: "owner", company: "ST7301" });
    const p = await ctx.newPage();
    await p.goto(URL, { waitUntil: "domcontentloaded", timeout: 90000 });
    if (signedIn) await p.evaluate(() => sessionStorage.setItem("sign_in", JSON.stringify({ code: "ST7301", phone: "9111107301" })));
    await p.reload();
    const front = p.getByTestId("darshan-photo-01");
    const isDharm = await front.waitFor({ timeout: 60000 }).then(() => true).catch(() => false);
    await p.waitForTimeout(1500);
    const name = (n) => `${dir}${n}-${mode}.png`;
    if (isDharm) {
      if (signedIn) await p.screenshot({ path: name("darshan-photo"), animations: "disabled" });
      await p.mouse.move(195, 420);
      await p.mouse.down();
      await p.waitForTimeout(2300);
      await p.mouse.up();
    }
    if (signedIn) {
      await expect(p.getByTestId("keypad-key-4")).toBeVisible({ timeout: 20000 });
      await p.waitForTimeout(800);
      await p.screenshot({ path: name(isDharm ? "darshan-keypad" : "lock-screen"), animations: "disabled" });
    } else {
      await expect(p.getByTestId("welcome")).toBeVisible({ timeout: 20000 });
      await p.waitForTimeout(800);
      await p.screenshot({ path: name(isDharm ? "darshan-welcome" : "welcome"), animations: "disabled" });
    }
    await ctx.close();
  }
}
await browser.close();
console.log("shots", fs.readdirSync(dir).join(" "));
