// F-79b (build-time, test-side): pre-render the static liquid orb (refs 2 / 3) once per tone and theme as a PNG, so a long
// list draws one image per head instead of an SVG tree. Same drawing as src/ui/LiquidOrb.tsx at level 0.68, no icon.
// usage: node scripts/p79/orbs79.mjs → assets/orbs/orb_<light|dark>_<tone>.png (132 px = 44 pt @3x)
import fs from "node:fs";
import { createRequire } from "node:module";

process.env.RIG_ONLY = "1";
const { EXE } = await import("../offline-checks/run.mjs");
const require = createRequire("/usr/lib/node_modules/");
const { chromium } = require("@playwright/test");
const T = { navy: ["#5B8BE6", "#1E3A7F"], teal: ["#2FC4B4", "#0A6A61"], blue: ["#45AEF7", "#1D5FB8"], green: ["#3CCB7F", "#187243"], purple: ["#A083F0", "#5B3BA3"], rose: ["#EE5B77", "#9E2440"], gold: ["#F0BB45", "#8A5A0C"], slate: ["#8AA2B3", "#3F5363"] };
const S = 132, lv = 0.1 + 0.78 * 0.68, y = S * (1 - lv), a = S * 0.045 * Math.min(1, lv * 4, (1 - lv) * 4 + 0.15), q = S / 4;
const wave = `M 0 ${y} Q ${q} ${y - a} ${2 * q} ${y} T ${4 * q} ${y}`;
const svg = (dark, [top, deep]) => `<svg xmlns="http://www.w3.org/2000/svg" width="${S}" height="${S}" viewBox="0 0 ${S} ${S}">
<defs><clipPath id="c"><circle cx="${S / 2}" cy="${S / 2}" r="${S / 2}"/></clipPath>
<linearGradient id="l" x1="0" y1="0" x2="0" y2="1"><stop offset="${1 - lv}" stop-color="${top}"/><stop offset="1" stop-color="${deep}"/></linearGradient>
<radialGradient id="g" cx="45%" cy="40%" r="58%"><stop offset="0.6" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff" stop-opacity="${dark ? 0.35 : 0.6}"/></radialGradient></defs>
<g clip-path="url(#c)"><circle cx="${S / 2}" cy="${S / 2}" r="${S / 2}" fill="${dark ? "rgba(255,255,255,0.06)" : "rgba(255,255,255,0.55)"}"/>
<path d="${wave} L ${S} ${S} L 0 ${S} Z" fill="url(#l)"/><path d="${wave}" stroke="${top}" stroke-width="${S * 0.09}" fill="none"/><path d="${wave}" stroke="#fff" stroke-opacity="0.7" stroke-width="${S * 0.03}" fill="none"/>
${[0.34, 0.45, 0.56, 0.64, 0.7].map((x, i) => `<circle cx="${S * x}" cy="${y + (S - y) * (0.25 + (i % 3) * 0.25)}" r="${S * (0.016 + (i % 3) * 0.006)}" fill="#fff" fill-opacity="0.65"/>`).join("")}
<circle cx="${S / 2}" cy="${S / 2}" r="${S / 2}" fill="url(#g)"/></g>
<ellipse cx="${S * 0.34}" cy="${S * 0.24}" rx="${S * 0.15}" ry="${S * 0.08}" fill="#fff" fill-opacity="0.85" transform="rotate(-30 ${S * 0.34} ${S * 0.24})"/>
<circle cx="${S / 2}" cy="${S / 2}" r="${S / 2 - 2.25}" stroke="#fff" stroke-opacity="${dark ? 0.55 : 0.9}" stroke-width="4.5" fill="none"/></svg>`;
fs.mkdirSync("/app/mobile/assets/orbs", { recursive: true });
const browser = await chromium.launch({ executablePath: EXE });
const page = await browser.newPage({ viewport: { width: S, height: S } });
for (const dark of [false, true]) for (const [tone, c] of Object.entries(T)) {
  await page.setContent(`<html><body style="margin:0;background:transparent">${svg(dark, c)}</body></html>`);
  await page.locator("svg").screenshot({ path: `/app/mobile/assets/orbs/orb_${dark ? "dark" : "light"}_${tone}.png`, omitBackground: true });
}
await browser.close();
console.log("orbs", fs.readdirSync("/app/mobile/assets/orbs").length);
