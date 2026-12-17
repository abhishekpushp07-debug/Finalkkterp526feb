// Phase 56 pocket 18 + 20 + 21: offline checks for guides 5.3.0 + 5.4.0 (no website). Answers: the snapshot (recorded under
// 5.4.x in pocket 17) and labelled fixtures from the 5.4.0 samples. Shots: look/p56/{light,dark}/<name>.png.
// usage: node scripts/p56/p56.mjs [only-substring] → /tmp/p56/offline.json
import fs from "node:fs";
import { expect, fromSnapshot, open, V } from "../checking/rig55.mjs";

const ONLY = process.argv[2] ?? "";
const R = [];
const note = (name, pass, detail = "") => {
  R.push({ name, pass: !!pass, detail: String(detail).slice(0, 300) });
  console.log(`${pass ? "PASS" : "FAIL"}  ${name}${detail ? "  — " + String(detail).slice(0, 200) : ""}`);
};
const SAMPLES = "/app/mobile/.snapshot/guide/5.3.0/g/dharm-app-guide-5.4.0/samples/";
const sample = (f) => JSON.parse(fs.readFileSync(SAMPLES + f, "utf8"));
const H = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*" };
const J = (o, status = 200) => ({ status, headers: H, contentType: "application/json", body: JSON.stringify(o) });
const nav = (page, p) => page.evaluate((x) => { history.pushState({}, "", x); dispatchEvent(new PopStateEvent("popstate")); }, p);
const shot = async (page, dark, name) => {
  const dir = `/app/mobile/look/p56/${dark ? "dark" : "light"}`;
  fs.mkdirSync(dir, { recursive: true });
  await page.screenshot({ path: `${dir}/${name}.png` });
};
const txt = async (page, id) => ((await V(page, id).count()) ? (await V(page, id).innerText()).trim() : "");
const ver = fromSnapshot("ST7301", "owner", "/version").body;
const cat = fromSnapshot("ST7301", "owner", "/catalog").body;
const jobs = sample("jobs.check.json");
const acct = sample("account.close.json");
const route = (page, re, fn) => page.route(re, (r) => (r.request().method() === "OPTIONS" ? r.fulfill({ status: 204, headers: H }) : fn(r)));

const CASES = {
  // D-45 + D-53: wallet ledger from the 5.4 recording
  async above(page, dark) {
    await nav(page, "/report/wallet-ledger?p=" + encodeURIComponent(JSON.stringify({ wallet: "6a1cab7b-4948-4cc7-8121-d01a2a8f6c70" })));
    await expect(V(page, "row-b-1-r0")).toBeVisible({ timeout: 20000 });
    const t = await V(page, "row-b-1-r0").innerText();
    note(`${dark ? "dark " : ""}above: name bold + narration below, no Narration line`, t.includes("Kisko / kisse: TEST P9 P2 Supplier") && t.includes("P2 collection P2R00003/2026-27") && !t.includes("Narration:") && (await V(page, "row-b-1-r0-name-below").count()) === 1, t.replace(/\n/g, " | "));
    note(`${dark ? "dark " : ""}rejected row: credit / debit empty as sent`, (await V(page, "row-b-1-r0-amount").innerText()).trim() === "—" && t.includes("Gaya (debit): —"));
    await shot(page, dark, "above-wallet-ledger");
  },
  // D-46: late tag on the card and in the sheet (Checking cards of the 5.4 recording)
  async late(page, dark) {
    await nav(page, "/checking");
    await expect(page.locator('[data-testid$="-late"]:visible').first()).toBeVisible({ timeout: 20000 });
    const tag = page.locator('[data-testid$="-late"]:visible').first();
    const line = (await tag.innerText()).trim();
    note(`${dark ? "dark " : ""}late tag text · India time`, /^\d+ din baad likhi · \d{1,2} [A-Z][a-z]{2}, \d{1,2}:\d{2} (am|pm)$/.test(line), line);
    const lbl = await tag.getAttribute("aria-label");
    note(`${dark ? "dark " : ""}late tag has an accessible label`, lbl === line, lbl);
    await shot(page, dark, "late-card");
    const id = (await tag.getAttribute("data-testid")).replace(/-late$/, "");
    await V(page, id).click();
    await expect(V(page, "entry-sheet-late")).toBeVisible({ timeout: 15000 });
    await page.waitForTimeout(1200);
    note(`${dark ? "dark " : ""}late tag in the sheet = card`, (await txt(page, "entry-sheet-late")) === line);
    await shot(page, dark, "late-sheet");
  },
  // D-47: Check everything job: queued → running → done (sample result), paused while hidden
  async jobs(page, dark) {
    let n = 0;
    const polls = [];
    await route(page, /\/owner-app\/v1\/jobs\/check$/, (r) => r.fulfill(J({ ...jobs.start, _fixture: "p56 jobs.check start" })));
    await route(page, /\/owner-app\/v1\/jobs\/(?!check$)[^/]+$/, (r) => {
      polls.push(Date.now());
      n += 1;
      return r.fulfill(J(n < 4 ? { job: { ...jobs.start.job, status: "running", done: n === 1 ? 0 : 1, total: 2 } } : { job: { ...jobs.done.job, done: 2 } }));
    });
    await nav(page, "/all-reports");
    await V(page, "all-reports-check-all").click();
    await expect(V(page, "check-all-progress")).toBeVisible({ timeout: 15000 });
    await page.waitForTimeout(3500);
    note(`${dark ? "dark " : ""}jobs: progress done / total`, /^\d \/ 2$/.test(await txt(page, "check-all-count")), await txt(page, "check-all-count"));
    await shot(page, dark, "jobs-progress");
    if (!dark) {
      const before = polls.length;
      await page.evaluate(() => { Object.defineProperty(document, "visibilityState", { configurable: true, get: () => "hidden" }); document.dispatchEvent(new Event("visibilitychange")); });
      await page.waitForTimeout(7000);
      const during = polls.length - before;
      await page.evaluate(() => { Object.defineProperty(document, "visibilityState", { configurable: true, get: () => "visible" }); document.dispatchEvent(new Event("visibilitychange")); });
      await page.waitForTimeout(800);
      note("jobs: no poll while hidden, one at once on return", during === 0 && polls.length > before, `during=${during} after=${polls.length - before}`);
    }
    await expect(V(page, "check-all-report-checking")).toBeVisible({ timeout: 20000 });
    note(`${dark ? "dark " : ""}jobs: done → the result drawn as the old /check sheet`, (await txt(page, "check-all-report-checking")).includes("OK"));
    const gaps = polls.slice(1).map((t, i) => t - polls[i]).filter((g) => g > 1000);
    if (!dark) note("jobs: polls about every 3 s", gaps.every((g) => g >= 2800), gaps.join(","));
    await shot(page, dark, "jobs-done");
  },
  async jobsFailed(page) {
    await route(page, /\/owner-app\/v1\/jobs\/check$/, (r) => r.fulfill(J(jobs.start)));
    await route(page, /\/owner-app\/v1\/jobs\/(?!check$)[^/]+$/, (r) => r.fulfill(J({ job: { ...jobs.start.job, status: "failed", error: "Company par doosra kaam chal raha hai (fixture 423)" } })));
    await nav(page, "/all-reports");
    await V(page, "all-reports-check-all").click();
    await expect(V(page, "check-all-failed")).toBeVisible({ timeout: 15000 });
    note("jobs: failed → the website's error line + Try again", (await txt(page, "check-all-failed-line")).includes("doosra kaam") && (await V(page, "check-all-failed-try-again").count()) === 1);
  },
  async jobs404(page) {
    await route(page, /\/owner-app\/v1\/jobs\/check$/, (r) => r.fulfill(J(jobs.start)));
    await route(page, /\/owner-app\/v1\/jobs\/(?!check$)[^/]+$/, (r) => r.fulfill(J({ detail: "Yeh kaam nahi mila (naya kaam shuru hone par purana hat jaata hai). Dobara shuru kijiye." }, 404)));
    await nav(page, "/all-reports");
    await V(page, "all-reports-check-all").click();
    await expect(V(page, "check-all-restart")).toBeVisible({ timeout: 15000 });
    note("jobs: 404 → 'Dobara shuru karo'", (await V(page, "check-all-restart").innerText()).includes("Dobara shuru karo"));
  },
  async jobs423(page) {
    await route(page, /\/owner-app\/v1\/jobs\/check$/, (r) => r.fulfill(J({ detail: "Company par abhi doosra kaam chal raha hai (fixture)" }, 423)));
    await nav(page, "/all-reports");
    await V(page, "all-reports-check-all").click();
    await expect(V(page, "check-all-failed")).toBeVisible({ timeout: 15000 });
    note("jobs: start 423 → failed with the website's line (not a hang)", (await txt(page, "check-all-failed-line")).includes("doosra kaam"));
  },
  // D-47 files: direct 413 → background job → file
  async fileJob(page, dark) {
    const asked = [];
    await route(page, /\/reports\/register\.bills\/files\/excel/, (r) => r.fulfill(J({ detail: "too big (fixture)" }, 413)));
    await route(page, /\/jobs\/files\/register\.bills\/excel/, (r) => (asked.push(r.request().url()), r.fulfill(J({ job: { ...jobs.start.job, kind: "excel", id: "f1", total: 3 } }))));
    let n = 0;
    await route(page, /\/owner-app\/v1\/jobs\/f1$/, (r) => r.fulfill(J({ job: { ...jobs.start.job, kind: "excel", id: "f1", status: ++n < 3 ? "running" : "done", done: Math.min(n, 3), total: 3 } })));
    await route(page, /\/jobs\/f1\/file$/, (r) => r.fulfill({ status: 200, headers: { ...H, "Access-Control-Expose-Headers": "Content-Disposition", "Content-Disposition": 'attachment; filename="register_bills.xlsx"' }, contentType: "application/octet-stream", body: Buffer.alloc(4096, 1) }));
    await nav(page, "/report/register.bills");
    for (let i = 0; i < 40 && !(await V(page, "report-file-excel").count()); i++) { await page.mouse.move(195, 500); await page.mouse.wheel(0, 2500); await page.waitForTimeout(300); }
    const got = page.waitForEvent("download", { timeout: 30000 }).catch(() => null);
    await V(page, "report-file-excel").click();
    await expect(V(page, "report-file-excel-job")).toBeVisible({ timeout: 15000 });
    await page.waitForTimeout(600);
    await shot(page, dark, "file-job-progress");
    const d = await got;
    note(`${dark ? "dark " : ""}files: 413 → POST /jobs/files with the screen's filters → progress → file shared`, asked.length === 1 && d && d.suggestedFilename() === "register_bills.xlsx", `${asked[0]?.split("/v1")[1]} → ${d?.suggestedFilename()}`);
  },
  // D-48: `either` (fixture: the Party Summary entry carries either = party_types / parties)
  async either(page, dark) {
    const sent = [];
    page.on("request", (r) => r.url().includes("/reports/quick.people.party-summary") && sent.push(r.url().split("/v1")[1]));
    await nav(page, "/report/quick.people.party-summary");
    await expect(V(page, "filter-panel-either")).toBeVisible({ timeout: 15000 });
    note(`${dark ? "dark " : ""}either: the filter panel opens first with 'Party type ya Party chuniye'`, (await txt(page, "filter-panel-either")) === "Party type ya Party chuniye");
    await shot(page, dark, "either-panel");
    if (dark) return;
    await V(page, "filter-apply").click();
    await page.waitForTimeout(600);
    note("either: Apply with none chosen → the line, no request", (await txt(page, "filter-panel-error-line")) === "Party type ya Party chuniye" && sent.length === 0, sent.join(" "));
    await V(page, "filter-cancel").click();
    await expect(V(page, "either-gate")).toBeVisible();
    await shot(page, dark, "either-gate");
    note("either: closed without choosing → the gate card, still no request", sent.length === 0);
    await V(page, "either-gate-pick").click();
    await V(page, "filter-party_types").click();
    await page.locator('[data-testid^="multi-picker-item-"]:visible').first().click();
    await V(page, "multi-picker-done").click();
    await V(page, "filter-apply").click();
    await page.waitForTimeout(2500);
    note("either: one chosen → the report is asked with it", sent.length >= 1 && sent.every((u) => u.includes("party_types=")), sent.join(" "));
  },
  // D-49 empty catalog (Site Supervisor, recorded under 5.4)
  async empty(page, dark) {
    const e = fromSnapshot("ST7301", "supervisor", "/catalog").body.empty;
    note(`${dark ? "dark " : ""}empty: Home shows text + fix`, (await txt(page, "home-empty-line")) === e.text && (await txt(page, "home-empty-fix")) === e.fix);
    await shot(page, dark, "empty-home");
    await nav(page, "/all-reports");
    await expect(V(page, "all-reports-none")).toBeVisible({ timeout: 15000 });
    note(`${dark ? "dark " : ""}empty: All Reports shows text + fix`, (await txt(page, "all-reports-none-line")) === e.text && (await txt(page, "all-reports-none-fix")) === e.fix);
    await shot(page, dark, "empty-all-reports");
  },
  // D-50 company name + closes_at (fixture)
  async company(page, dark) {
    note(`${dark ? "dark " : ""}company name on Home`, (await txt(page, "home-sub")).includes("Step One Test Co"));
    await expect(V(page, "home-closes")).toBeVisible({ timeout: 10000 });
    note(`${dark ? "dark " : ""}closes_at → 'Company <din> ko band hogi'`, (await txt(page, "home-closes")) === "Company 15 Jan 2027 ko band hogi", await txt(page, "home-closes"));
    await shot(page, dark, "company-closes");
  },
  // D-52 account screens
  async staffForm(page, dark) {
    await nav(page, "/account");
    await expect(V(page, "account-staff")).toBeVisible({ timeout: 15000 });
    note(`${dark ? "dark " : ""}account (staff): the website's words + PIN + reason`, (await txt(page, "account-staff-words")).startsWith("Owner ki manzoori ke baad") && (await V(page, "account-ask-pin").count()) === 1);
    await shot(page, dark, "account-staff-form");
    if (dark) return;
    await V(page, "account-ask-reason").fill("TEST reason");
    await V(page, "account-ask-pin").fill("1111");
    await V(page, "account-ask-send").click();
    await expect(V(page, "account-ask-line")).toBeVisible({ timeout: 10000 });
    note("account: wrong PIN 403 → the website line, still signed in", (await txt(page, "account-ask-line")) === "PIN galat hai (fixture 403)" && (await V(page, "account").count()) === 1);
  },
  async staffOpen(page, dark) {
    await nav(page, "/account");
    await expect(V(page, "account-open")).toBeVisible({ timeout: 15000 });
    note(`${dark ? "dark " : ""}account (staff): open request → 'Maang bheji gayi · Owner manzoor karenge' + Cancel`, (await txt(page, "account-open-line")) === "Maang bheji gayi · Owner manzoor karenge" && (await V(page, "account-cancel").count()) === 1);
    await shot(page, dark, "account-staff-open");
  },
  async ownerForm(page, dark) {
    await nav(page, "/account");
    await expect(V(page, "account-warning")).toBeVisible({ timeout: 15000 });
    note(`${dark ? "dark " : ""}account (Owner): '30 din baad poori company band hogi' + code + PIN`, (await txt(page, "account-warning")).startsWith("30 din baad poori company band hogi") && (await V(page, "account-ask-code").count()) === 1);
    await expect(V(page, "account-request-0")).toBeVisible({ timeout: 15000 });
    note(`${dark ? "dark " : ""}account (Owner): Staff ki maang with Approve / Decline`, (await txt(page, "account-request-0")).includes("TEST APP Staff (fixture)") && (await V(page, "account-request-0-approve").count()) === 1);
    await shot(page, dark, "account-owner");
    if (dark) return;
    await V(page, "account-ask-reason").fill("TEST");
    await V(page, "account-ask-pin").fill("1111");
    note("account (Owner): send stays shut until the company code is typed", (await V(page, "account-ask-send").getAttribute("aria-disabled")) === "true");
    await V(page, "account-request-0-approve").click();
    note("account (Owner): Approve asks the PIN, with the website's words", (await V(page, "account-request-0-approve-form-pin").count()) === 1 && (await txt(page, "account-request-0-words")).startsWith("Manzoor karte hi"));
    await shot(page, dark, "account-owner-approve");
  },
  async ownerOpen(page, dark) {
    await nav(page, "/account");
    await expect(V(page, "account-open")).toBeVisible({ timeout: 15000 });
    note(`${dark ? "dark " : ""}account (Owner): open → 'Company 15 Jan 2027 ko band hogi' + Cancel`, (await txt(page, "account-open-line")) === "Company 15 Jan 2027 ko band hogi" && (await V(page, "account-cancel").count()) === 1);
    await shot(page, dark, "account-owner-open");
  },
  // D-51 sign out: POST /sign-out first; failing (offline) still signs out quietly
  async signOut(page, dark, { fail } = {}) {
    const posts = [];
    await route(page, /\/owner-app\/v1\/sign-out$/, (r) => (posts.push(1), fail ? r.abort() : r.fulfill(J({ signed_out: true }))));
    await nav(page, "/profile");
    await V(page, "settings-signout").click();
    await expect(V(page, "signout-words")).toBeVisible();
    if (!fail) await shot(page, dark, "signout-sheet");
    if (dark) return;
    await V(page, "signout-yes").click();
    await expect(page.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 20000 });
    const kept = await page.evaluate(() => sessionStorage.getItem("sign_in"));
    note(`sign out${fail ? " (call fails)" : ""}: POST /sign-out sent, Darshan, remembered sign-in gone${fail ? ", nothing scary" : ""}`, posts.length === 1 && !kept && (await page.locator("text=Internet nahi hai").count()) === 0);
  },
};

const OPEN_ASK = { ...acct.after_ask.ask, closes_at: null };
const PLAN = [
  ["above", "owner", {}],
  ["late", "owner", {}],
  ["jobs", "owner", {}],
  ["jobsFailed", "owner", {}, true],
  ["jobs404", "owner", {}, true],
  ["jobs423", "owner", {}, true],
  ["fileJob", "owner", {}],
  ["either", "owner", { "/catalog": () => ({ ...cat, _fixture: "p56 either", groups: cat.groups.map((g) => ({ ...g, reports: g.reports.map((r) => (r.id === "quick.people.party-summary" ? { ...r, either: ["party_types", "parties"] } : r)) })) }) }],
  ["empty", "supervisor", {}],
  ["company", "owner", { "/version": () => ({ ...ver, company: { ...ver.company, closes_at: "2027-01-15T00:00:00+05:30" } }) }],
  ["staffForm", "checker", { "/account/close": () => ({ ...acct.none, company: ver.company }), "POST /account/close": () => [{ detail: "PIN galat hai (fixture 403)" }, 403] }],
  ["staffOpen", "checker", { "/account/close": () => ({ ...acct.after_ask, ask: OPEN_ASK, company: ver.company }) }],
  ["ownerForm", "owner", { "/account/close": () => ({ ...acct.none, owner: true, company: ver.company }), "/account/close/requests": () => ({ asks: [{ ...OPEN_ASK, id: "fx1", user_name: "TEST APP Staff (fixture)", reason: "Naukri chhod di" }] }) }],
  ["ownerOpen", "owner", { "/account/close": () => ({ ...acct.none, owner: true, ask: { ...OPEN_ASK, kind: "owner", closes_at: "2027-01-15T00:00:00+05:30" }, company: { ...ver.company, closes_at: "2027-01-15T00:00:00+05:30" } }), "/account/close/requests": () => ({ asks: [] }) }],
  ["signOut", "owner", {}],
  ["signOut", "owner", {}, true, { fail: true }],
];

for (const [name, persona, fx, lightOnly, arg] of PLAN) {
  if (ONLY && !name.includes(ONLY)) continue;
  for (const dark of lightOnly ? [false] : [false, true]) {
    let opened;
    try {
      opened = await open({
        persona,
        dark,
        prep: async (pg) => {
          for (const [k, fn] of Object.entries(fx)) {
            const [method, path] = k.includes(" ") ? k.split(" ") : ["GET", k];
            await route(pg, new RegExp(`/owner-app/v1${path.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&")}$`), (r) => {
              if (r.request().method() !== method) return r.fallback();
              const out = fn();
              return r.fulfill(Array.isArray(out) ? J(out[0], out[1]) : J(out));
            });
          }
        },
      });
      await opened.page.waitForTimeout(1500);
      await CASES[name](opened.page, dark, arg);
      if (opened.errors.length) note(`${dark ? "dark " : ""}${name}: no page errors`, false, opened.errors.join(" | "));
    } catch (e) {
      note(`${dark ? "dark " : ""}${name}`, false, String(e.message ?? e).split("\n")[0]);
    } finally {
      await opened?.close();
    }
  }
}
fs.mkdirSync("/tmp/p56", { recursive: true });
fs.writeFileSync("/tmp/p56/offline.json", JSON.stringify(R, null, 1));
console.log(`== p56: ${R.filter((x) => x.pass).length} pass, ${R.filter((x) => !x.pass).length} fail`);
