// Offline regression: replay the saved checks (/app/.emergent/scripts/checks, read only) against the sample answers.
// Never calls the preview test website: checks that talk to it directly (request fixture / its host) are listed, not run.
// usage: node scripts/offline-checks/run.mjs [name-substring ...]   (results → /tmp/offline-checks.json)
import { Buffer } from "node:buffer";
import fs from "node:fs";
import { createRequire } from "node:module";
import { fromSnapshot, pick } from "./samples.mjs";

const require = createRequire("/usr/lib/node_modules/");
const { chromium, expect } = require("@playwright/test");

const DIR = "/app/.emergent/scripts/checks/";
const SHOTS = "/tmp/offline-shots/";
export const EXE = fs.readdirSync("/pw-browsers").filter((d) => d.startsWith("chromium_headless_shell-")).sort().reverse()
  .flatMap((d) => ["chrome-headless-shell-linux-arm64", "chrome-linux", "chrome-headless-shell-linux64"].map((x) => `/pw-browsers/${d}/${x}/${x === "chrome-linux" ? "headless_shell" : "chrome-headless-shell"}`))
  .find((p) => fs.existsSync(p));
const H = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*" };
const OWNER = "9111107301";
const PERSONA = { "9111107301": "owner", "9111107302": "supervisor", "9111107303": "checker", "9111107304": "checker" };
// (phones of the preview test people; they are in the saved checks themselves)
const READ_POSTS = new Set(["/universal/estimate"]);
const NEEDS_SITE = /\brequest\.(get|post|put|delete|fetch)\(|construction-books/;
// REQ-702: checks that need an answer that is neither recorded nor fixture-able from the guide → `live only` (not run).
const W = "calls the website itself (request fixture: link codes, unlink, row stamps)";
const P24 = "Phase 24 sync journey: opens the website itself and writes test data (live window only)";
const LIVE_ONLY = {
  "p62-live-site-403-fu1750-viewer": "signs in to FU1750 (read-only viewer) live; the snapshot is ST7301's",
  "p62-live-category-kharch-picker-wa2606": "signs in to WA2606 and opens its live Category Kharch picker; the snapshot is ST7301's",
  "p37-live-cleanup-links": "calls the website itself (GET /api/owner-app-links + unlink) to clean up phones",
  "p62-live-wallet-day-label-wa2606": "signs in to WA2606 and reads its live Category Kharch → wallet ledger of one day; the snapshot is ST7301's",
  "p62-live-ck-reverse-asli-wa2606": "signs in to WA2606 and reads its live Category Kharch (REV00040); the snapshot is ST7301's (the same flow runs offline in scripts/p62 on the recorded WA2606 entries)",
  "p37-live-dikhao-carry-check": "calls the website itself (request fixture) to compare a view's answer",
  "p37-live-settings-guide-version": "reads the website's own /version (request fixture) to compare with Settings",
  "door-open-errors-and-away": W, "link-and-open-pin": W, "p26-linkcode-path-session-rules": W, "p27-darshan-glass-keypad-link": W,
  "p8-keypad-link-privacy-fontscale": W, "settings-unlink-no-yes": W, "website-unlink-returns-darshan": W,
  "p7-item-409-then-status-fresh": W, "p7-item-add-resend-change-409-band": W,
  "p23-checking-decision-intercepts-offline-photos": "needs the website's POST /open review session (can_decide + clock); /open is never recorded",
  "p23-checking-ring-check-flag-own": "names Kiraya entry KR00063, not in the recorded Checking lists",
  "p23-checking-list-switch-chips-paging": "compares the shown totals with fresh website reads across tabs",
  "p23-report-check-errors-unknown-block": "needs the website's /check answers for registers asked with the check's filters (not recorded)",
  "p4-dates-400-and-drill-params": "asserts the website's own 400 line for reversed dates (not recorded, not in the guide verbatim)",
  "p4-memory-cleared-after-away": "the applied-filter chip comes from the website's answer to a site-filtered ask (not recorded)",
  "p4-party-dues-reset-concurrent-choices": "the applied-filter chip comes from the website's answer to a site-filtered ask (not recorded)",
  "p6-prepare-outline-chapter-files": "book preparation job (POST + job progress) is never recorded",
  "p6-subcontract-file-block": "downloads a PDF (binaries are not recorded)",
  "p7-item-band-chalu": "asserts the website's answer to a master status write",
  "p7-plus-unit-add-nostatus-delete": "asserts the website's answers to a master add / delete",
  "p7-party-bank-account-add": "asserts the website's answer to a bank-account add",
  "p8-409-back-fresh-stamp": "asserts the website's 409 on a stale row stamp and its fresh row",
  // Phase 24 website ↔ app sync journeys: the website's own pages + real writes on test data, so never offline (Phase 25)
  "jrn240-app-signin-web-company": P24,
  "jrn240-web-signup-company": P24,
  "jrn241-web-login-app-company": P24,
  "jrn242-app-join-web-company": P24,
  "jrn242-app-signin-approved-join": P24,
  "jrn242-web-approve-join": P24,
  "jrn243-app-flag-web-sees": P24,
  "jrn243-app-sees-web-decision": P24,
  "jrn243-web-decide-app-sees": P24,
  "jrn244-app-master-add": P24,
  "jrn244-app-sees-edit-bands": P24,
  "jrn244-web-sees-edits-party": P24,
  "jrn245-app-signout-web-asks-login": P24,
  "jrn245-web-logout-app-darshan": P24,
  "jrn246-app-closed-signin-refused": P24,
  "jrn246-app-join-asks-close": P24,
  "jrn246-web-approve-close": P24,
};
const MINE = /\/api\/(auth|owner-app\/v1)\//;

// A check's own page.route handlers: `route.continue()` / `route.fetch()` would go to the (down) website, so for the app's
// own addresses they go to the sample answers instead (continue → fallback to the sample route; fetch → the sample answer).
function wrapRoutes(page, who) {
  const route0 = page.route.bind(page);
  const unroute0 = page.unroute.bind(page);
  const wraps = new Map();
  const fakeFetch = (req) => {
    const pq = req.url().split("/api/owner-app/v1")[1] ?? "";
    const path = pq.split("?")[0];
    const snap = req.method() === "GET" ? fromSnapshot(who.company ?? "ST7301", who.persona, pq) : null;
    const data = snap ? snap.body : pick(path, who.persona);
    const status = snap ? snap.status : data ? 200 : 404;
    const body = JSON.stringify(data ?? { detail: "Not found" });
    return { __fake: true, status: () => status, ok: () => status < 400, headers: () => ({ "content-type": "application/json" }), json: async () => JSON.parse(body), text: async () => body, body: async () => Buffer.from(body) };
  };
  page.route = (url, handler, opts) => {
    const w = (route, req) => handler(new Proxy(route, {
      get(t, k) {
        const mine = MINE.test(t.request().url());
        if (mine && k === "continue") return (o) => t.fallback(o);
        if (mine && k === "fetch") return async () => fakeFetch(t.request());
        if (k === "fulfill") return (o = {}) => {
          if (!o.response?.__fake) return t.fulfill(o);
          const { response, ...rest } = o;
          return t.fulfill({ status: response.status(), headers: H, contentType: "application/json", ...rest });
        };
        const v = t[k];
        return typeof v === "function" ? v.bind(t) : v;
      },
    }), req);
    wraps.set(handler, w);
    return route0(url, w, opts);
  };
  page.unroute = (url, handler) => unroute0(url, handler ? (wraps.get(handler) ?? handler) : undefined);
}

const want = process.argv.slice(2);
const names = fs.readdirSync(DIR).filter((f) => f.endsWith(".mjs")).map((f) => f.slice(0, -4))
  .filter((n) => !want.length || want.some((w) => n.includes(w)));

// `fixture` (Phase 30 pocket 18-20): a master list answer built from the recorded pages of that master (guide
// 02-MASTERS / pipeline §masters: {master, rows, next, total, can}); search `q` filters the recorded rows by name. Rows the
// saved checks name by id and that sit past the recorded first pages are added in the recorded row shape, marked
// `_fixture`. Nothing here is sent anywhere.
const FIXTURE_ROWS = {
  item: [["3a2012b9-7bac-4bc6-8204-d01155f87c9e", "TEST E2E 0802"]],
  unit: [["bc1e05e5-bbd7-45ca-ab34-db80dae1dbaf", "TEST E2E 0805u"]],
  party: [["885c125c-6a4c-4102-8aec-65bf099deb02", "TEST A1 2391ce"]],
};
function mastersList(who, pq) {
  const m = pq.match(/^\/masters\/([a-z-]+)(\?.*)?$/);
  if (!m) return null;
  const key = m[1];
  const q = new URLSearchParams(m[2] ?? "");
  const pages = [`/masters/${key}?limit=200`, `/masters/${key}?limit=50`].map((x) => fromSnapshot(who.company ?? "ST7301", who.persona, x)).filter((x) => x?.status === 200);
  if (!pages.length) return null;
  const base = pages[0].body;
  const byId = new Map();
  for (const pg of pages) for (const r of pg.body.rows ?? []) byId.set(r.id, r);
  const shape = (base.rows ?? [])[0] ?? {};
  const extra = (FIXTURE_ROWS[key] ?? []).filter(([id]) => !byId.has(id))
    .map(([id, name]) => ({ ...shape, id, name, name_lower: name.toLowerCase(), status: "active", _fixture: "Phase 30: recorded row shape, id from the saved checks" }));
  let rows = [...extra, ...byId.values()];
  const word = (q.get("q") ?? q.get("search") ?? "").toLowerCase();
  if (word) rows = rows.filter((r) => String(r.name_lower ?? r.name ?? "").toLowerCase().includes(word));
  if (q.get("status")) rows = rows.filter((r) => r.status === q.get("status"));
  const limit = Number(q.get("limit") ?? 50);
  const at = Number(String(q.get("cursor") ?? "fx:0").replace("fx:", "")) || 0;
  const next = at + limit < rows.length ? `fx:${at + limit}` : null;
  return { ...base, rows: rows.slice(at, at + limit), next, total: rows.length };
}

// `fixture` (Phase 30): a list search the recording does not have (`/lists/<list>?search=<word>`) is the recorded
// unfiltered list (`?search=&limit=50`, pipeline §lists {items:[{id, name, …}]}) filtered by name, the way the website does.
function listSearch(who, pq) {
  const m = pq.match(/^\/lists\/([^/?]+)\?(.*)$/);
  if (!m) return null;
  const q = new URLSearchParams(m[2]);
  const word = (q.get("search") ?? "").toLowerCase();
  if (!word || fromSnapshot(who.company ?? "ST7301", who.persona, pq)) return null;
  const all = fromSnapshot(who.company ?? "ST7301", who.persona, `/lists/${m[1]}?search=&limit=50`);
  if (all?.status !== 200) return null;
  const items = (all.body.items ?? []).filter((x) => `${x.name ?? ""} ${x.label ?? ""} ${x.code ?? ""}`.toLowerCase().includes(word));
  return { ...all.body, items, total: items.length, _fixture: "Phase 30: recorded list filtered by search" };
}

export async function install(context, seen, who) {
  await context.route(/construction-books|\/api\/(?!auth|owner-app)/, (r) => r.abort());
  await context.route("**/api/auth/**", async (route) => {
    if (route.request().method() === "OPTIONS") return route.fulfill({ status: 204, headers: H });
    const body = route.request().postDataJSON() ?? {};
    const phone = String(body.phone ?? "");
    const company = String(body.company_code ?? "ST7301").toUpperCase();
    // `fixture`: the Phase 26 join request that the ST7301 Owner rejected (test_credentials: "TEST APP Join 1955") answers
    // sign-in with 403 "Your account has been rejected" (seen live, 2026-12-14)
    if (phone === "7150160437") return route.fulfill({ status: 403, headers: H, contentType: "application/json", body: JSON.stringify({ detail: "Your account has been rejected" }) });
    const owner = phone === OWNER || route.request().url().includes("/signup/") || (company !== "ST7301" && !PERSONA[phone]);
    if (phone) who.persona = owner ? "owner" : (PERSONA[phone] ?? "supervisor");
    if (body.company_code) who.company = String(body.company_code).toUpperCase();
    return route.fulfill({ status: 200, headers: H, contentType: "application/json", body: JSON.stringify({
      token: "sample.token", user: { id: "u", name: owner ? "Step1 Owner" : "Sample Person", is_owner: owner },
      company: { id: "c", name: "Sample Co", code: body.company_code ?? "ST7301" }, company_code: body.company_code ?? "AB1234", status: "pending" }) });
  });
  await context.route("**/api/owner-app/v1/**", async (route) => {
    const req = route.request();
    if (req.method() === "OPTIONS") return route.fulfill({ status: 204, headers: H });
    const path = req.url().split("/api/owner-app/v1")[1].split("?")[0];
    const j = (o, status = 200) => route.fulfill({ status, headers: H, contentType: "application/json", body: JSON.stringify(o) });
    if (path === "/phone/link") return j({ device_key: "sample-device-key" });
    if (path === "/phone/open") return j({ token: "sample.token", person: { name: who.persona === "owner" ? "Step1 Owner" : "Sample Person", owner: who.persona === "owner" } });
    // Phase 56 (5.4 §1): Check everything is a job that only reads: answered at once as a done job whose `result` is
    // this person's recorded GET /check answer (the same lines the website's job gives back).
    if (path === "/jobs/check" || path === "/jobs/sample-check") {
      const rec = fromSnapshot(who.company ?? "ST7301", who.persona, "/check");
      const result = rec?.status === 200 ? rec.body : { ok: true, nothing_to_check: true, reports: [] };
      const n = Array.isArray(result.reports) ? result.reports.length : 0;
      return j({ job: { id: "sample-check", kind: "check", status: "done", done: n, total: n, result, file: null, error: null, _sample: "Phase 56: recorded /check as a done job" } });
    }
    // Opening a Checking entry is a POST that only reads (starts the review clock): answered from the sample.
    if (req.method() !== "GET" && !READ_POSTS.has(path) && !/^\/checking\/[^/]+\/[^/]+\/open$/.test(path)) return j({ detail: "Sample mode: not sent" }, 403);
    if (req.method() === "GET") {
      const ml = mastersList(who, req.url().split("/api/owner-app/v1")[1]) ?? listSearch(who, req.url().split("/api/owner-app/v1")[1]);
      if (ml) return j(ml);
      const pq = req.url().split("/api/owner-app/v1")[1];
      const snap = fromSnapshot(who.company ?? "ST7301", who.persona, pq);
      if (snap) {
        seen.push("SNAP " + path);
        // a network-like delay: a check that clicks and then starts waitForResponse must not miss an instant answer
        await new Promise((r) => setTimeout(r, Number(process.env.SNAP_DELAY_MS ?? 250)));
        const { "content-type": _ct, ...rest } = snap.headers;
        return route.fulfill({ status: snap.status, headers: { ...H, ...rest }, contentType: "application/json", body: JSON.stringify(snap.body) });
      }
    }
    const opening = path.match(/^\/checking\/([^/]+)\/([^/]+)\/open$/);
    if (opening) {
      // POST /open is never recorded (it starts a review on the website): the recorded entry, with the review clock of a
      // recorded /open answer
      const snap = fromSnapshot(who.company ?? "ST7301", who.persona, `/checking/${opening[1]}/${opening[2]}`);
      if (snap?.status === 200) {
        const clock = pick(path, who.persona) ?? {};
        return j({ ...snap.body, min_review_seconds: clock.min_review_seconds ?? 30, remaining_seconds: clock.remaining_seconds ?? clock.min_review_seconds ?? 30, session_id: clock.session_id ?? "offline" });
      }
    }
    if (/\/(thumb|original)$/.test(path)) return route.fulfill({ status: 200, headers: H, contentType: "image/webp", body: fs.readFileSync(new URL("./recorded/photo.webp", import.meta.url)) });
    const d = pick(path, who.persona);
    seen.push(d ? path : "MISSED " + path);
    return d ? j(d) : j({ detail: "Not found" }, 404);
  });
}

async function one(browser, name) {
  const body = fs.readFileSync(DIR + name + ".mjs", "utf8");
  if (LIVE_ONLY[name]) return { name, result: "live-only", why: LIVE_ONLY[name] };
  if (NEEDS_SITE.test(body)) return { name, result: "needs-website", why: body.match(NEEDS_SITE)[0] };
  const meta = JSON.parse(fs.readFileSync(DIR + name + ".meta.json", "utf8"));
  const context = await browser.newContext({ viewport: meta.viewport ?? { width: 390, height: 844 }, baseURL: meta.url });
  const page = await context.newPage();
  page.setDefaultTimeout(30000);
  const seen = [];
  const logs = [];
  page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") logs.push(m.text().slice(0, 160)); });
  const who = { persona: "owner", company: "ST7301" };
  await install(context, seen, who);
  wrapRoutes(page, who);
  // The checks save shots under /app/e1_test_reports: offline (sample) shots go to the test-side folder instead, so the
  // real-data shots there are never overwritten.
  const shot0 = page.screenshot.bind(page);
  page.screenshot = (o = {}) => shot0(o.path ? { ...o, path: SHOTS + name + "-" + o.path.split("/").pop() } : o);
  const t0 = Date.now();
  try {
    await page.goto(meta.url, { waitUntil: "domcontentloaded", timeout: 90000 });
    // The harness helper the checks use: shot(name) → a screenshot (test-side folder).
    fs.mkdirSync(SHOTS, { recursive: true });
    const shot = (n) => page.screenshot({ path: `${SHOTS}${name}-${n}.png` });
    const run = new (Object.getPrototypeOf(async () => {}).constructor)("page", "expect", "context", "shot", body);
    await Promise.race([run(page, expect, context, shot), new Promise((_, no) => setTimeout(() => no(new Error("check took over 240 s")), 240000))]);
    return { name, result: "PASS", ms: Date.now() - t0, missed: [...new Set(seen.filter((s) => s.startsWith("MISSED")))] };
  } catch (e) {
    return { name, result: "FAIL", ms: Date.now() - t0, error: String(e.message ?? e).split("\n").slice(0, 4).join(" | ").slice(0, 400), missed: [...new Set(seen.filter((s) => s.startsWith("MISSED")))], logs: [...new Set(logs)].slice(0, 4) };
  } finally {
    await context.close();
  }
}

// RIG_ONLY=1: import install()/EXE for the test-side audits (scripts/a11y, scripts/speed) without running the suite.
if (!process.env.RIG_ONLY) {
const browser = await chromium.launch({ executablePath: EXE });
const out = [];
const queue = [...names];
const lanes = Number(process.env.LANES ?? 3);
await Promise.all(Array.from({ length: lanes }, async () => {
  while (queue.length) {
    const n = queue.shift();
    const r = await one(browser, n);
    out.push(r);
    console.log(r.result.padEnd(14), n, r.error ? "— " + r.error.slice(0, 220) : "", r.missed?.length ? " missed:" + r.missed.join(",") : "");
  }
}));
await browser.close();
fs.writeFileSync(process.env.OUT ?? "/tmp/offline-checks.json", JSON.stringify(out.sort((a, b) => a.name.localeCompare(b.name)), null, 1));
const count = (k) => out.filter((r) => r.result === k).length;
console.log(`PASS ${count("PASS")}  FAIL ${count("FAIL")}  live-only ${count("live-only")}  needs-website ${count("needs-website")}  of ${out.length}`);
}
