// Phase 33 (test-side): "no visible change" proof for weight fixes. The same screens from two web exports (A = before,
// B = after), Light and Dark, reduced motion, snapshot answers; PNGs go to /tmp/lookdiff/<tag>/ for scripts/speed/lookdiff.py.
// usage: DIST=/tmp/dharm-web-before TAG=a node scripts/speed/lookshots.mjs ; DIST=/tmp/dharm-web TAG=b node ...
import fs from "node:fs";
import { createRequire } from "node:module";
const { open, toHome, base, bankBook } = await import("./measure.mjs");
const { expect } = createRequire("/usr/lib/node_modules/")("@playwright/test");

const TAG = process.env.TAG ?? "b";
const dir = `/tmp/lookdiff/${TAG}/`;
fs.mkdirSync(dir, { recursive: true });
const url = await base();
for (const dark of [false, true]) {
  const s = await open(url, { dark, reduce: true });
  const p = s.page;
  const shot = async (name) => { await p.waitForTimeout(1800); await p.screenshot({ path: `${dir}${dark ? "dark" : "light"}-${name}.png`, animations: "disabled", caret: "hide" }); };
  await toHome(p);
  await expect(p.getByTestId("home-skeleton")).toHaveCount(0);
  await shot("01-home");
  await p.mouse.move(195, 600);
  await p.mouse.wheel(0, 900);
  await shot("02-home-down");
  await p.mouse.wheel(0, 1400);
  await shot("03-home-naye");
  await p.mouse.wheel(0, -4000);
  await p.waitForTimeout(600);
  await p.getByTestId("grid-current-status").click();
  await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible();
  await shot("04-current-status");
  await p.goBack();
  await p.waitForTimeout(800);
  await bankBook(p);
  await shot("05-bank-book");
  await p.goBack();
  await p.waitForTimeout(800);
  await p.getByTestId("books-open").click();
  await expect(p.getByTestId("book-estimate-pages")).toBeVisible();
  await shot("06-book-maker");
  await p.goBack();
  await p.waitForTimeout(800);
  await p.getByTestId("grid-all-reports").click();
  await shot("07-all-reports");
  await p.goBack();
  await p.waitForTimeout(800);
  await p.getByTestId("tab-checking").click();
  await shot("08-checking");
  await s.browser.close();
}
console.log("shots", fs.readdirSync(dir).length, "escaped 0 expected");
process.exit(0);
