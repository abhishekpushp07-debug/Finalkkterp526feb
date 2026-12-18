// Phase 41 (Play Console pack) pocket 2 + 6, TEST-SIDE ONLY: store screenshots 1080×1920 from the demo company
// `fixture` (.snapshot/demo, see scripts/store/demo-fixture.mjs) through the offline runner's answers. Nothing is sent
// anywhere: the app's own addresses are answered by the runner, every other outside request is dropped.
// It serves a production web export of each brand (built beforehand, see STORE.md "How the screenshots are made"):
//   npx expo export --platform web --output-dir /tmp/p41/web-dharm
//   BRAND=contractpe npx expo export --platform web --output-dir /tmp/p41/web-cp   (then restore src/brand.active.ts)
// usage: node scripts/store/shots.mjs [dharm|contractpe ...]  → store/<brand>/NN-*.png + store/<brand>/leak-check.json
import fs from "node:fs";
import http from "node:http";
import path from "node:path";
import { createRequire } from "node:module";

process.env.RIG_ONLY = "1";
const { install, EXE } = await import("../offline-checks/run.mjs");
const require = createRequire("/usr/lib/node_modules/");
const { chromium, expect } = require("@playwright/test");

const ROOT = new URL("../../", import.meta.url).pathname;
const BUILDS = { dharm: "/tmp/p41/web-dharm", contractpe: "/tmp/p41/web-cp" };
const CODE = "DEMO01";
const PHONE = "9000000001"; // demo number (not anyone's)
const want = process.argv.slice(2).length ? process.argv.slice(2) : ["contractpe", "dharm"];

function serve(dir, port) {
  const types = { ".html": "text/html", ".js": "application/javascript", ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg", ".ttf": "font/ttf", ".ico": "image/x-icon", ".json": "application/json", ".webp": "image/webp" };
  return new Promise((ok) => {
    const s = http.createServer((req, res) => {
      const u = decodeURIComponent(req.url.split("?")[0]);
      let f = path.join(dir, u);
      if (!f.startsWith(dir) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) f = path.join(dir, "index.html");
      res.writeHead(200, { "content-type": types[path.extname(f)] ?? "application/octet-stream" });
      fs.createReadStream(f).pipe(res);
    }).listen(port, () => ok(s));
  });
}

// every visible text on the page, for the leak check
const visibleText = (p) => p.evaluate(() => [...document.querySelectorAll("body *")].filter((e) => e.childElementCount === 0 && e.innerText?.trim() && e.getBoundingClientRect().width > 0 && e.checkVisibility()).map((e) => e.innerText.trim()).join("\n") + "\n" + [...document.querySelectorAll("input,textarea")].map((e) => `${e.value} ${e.placeholder}`).join("\n"));
const images = (p) => p.evaluate(() => [...document.querySelectorAll("img")].filter((e) => e.checkVisibility()).map((e) => e.currentSrc || e.src).concat([...document.querySelectorAll("[style*='background-image']")].map((e) => e.style.backgroundImage)));

async function context(browser, base, dark) {
  const ctx = await browser.newContext({ viewport: { width: 360, height: 640 }, deviceScaleFactor: 3, baseURL: base, colorScheme: dark ? "dark" : "light", reducedMotion: "reduce" });
  await ctx.route(/^https?:\/\/(?!localhost)/, (r) => r.abort());
  const who = { persona: "owner", company: "demo" };
  await install(ctx, SEEN, who);
  // the runner's own sign-in answers carry the test company's person names: the demo person instead (`fixture`)
  await ctx.route("**/api/owner-app/v1/phone/open", (r) => r.fulfill({ status: 200, headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" }, contentType: "application/json", body: JSON.stringify({ token: "sample.token", person: { name: "Demo Owner", owner: true } }) }));
  await ctx.route("**/api/auth/**", (r) => (r.request().method() === "OPTIONS" ? r.fulfill({ status: 204, headers: CORS }) : r.fulfill({ status: 200, headers: CORS, contentType: "application/json", body: JSON.stringify({ token: "sample.token", user: { id: "u", name: "Demo Owner", is_owner: true }, company: { id: "c", name: "Demo Builders Pvt Ltd", code: CODE }, company_code: CODE, status: "approved" }) })));
  return ctx;
}
const CORS = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*" };

async function signIn(p, brand) {
  await p.goto("/", { waitUntil: "domcontentloaded" });
  await p.evaluate(([code, phone]) => sessionStorage.setItem("sign_in", JSON.stringify({ code, phone })), [CODE, PHONE]);
  await p.reload();
  if (brand === "dharm") {
    await expect(p.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 60000 });
    await p.mouse.move(180, 300); await p.mouse.down(); await p.waitForTimeout(2300); await p.mouse.up();
  }
  await expect(p.getByTestId("keypad-key-4")).toBeVisible({ timeout: 30000 });
  for (const d of "4643") await p.getByTestId("keypad-key-" + d).click();
  await expect(p.getByTestId("home")).toBeVisible({ timeout: 40000 });
  await p.waitForTimeout(2500);
}
const nav = (p, to) => p.evaluate((x) => { history.pushState({}, "", x); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, to);
const V = (p, id) => p.locator(`[data-testid="${id}"]:visible`).first();

const SHOTS = [
  ["01-welcome", null],
  ["02-home-naye", async (p) => { await p.locator('[data-testid="naye"]').scrollIntoViewIfNeeded(); await p.waitForTimeout(600); const y = (await p.locator('[data-testid="naye"]').boundingBox()).y; await p.mouse.move(180, 400); await p.mouse.wheel(0, y - 110); await p.waitForTimeout(1500); }],
  ["03-report-dikhao", async (p) => { await nav(p, "/report/expense.summary"); await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 30000 }); await p.waitForTimeout(1500); }],
  ["04-register-sticky", async (p) => { await nav(p, "/home"); await p.waitForTimeout(800); await nav(p, "/report/register.payments"); await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 30000 }); await p.waitForTimeout(1200); await p.mouse.move(180, 420); for (let i = 0; i < 4; i++) { await p.mouse.wheel(0, 260); await p.waitForTimeout(250); } await p.waitForTimeout(1500); }],
  ["05-checking", async (p) => { await nav(p, "/checking"); await expect(V(p, "checking-card-0")).toBeVisible({ timeout: 30000 }); await p.waitForTimeout(1500); }],
  ["06-entry-sheet", async (p) => { await V(p, "checking-card-0").click(); await p.waitForTimeout(4500); }],
  ["07-check-everything", async (p) => {
    await p.keyboard.press("Escape"); await p.waitForTimeout(800);
    // `fixture`: the job shown while it runs (37 of 118 reports read), so the progress is in the picture
    const job = { job: { id: "demo-check", kind: "check", status: "running", done: 37, total: 118, result: null, file: null, error: null } };
    await p.route(/\/api\/owner-app\/v1\/jobs\/(check|demo-check)$/, (r) => r.fulfill({ status: 200, headers: { "Access-Control-Allow-Origin": "*" }, contentType: "application/json", body: JSON.stringify(job) }));
    await nav(p, "/all-reports"); await expect(V(p, "all-reports-check-all")).toBeVisible({ timeout: 20000 }); await p.waitForTimeout(800);
    await V(p, "all-reports-check-all").click(); await expect(V(p, "check-all-progress")).toBeVisible({ timeout: 15000 }); await p.waitForTimeout(1500);
  }],
  ["08-settings", async (p) => { await p.keyboard.press("Escape"); await p.waitForTimeout(600); await nav(p, "/profile"); await expect(V(p, "settings")).toBeVisible({ timeout: 20000 }); await p.waitForTimeout(1500); }],
];
const DARK = ["02-home-naye", "04-register-sticky"];

const LEAKS = [["test company code", /ST7301/i], ["test company name", /Step\s*One|Test Co\b/i], ["test person", /Step\s*1|Step1|Step Checker|S1 Site/i], ["test tag", /\bTEST\b|S4T\d|T2T\d|L47\d{4}/], ["phone number", /(?<![\d₹,.])(?:\+91[- ]?)?[6-9]\d{9}(?!\d)/g]];

const SEEN = [];
const browser = await chromium.launch({ executablePath: EXE });
for (const [i, brand] of want.entries()) {
  const dir = path.join(ROOT, "store", brand);
  fs.mkdirSync(dir, { recursive: true });
  const server = await serve(BUILDS[brand], 8710 + i);
  const base = `http://localhost:${8710 + i}`;
  const report = {};
  for (const dark of [false, true]) {
    const ctx = await context(browser, base, dark);
    const p = await ctx.newPage();
    p.setDefaultTimeout(30000);
    // Welcome: signed out (ContractPe: the front; धर्म: the long press on Darshan opens it)
    if (!dark) {
      await p.goto("/", { waitUntil: "domcontentloaded" });
      if (brand === "dharm") { await expect(p.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 60000 }); await p.waitForTimeout(800); await p.mouse.move(180, 300); await p.mouse.down(); await p.waitForTimeout(2300); await p.mouse.up(); }
      await expect(V(p, "welcome")).toBeVisible({ timeout: 30000 }); await p.waitForTimeout(1500);
      await shot(p, dir, "01-welcome-light", report, brand);
    }
    await signIn(p, brand);
    for (const [name, go] of SHOTS.slice(1)) {
      if (dark && !DARK.includes(name)) continue;
      try { await go(p); await shot(p, dir, `${name}-${dark ? "dark" : "light"}`, report, brand); }
      catch (e) { report[`${name}-${dark ? "dark" : "light"}`] = { error: String(e.message).split("\n")[0] }; console.log(brand, name, "MISS", String(e.message).split("\n")[0]); }
    }
    await ctx.close();
  }
  if (process.env.SEEN) console.log([...new Set(SEEN)].join("\n"));
  fs.writeFileSync(path.join(dir, "leak-check.json"), JSON.stringify(report, null, 1));
  server.close();
}
await browser.close();

async function shot(p, dir, name, report, brand) {
  await p.screenshot({ path: path.join(dir, `${name}.png`) });
  const text = await visibleText(p);
  const imgs = await images(p);
  const hits = LEAKS.flatMap(([what, re]) => [...text.matchAll(new RegExp(re.source, re.flags.includes("g") ? re.flags : re.flags + "g"))].map((m) => `${what}: "${m[0]}"`));
  // the deity: the Darshan photos (and only they) are the front photos of the धर्म brand
  const deity = imgs.filter((s) => /darshan|deity|front-?photo|photo-?0\d/i.test(s));
  if (brand === "contractpe" && deity.length) hits.push(`deity image: ${deity.join(", ")}`);
  report[name] = { leaks: hits, texts: text.split("\n").length, images: imgs.length, deityImages: deity.length };
  console.log(brand, name, hits.length ? `LEAK ${hits.join("; ")}` : "clean", `(texts ${text.split("\n").length}, images ${imgs.length})`);
}
