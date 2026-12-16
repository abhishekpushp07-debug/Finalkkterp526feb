// usage: node scripts/a11y/welcome.mjs [--dark] [--scale=2] [--w= --h=] → the signed-out Welcome sheet and the Darshan door
// (Darshan/keypad: proves they carry NO label or hint, REQ-740's exception).
import fs from "node:fs";
import { open } from "./rig.mjs";

const arg = (k, d) => (process.argv.find((a) => a.startsWith(`--${k}=`))?.split("=")[1] ?? d);
const dark = process.argv.includes("--dark");
const scale = Number(arg("scale", 1));
const vw = Number(arg("w", 390)), vh = Number(arg("h", 844));
const tag = `${dark ? "dark" : "light"}-${scale}-${vw}x${vh}`;
const { browser, page } = await open({ dark, scale, signIn: false, viewport: { width: vw, height: vh } });
await page.getByTestId("darshan-photo-01").waitFor({ timeout: 60000 });
// signed out: the long press opens the Welcome sheet
await page.mouse.move(195, 420); await page.mouse.down(); await page.waitForTimeout(2300); await page.mouse.up();
await page.waitForTimeout(2000);
const dump = () => page.evaluate(() => [...document.querySelectorAll("[data-testid]")].filter((e) => e.getBoundingClientRect().width > 0).map((e) => {
  const r = e.getBoundingClientRect();
  return { id: e.getAttribute("data-testid"), role: e.getAttribute("role"), label: e.getAttribute("aria-label"), ph: e.getAttribute("placeholder"), title: e.getAttribute("title"), live: e.getAttribute("aria-live"), w: Math.round(r.width), h: Math.round(r.height) };
}));
fs.mkdirSync("/tmp/a11y-shots", { recursive: true });
const out = { welcome: await dump() };
await page.screenshot({ path: `/tmp/a11y-shots/${tag}-welcome.png` });
// the door, as a linked phone sees it (sign-in kept): Darshan then the keypad after the long press
await page.evaluate((k) => sessionStorage.setItem("sign_in", JSON.stringify({ code: "ST7301", phone: k })), "9111107301");
await page.reload();
await page.getByTestId("darshan-photo-01").waitFor({ timeout: 60000 });
out.darshan = (await dump()).filter((e) => /^(darshan|keypad)/.test(e.id));
await page.mouse.move(195, 420); await page.mouse.down(); await page.waitForTimeout(2300); await page.mouse.up();
await page.waitForTimeout(800);
out.keypad = (await dump()).filter((e) => /^(darshan|keypad)/.test(e.id));
await page.screenshot({ path: `/tmp/a11y-shots/${tag}-keypad.png` });
fs.writeFileSync(`/tmp/a11y-welcome-${tag}.json`, JSON.stringify(out, null, 1));
for (const k of Object.keys(out)) console.log(k, JSON.stringify(out[k].filter((e) => e.role || e.label || e.ph || e.title).map((e) => `${e.id}|${e.role}|${e.label ?? e.ph ?? ''}|${e.w}x${e.h}`)).slice(0, 2500));
await browser.close();
