// Live run of the `live only` saved checks (the preview website must be awake). Test-side only.
// usage: node scripts/offline-checks/live.mjs [name ...]   → /tmp/live-checks.json
// No snapshot answers here: the app talks to the website. Skipped (listed, never run): checks that make real data writes
// the check does not intercept. Every link-code check unlinks its phone; after the run every phone left linked by a check
// is unlinked (GET /api/owner-app-links → POST …/unlink) so phones are [] at the end.
import fs from "node:fs";
import { createRequire } from "node:module";

process.env.RIG_ONLY = "1";
const { EXE } = await import("./run.mjs");
const require = createRequire("/usr/lib/node_modules/");
const { chromium, expect } = require("@playwright/test");
const DIR = "/app/.emergent/scripts/checks/";
const SHOTS = "/app/mobile/scripts/offline-checks/shots-live/";
const SKIP = {
  "p7-item-409-then-status-fresh": "real PUT to a master row (request fixture), not intercepted",
  "p7-item-add-resend-change-409-band": "real PUT to a master row (request fixture), not intercepted",
  "p7-item-band-chalu": "real status changes on a master row",
  "p7-plus-unit-add-nostatus-delete": "real add + delete of a unit",
  "p7-party-bank-account-add": "real add of a bank account",
  "p23-checking-ring-check-flag-own": "real Check / Flag decisions on Kiraya entries",
  "p6-prepare-outline-chapter-files": "starts a real book job (POST /universal/prepare)",
};
const RUN = ["door-open-errors-and-away", "link-and-open-pin", "p26-linkcode-path-session-rules", "p27-darshan-glass-keypad-link", "p8-keypad-link-privacy-fontscale",
  "settings-unlink-no-yes", "website-unlink-returns-darshan", "p8-409-back-fresh-stamp", "p23-checking-decision-intercepts-offline-photos", "p23-checking-list-switch-chips-paging",
  "p23-report-check-errors-unknown-block", "p4-dates-400-and-drill-params", "p4-memory-cleared-after-away", "p4-party-dues-reset-concurrent-choices", "p6-subcontract-file-block"];
const pick = process.argv.slice(2);
const names = pick.length ? pick : RUN;
const browser = await chromium.launch({ executablePath: EXE });
const out = Object.entries(SKIP).map(([name, why]) => ({ name, result: "not run", why }));
fs.mkdirSync(SHOTS, { recursive: true });
for (const name of names) {
  const body = fs.readFileSync(DIR + name + ".mjs", "utf8");
  const meta = JSON.parse(fs.readFileSync(DIR + name + ".meta.json", "utf8"));
  const context = await browser.newContext({ viewport: meta.viewport ?? { width: 390, height: 844 }, baseURL: meta.url });
  const page = await context.newPage();
  page.setDefaultTimeout(30000);
  const shot0 = page.screenshot.bind(page);
  page.screenshot = (o = {}) => shot0(o.path ? { ...o, path: SHOTS + name + "-" + o.path.split("/").pop() } : o);
  const t0 = Date.now();
  let r;
  try {
    await page.goto(meta.url, { waitUntil: "domcontentloaded", timeout: 90000 });
    const shot = (n) => page.screenshot({ path: `${SHOTS}${name}-${n}.png` });
    const run = new (Object.getPrototypeOf(async () => {}).constructor)("page", "expect", "context", "shot", body);
    await Promise.race([run(page, expect, context, shot), new Promise((_, no) => setTimeout(() => no(new Error("check took over 300 s")), 300000))]);
    r = { name, result: "PASS", ms: Date.now() - t0 };
  } catch (e) {
    r = { name, result: "FAIL", ms: Date.now() - t0, error: String(e.message ?? e).split("\n").slice(0, 4).join(" | ").slice(0, 400) };
  }
  await context.close();
  out.push(r);
  console.log(r.result.padEnd(6), name, r.ms ?? "", r.error ?? "");
  fs.writeFileSync("/tmp/live-checks.json", JSON.stringify(out, null, 1));
  await new Promise((ok) => setTimeout(ok, 8000)); // about 10 logins a minute at most
}
await browser.close();
