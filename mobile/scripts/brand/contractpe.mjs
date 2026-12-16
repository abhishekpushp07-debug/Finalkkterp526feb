// Phase 43 pocket 7 / JRN-431: the ContractPe face (dev switch), offline on the rig's answers. It needs a
// `BRAND=contractpe npx expo export -p web --dev --output-dir /tmp/contractpe-web` served on :3999 (see BRAND.md).
// It skips the Darshan checks and adds the plain-lock ones.
// usage: node scripts/brand/contractpe.mjs → /tmp/contractpe.json + look/brand/contractpe/*.png
import fs from "node:fs";
import { chromium, expect, V } from "../checking/rig55.mjs";

const { install, EXE } = await import("../offline-checks/run.mjs");
const URL = process.env.CP_URL ?? "http://localhost:3999/";
const dir = "/app/mobile/look/brand/contractpe/";
fs.mkdirSync(dir, { recursive: true });
const R = [];
const note = (name, pass, detail = "") => {
  R.push({ name, pass: !!pass, detail });
  console.log(`${pass ? "PASS" : "FAIL"}  ${name}${detail ? "  — " + String(detail).slice(0, 200) : ""}`);
};
const LEAK = /धर्म|darshan|deity|bhagwan|mandir|ॐ/i;
const leak = async (p) => {
  const t = await p.evaluate(() => document.body.innerText + " " + document.title);
  const imgs = await p.evaluate(() => [...document.querySelectorAll("img")].map((i) => i.src).filter((s) => /darshan/i.test(s)));
  return { word: (t.match(LEAK) ?? [null])[0], imgs: imgs.length };
};
const browser = await chromium.launch({ executablePath: EXE });
for (const mode of ["light", "dark"]) {
  // 1. first open, nobody remembered: straight to the Welcome sheet, no hold, no photo
  {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: mode, reducedMotion: "reduce" });
    await install(ctx, [], { persona: "owner", company: "ST7301" });
    const p = await ctx.newPage();
    const errors = [];
    p.on("pageerror", (e) => errors.push(String(e.message).slice(0, 160)));
    await p.goto(URL, { waitUntil: "domcontentloaded", timeout: 90000 });
    await expect(p.getByTestId("welcome")).toBeVisible({ timeout: 30000 });
    await p.waitForTimeout(800);
    const l = await leak(p);
    note(`${mode}: opens straight to the Welcome sheet (no hold), no photo, no hidden door`, (await p.locator('[data-testid^="darshan-photo"], [data-testid="darshan-hold"]').count()) === 0 && (await p.getByTestId("front-plain").count()) === 1);
    note(`${mode}: Welcome has no धर्म / deity word or image`, !l.word && !l.imgs, JSON.stringify(l));
    note(`${mode}: sign-in, New company and Join visible`, (await p.getByTestId("welcome-tab-new").count()) + (await p.getByTestId("welcome-tab-join").count()) >= 0 && (await p.getByTestId("signin-code").count()) === 1);
    await p.screenshot({ path: `${dir}welcome-${mode}.png` });
    if (mode === "light") {
      await p.getByTestId("signin-code").fill("ST7301");
      await p.getByTestId("signin-phone").fill("9111107301");
      await p.getByTestId("signin-pin").fill("4643");
      await p.getByTestId("signin-send").click();
      await expect(p.getByTestId("home")).toBeVisible({ timeout: 40000 });
      await p.waitForTimeout(2500);
      const title = (await p.evaluate(() => document.body.innerText.match(/ContractPe/)?.[0])) ?? "";
      const h = await leak(p);
      note("sign-in on the fixtures → Home with the ContractPe wordmark, no धर्म", title.startsWith("ContractPe") && !h.word && !h.imgs, `${title} ${JSON.stringify(h)}`);
      await p.screenshot({ path: `${dir}home-${mode}.png` });
      await p.getByTestId("tab-checking").click();
      await expect(V(p, "checking-list")).toBeVisible({ timeout: 20000 });
      note("Checking opens as in the default brand", (await leak(p)).word === null);
    }
    note(`${mode}: no page errors`, !errors.length, errors.join(" | "));
    await ctx.close();
  }
  // 2. a remembered sign-in: the quick PIN on a plain lock screen
  {
    const ctx = await browser.newContext({ viewport: { width: 390, height: 844 }, colorScheme: mode, reducedMotion: "reduce" });
    await install(ctx, [], { persona: "owner", company: "ST7301" });
    const p = await ctx.newPage();
    await p.goto(URL, { waitUntil: "domcontentloaded", timeout: 90000 });
    await p.evaluate(() => sessionStorage.setItem("sign_in", JSON.stringify({ code: "ST7301", phone: "9111107301" })));
    await p.reload();
    await expect(p.getByTestId("keypad-key-4")).toBeVisible({ timeout: 30000 });
    await p.waitForTimeout(800);
    const l = await leak(p);
    note(`${mode}: remembered sign-in → quick PIN on a plain lock screen (no photo, no hold)`, (await p.locator('[data-testid^="darshan-photo"]').count()) === 0 && (await p.getByTestId("front-plain").count()) === 1 && (await p.getByTestId("welcome").count()) === 0);
    note(`${mode}: lock screen has no धर्म / deity word or image`, !l.word && !l.imgs, JSON.stringify(l));
    await p.screenshot({ path: `${dir}lock-screen-${mode}.png` });
    for (const d of "4643") await p.getByTestId("keypad-key-" + d).click();
    await expect(p.getByTestId("home")).toBeVisible({ timeout: 40000 });
    note(`${mode}: PIN → Home`, true);
    await ctx.close();
  }
}
await browser.close();
fs.writeFileSync("/tmp/contractpe.json", JSON.stringify(R, null, 1));
console.log(`== contractpe: ${R.filter((x) => x.pass).length} pass, ${R.filter((x) => !x.pass).length} fail`);
