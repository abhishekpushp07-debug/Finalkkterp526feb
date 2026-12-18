// Phase 41 (Play Console pack) pocket 3, TEST-SIDE ONLY: per brand the 1024×500 feature graphic and the 512×512 icon.
// The graphic is drawn as a screen from the app's own material: the silk ground (assets/silk), the veil, the lens
// chips (white fill, highlight blob, lower crescent, light top-left rim — as src/ui/glass/Lens.tsx), the brand wordmark
// (teal → sky, Noto Sans / Noto Sans Devanagari) and the brand's own Home store screenshot (demo company) in a frame.
// No deity anywhere. The icon is the brand's existing 1024 icon, scaled to 512.
// usage: node scripts/store/graphics.mjs  (after scripts/store/shots.mjs) → store/<brand>/feature-graphic.png, icon-512.png
import { Buffer } from "node:buffer";
import fs from "node:fs";
import { createRequire } from "node:module";

process.env.RIG_ONLY = "1";
const { EXE } = await import("../offline-checks/run.mjs");
const require = createRequire("/usr/lib/node_modules/");
const { chromium } = require("@playwright/test");

const ROOT = new URL("../../", import.meta.url).pathname;
const BRANDS = {
  contractpe: { word: "ContractPe", font: "Noto Sans", icon: "brands/contractpe/icon.png", line: "Your company's reports, Checking and masters — on your phone.", sub: "Sign in with your company code, phone and PIN" },
  dharm: { word: "धर्म", font: "Noto Sans Devanagari", icon: "assets/images/icon.png", line: "Your company's reports, Checking and masters — on your phone.", sub: "Same company code, phone and PIN as your SitePe website" },
};
const f = (p) => `file://${ROOT}${p}`;
const page = (b, key) => `<!doctype html><html><head><meta charset="utf-8"><style>
@font-face { font-family: "Noto Sans"; src: url(${f("assets/fonts/NotoSans-Regular.ttf")}); font-weight: 400; }
@font-face { font-family: "Noto Sans"; src: url(${f("assets/fonts/NotoSans-SemiBold.ttf")}); font-weight: 600; }
@font-face { font-family: "Noto Sans"; src: url(${f("assets/fonts/NotoSans-Bold.ttf")}); font-weight: 700; }
@font-face { font-family: "Noto Sans Devanagari"; src: url(${f("assets/fonts/NotoSansDevanagari-Bold.ttf")}); font-weight: 700; }
* { box-sizing: border-box; margin: 0; }
body { width: 1024px; height: 500px; overflow: hidden; font-family: "Noto Sans"; color: #0F2733; }
.ground { position: absolute; inset: 0; background: #F4F8FA url(${f("assets/silk/silk_home_teal.webp")}) center / cover; }
.veil { position: absolute; inset: 0; background: linear-gradient(90deg, rgba(255,255,255,0.72), rgba(255,255,255,0.30) 62%, rgba(255,255,255,0.12)); }
.copy { position: absolute; left: 64px; top: 92px; width: 520px; }
.word { font-family: "${b.font}"; font-weight: 700; font-size: ${key === "dharm" ? 96 : 76}px; line-height: 1.15; background: linear-gradient(90deg, #0E4A52, #1F6EA3); -webkit-background-clip: text; color: transparent; }
.line { margin-top: 18px; font-size: 26px; font-weight: 600; line-height: 1.3; color: #12313D; }
.sub { margin-top: 10px; font-size: 17px; color: #35505B; }
.chips { margin-top: 30px; display: flex; gap: 14px; }
.lens { position: relative; height: 48px; padding: 0 22px; border-radius: 24px; display: flex; align-items: center; font-size: 18px; font-weight: 600; color: #0F2733; overflow: hidden;
  background: linear-gradient(160deg, rgba(255,255,255,0.78), rgba(255,255,255,0.18)); border: 1px solid; border-color: rgba(255,255,255,0.95) rgba(150,170,180,0.45) rgba(150,170,180,0.45) rgba(255,255,255,0.95);
  box-shadow: 0 8px 22px rgba(31,110,163,0.18), 0 0 14px rgba(59,184,172,0.20); backdrop-filter: blur(8px); }
.lens::before { content: ""; position: absolute; left: 12px; top: 6px; width: 34px; height: 14px; border-radius: 50%; background: radial-gradient(rgba(255,255,255,0.9), rgba(255,255,255,0)); }
.lens::after { content: ""; position: absolute; left: 16px; right: 16px; bottom: 3px; height: 2px; border-radius: 2px; background: rgba(255,255,255,0.8); }
.phone { position: absolute; right: 64px; top: 34px; width: 300px; height: 520px; border-radius: 34px; padding: 9px; background: linear-gradient(160deg, rgba(255,255,255,0.85), rgba(255,255,255,0.35));
  border: 1px solid rgba(255,255,255,0.95); box-shadow: 0 24px 60px rgba(14,74,82,0.28); }
.phone img { width: 100%; height: 100%; object-fit: cover; object-position: top; border-radius: 26px; display: block; }
</style></head><body><div class="ground"></div><div class="veil"></div>
<div class="copy"><div class="word">${b.word}</div><div class="line">${b.line}</div><div class="sub">${b.sub}</div>
<div class="chips"><div class="lens">Reports</div><div class="lens">Checking</div><div class="lens">Masters</div></div></div>
<div class="phone"><img src="${f(`store/${key}/02-home-naye-light.png`)}"></div></body></html>`;

const browser = await chromium.launch({ executablePath: EXE, args: ["--allow-file-access-from-files"] });
for (const [key, b] of Object.entries(BRANDS)) {
  const dir = `${ROOT}store/${key}/`;
  const html = `/tmp/feature-${key}.html`;
  fs.writeFileSync(html, page(b, key));
  const p = await browser.newPage({ viewport: { width: 1024, height: 500 }, deviceScaleFactor: 1 });
  await p.goto(`file://${html}`);
  await p.evaluate(() => document.fonts.ready);
  await p.waitForTimeout(500);
  await p.screenshot({ path: `${dir}feature-graphic.png` });
  // 512×512 icon: the brand's own 1024 icon, scaled down in the page (high-quality canvas scaling)
  const png = await p.evaluate(async (src) => {
    const img = new Image(); img.src = src; await img.decode();
    const c = document.createElement("canvas"); c.width = 512; c.height = 512; const x = c.getContext("2d");
    x.imageSmoothingEnabled = true; x.imageSmoothingQuality = "high"; x.drawImage(img, 0, 0, 512, 512);
    return c.toDataURL("image/png").split(",")[1];
  }, f(b.icon));
  fs.writeFileSync(`${dir}icon-512.png`, Buffer.from(png, "base64"));
  await p.close();
  console.log(key, "feature-graphic.png 1024×500, icon-512.png");
}
await browser.close();
