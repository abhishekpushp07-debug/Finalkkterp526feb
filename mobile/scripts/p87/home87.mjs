// Phase 87 (test-side, snapshot answers, ZERO writes): Home shots (top + scrolled, light / dark) and Home scroll fps at 4× CPU.
// usage: node scripts/p87/home87.mjs [--dark] [--fps] [--tag=before] → reports-check/home87/<tag>-<mode>-*.jpg + HOME87 json line
import { open } from "../a11y/rig.mjs";

const dark = process.argv.includes("--dark");
const onlyFps = process.argv.includes("--fps");
const tag = (process.argv.find((a) => a.startsWith("--tag=")) ?? "--tag=after").slice(6);
const mode = dark ? "dark" : "light";
const dir = "/app/mobile/reports-check/home87";
const out = { tag, mode };

const { browser, page } = await open({ dark, cpu: onlyFps ? 4 : 1 });
const V = (id) => page.locator(`[data-testid="${id}"]:visible`).first();
const wait = (ms) => page.waitForTimeout(ms);
await V("home").waitFor({ timeout: 60000 });
await page.waitForFunction(() => !document.querySelector('[data-testid="home-skeleton"]'), null, { timeout: 60000 });
await wait(2500);
if (onlyFps) await fps();
else await shots();
console.log("HOME87", JSON.stringify(out));
await browser.close();

async function shots() {
  const shot = (n) => page.screenshot({ path: `${dir}/${tag}-${mode}-${n}.jpg`, type: "jpeg", quality: 72 });
  await shot("1-top");
  await page.mouse.move(195, 450);
  for (let i = 0; i < 4; i++) { await page.mouse.wheel(0, 180); await wait(120); }
  await wait(900); await shot("2-middle");
  for (let i = 0; i < 6; i++) { await page.mouse.wheel(0, 200); await wait(120); }
  await wait(900); await shot("3-lower");
  out.text = (await page.locator('[data-testid="home"]').first().innerText()).slice(0, 900);
}

async function fps() {
  const runs = [];
  await page.mouse.move(195, 450);
  for (let k = 0; k < 3; k++) {
    await page.evaluate(() => { window.__f = []; const t = (x) => { window.__f.push(x); if (window.__f.length < 5000) requestAnimationFrame(t); }; requestAnimationFrame(t); });
    const t0 = await page.evaluate(() => performance.now());
    for (let i = 0; i < 40; i++) { await page.mouse.wheel(0, (k % 2 ? -1 : 1) * (i < 20 ? 160 : -160)); await wait(50); }
    runs.push(await page.evaluate((t0) => { const f = window.__f.filter((x) => x >= t0); const slots = new Set(f.map((x) => Math.floor(x / (1000 / 60)))).size; return Math.min(60, Math.round(slots / ((f[f.length - 1] - f[0]) / 1000))); }, t0));
  }
  out.fps = { runs, median: [...runs].sort((a, b) => a - b)[1] };
}
