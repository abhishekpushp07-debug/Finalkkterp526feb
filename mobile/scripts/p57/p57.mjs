// Phase 57 pockets 11–15 + JRN-570…573: offline checks for guide 5.5.0 (no website). Answers: the snapshot (ST7301, the
// 5.5.0 catalog and the batch-30 recordings of pocket 1). Fixtures are labelled `_fixture` and live here only (test-side).
// Shots: look/p57/{light,dark}/<name>.png. usage: node scripts/p57/p57.mjs [only-substring] → /tmp/p57/offline.json
import fs from "node:fs";
import { expect, fromSnapshot, open, V } from "../checking/rig55.mjs";

const ONLY = process.argv[2] ?? "";
const R = [];
const note = (name, pass, detail = "") => {
  R.push({ name, pass: !!pass, detail: String(detail).slice(0, 300) });
  console.log(`${pass ? "PASS" : "FAIL"}  ${name}${detail ? "  — " + String(detail).slice(0, 200) : ""}`);
};
const H = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*" };
const J = (o, status = 200) => ({ status, headers: H, contentType: "application/json", body: JSON.stringify(o) });
const nav = (page, p) => page.evaluate((x) => { history.pushState({}, "", x); dispatchEvent(new PopStateEvent("popstate")); }, p);
const shot = async (page, dark, name) => {
  const dir = `/app/mobile/look/p57/${dark ? "dark" : "light"}`;
  fs.mkdirSync(dir, { recursive: true });
  await page.screenshot({ path: `${dir}/${name}.png` });
};
const txt = async (page, id) => ((await V(page, id).count()) ? (await V(page, id).innerText()).trim() : "");
const route = (page, re, fn) => page.route(re, (r) => (r.request().method() === "OPTIONS" ? r.fulfill({ status: 204, headers: H }) : fn(r)));

const cat = fromSnapshot("ST7301", "owner", "/catalog").body; // real 5.5.0
const IDS = [...fs.readFileSync("/app/memory/product/website-batch-30.md", "utf8").matchAll(/^> \d+\. `([^`]+)`/gm)].map((m) => m[1]);
const all = cat.groups.flatMap((g) => g.reports);
const byId = new Map(all.map((r) => [r.id, r]));
const VIEWS = IDS.flatMap((id) => (byId.get(id)?.dikhao ?? []).map((v) => v.id));
const AUR = cat.naye.groups.filter((g) => g.box === "Aur kaam ki reports");
// JRN-570 fixture: today's catalog without the 30 (what a 5.4 website answers): no aur groups, no 30 in groups
const without30 = {
  ...cat,
  _fixture: "p57 catalog without the 30 (5.4 shape)",
  guide_version: "5.4.2",
  groups: cat.groups.map((g) => ({ ...g, reports: g.reports.filter((r) => !IDS.includes(r.id)) })),
  naye: { ...cat.naye, groups: cat.naye.groups.filter((g) => g.box !== "Aur kaam ki reports").map(({ box, ...g }) => g) },
};
const jobs = JSON.parse(fs.readFileSync("/app/mobile/.snapshot/guide/5.3.0/g/dharm-app-guide-5.4.0/samples/jobs.check.json", "utf8"));

const homeLines = (page) => page.$$eval('[data-testid^="naye-line-"], [data-testid^="naye-card-"]', (els) => els.map((e) => e.dataset.testid.replace(/^naye-(line|card)-/, "")));
const scrollHome = async (page) => {
  for (let i = 0; i < 40; i++) {
    await page.mouse.move(195, 500);
    await page.mouse.wheel(0, 1200);
    await page.waitForTimeout(120);
  }
};
const search = async (page, w) => {
  await V(page, "all-reports-search").fill(w);
  await page.waitForTimeout(500);
  return page.$$eval('[data-testid^="all-reports-line-"]', (els) => els.filter((e) => e.offsetParent !== null).map((e) => e.dataset.testid));
};

const CASES = {
  // JRN-570 / REQ-570: a catalog without the 30 → none of them anywhere (Home, All Reports, a direct address)
  async hidden(page) {
    await expect(V(page, "home")).toBeVisible({ timeout: 20000 });
    await scrollHome(page);
    const shown = (await homeLines(page)).filter((id) => IDS.includes(id));
    note("hidden: Home Naye section has none of the 30, no 'Aur kaam ki reports' heading", shown.length === 0 && (await page.locator('[data-testid^="naye-box-"]').count()) === 0, shown.join(","));
    await nav(page, "/all-reports");
    await expect(V(page, "all-reports-search")).toBeVisible({ timeout: 15000 });
    const found = [];
    for (const id of IDS) {
      const name = byId.get(id).name;
      const ids = await search(page, name.slice(0, 18));
      found.push(...ids.filter((t) => t.endsWith(`-${id}`)));
    }
    note("hidden: All Reports search finds none of the 30 names", found.length === 0, found.slice(0, 4).join(","));
    const asked = [];
    page.on("request", (r) => r.url().includes(`/reports/${IDS[1]}`) && asked.push(r.url()));
    await nav(page, `/report/${IDS[1]}`);
    await page.waitForTimeout(2500);
    const body = await page.locator("body").innerText();
    note("hidden: opening one by address asks nothing, draws no report, says it is not listed yet", !(await V(page, "report-list").count()) && (await V(page, "report-not-listed").count()) === 1 && !asked.length, body.slice(0, 120).replace(/\n/g, " | "));
    await shot(page, false, "not-listed");
  },
  // JRN-573 + pocket 12: Home Naye with the 30 under the website's box heading, in website-batch-30 order
  async naye30(page, dark) {
    await expect(V(page, "home")).toBeVisible({ timeout: 20000 });
    await nav(page, "/profile");
    await page.waitForTimeout(1500);
    const t0 = Date.now();
    await nav(page, "/home");
    await page.locator('[data-testid^="naye-box-"]').first().waitFor({ state: "attached", timeout: 30000 });
    const openMs = Date.now() - t0;
    await scrollHome(page);
    const order = (await homeLines(page)).filter((id) => IDS.includes(id));
    const site = AUR.flatMap((g) => g.reports.map((l) => l.report));
    note(`${dark ? "dark " : ""}naye30: 30 lines in the website's naye order`, order.length === 30 && order.join() === site.join(), `${order.length} lines; batch-30 order differs at: ${IDS.filter((id, i) => site[i] !== id).slice(0, 3).join(",")}`);
    const box = page.locator('[data-testid^="naye-box-"]');
    note(`${dark ? "dark " : ""}naye30: one 'Aur kaam ki reports' heading before the 6 groups`, (await box.count()) === 1 && (await box.first().innerText()).trim() === "Aur kaam ki reports" && (await box.first().getAttribute("data-testid")) === `naye-box-${AUR[0].key}`, await box.first().getAttribute("data-testid"));
    const lines = page.locator(site.map((id) => `[data-testid="naye-line-${id}"]`).join(","));
    const sizes = await lines.evaluateAll((els) => els.map((e) => ({ h: e.getBoundingClientRect().height, label: e.getAttribute("aria-label"), role: e.getAttribute("role") })));
    note(`${dark ? "dark " : ""}naye30: every line ≥ 44 px tall, labelled with its name, a button`, sizes.length === 30 && sizes.every((x, i) => x.h >= 44 && x.label === AUR.flatMap((g) => g.reports)[i].name && x.role === "button"), JSON.stringify(sizes.slice(0, 2)));
    await V(page, `naye-box-${AUR[0].key}`).scrollIntoViewIfNeeded();
    await shot(page, dark, "naye-aur-kaam");
    if (dark) return;
    note("naye30: Home open time with 105 reports, Profile → Home → Naye drawn (ms, recorded)", openMs < 15000, `${openMs} ms`);
    await scrollHome(page);
    await V(page, `naye-line-${IDS[29]}`).scrollIntoViewIfNeeded();
    await V(page, `naye-line-${IDS[29]}`).click();
    await expect(V(page, "report-list")).toBeVisible({ timeout: 20000 });
    note("naye30: the last line opens its report (Daily Progress)", page.url().includes(`/report/${IDS[29]}`), page.url());
  },
  // pocket 13: All Reports search over 75 + 30 (local), the time it takes
  async search(page, dark) {
    await nav(page, "/all-reports");
    await expect(V(page, "all-reports-search")).toBeVisible({ timeout: 15000 });
    const miss = [];
    let worst = 0;
    for (const id of IDS) {
      const t0 = Date.now();
      const ids = await search(page, byId.get(id).name);
      worst = Math.max(worst, Date.now() - t0 - 500);
      if (!ids.some((t) => t.endsWith(`-${id}`))) miss.push(id);
    }
    note(`${dark ? "dark " : ""}search: each of the 30 found by its name`, miss.length === 0, miss.join(","));
    const total = await search(page, "");
    note("search: the 75's lines still first (home + more), the 30 after under their groups", total.length > 0 && !total.slice(0, 20).some((t) => t.startsWith("all-reports-line-naye-")), `${total.length} lines drawn`);
    note("search: slowest search (ms past the 500 ms wait)", worst < 1500, `${worst} ms`);
    await search(page, "stock");
    await shot(page, dark, "search-stock");
  },
  // pocket 11 / JRN-572: Party Transactions with its real `either` and the REAL recorded answer
  async either(page, dark) {
    const sent = [];
    page.on("request", (r) => r.url().includes("/reports/quick.people.transactions") && sent.push(r.url().split("/v1")[1]));
    await nav(page, "/report/quick.people.transactions");
    await expect(V(page, "filter-panel-either")).toBeVisible({ timeout: 15000 });
    note(`${dark ? "dark " : ""}either: the panel opens first, nothing asked`, (await txt(page, "filter-panel-either")) === "Party type ya Party chuniye" && sent.length === 0, sent.join(" "));
    await shot(page, dark, "either-party-transactions");
    if (dark) return;
    await V(page, "filter-party_types").click();
    await page.locator('[data-testid^="multi-picker-item-"]:visible').first().click();
    await V(page, "multi-picker-done").click();
    await V(page, "filter-apply").click();
    await expect(V(page, "report-list")).toBeVisible({ timeout: 20000 });
    await page.waitForTimeout(2000);
    const rec = fromSnapshot("ST7301", "owner", "/reports/quick.people.transactions?party_types=supplier").body;
    const tab = rec.blocks.findIndex((b) => b.type === "table");
    const first = rec.blocks[tab].rows[0];
    const row = await txt(page, `row-b-${tab}-r0`);
    note("either: Supplier chosen → asked with party_types=supplier → the real recorded rows", sent.some((u) => u.includes("party_types=supplier")) && row.length > 0 && Object.values(first).filter((v) => typeof v === "string" && v && !v.startsWith("/")).slice(0, 2).every((v) => row.includes(v)), `${sent.slice(-1)} | ${row.slice(0, 120).replace(/\n/g, " | ")}`);
    await shot(page, dark, "either-opened");
  },
  // pocket 14: Check everything with 105 + views (fixture job sizes)
  async checkAll(page, dark) {
    const total = IDS.length + VIEWS.length + 105;
    let n = 0;
    await route(page, /\/owner-app\/v1\/jobs\/check$/, (r) => r.fulfill(J({ ...jobs.start, _fixture: "p57 jobs.check start" })));
    await route(page, /\/owner-app\/v1\/jobs\/(?!check$)[^/]+$/, (r) => {
      n += 1;
      return r.fulfill(J({ _fixture: "p57 sizes", job: { ...jobs.start.job, status: "running", done: Math.min(total, n * 37), total } }));
    });
    await nav(page, "/all-reports");
    await V(page, "all-reports-check-all").click();
    await expect(V(page, "check-all-progress")).toBeVisible({ timeout: 15000 });
    await page.waitForTimeout(7000);
    const c = await txt(page, "check-all-count");
    note(`${dark ? "dark " : ""}checkAll: progress 'done / ${total}' on one line`, new RegExp(`^\\d+ / ${total}$`).test(c), c);
    await shot(page, dark, "check-all-143");
  },
  // pocket 15: files on the 30 (from the real catalog) + a direct 409 → the website's line, no job (D-57b)
  async files(page, dark) {
    const withFiles = IDS.filter((id) => (byId.get(id).files ?? []).join() === "excel,pdf").length;
    note("files: the catalog lists excel + pdf on all 30", withFiles === 30, `${withFiles}`);
    const jobsAsked = [];
    page.on("request", (r) => r.url().includes("/jobs/files/") && jobsAsked.push(r.url()));
    const line = "Is export me 10,000 se zyada entries hain. Tareekh ya site chhoti karke dobara Excel / PDF banaiye.";
    await route(page, /\/owner-app\/v1\/reports\/audit-trail\/files\/excel/, (r) => r.fulfill(J({ detail: line, _fixture: "p57 the website's real 409 line" }, 409)));
    await nav(page, "/report/audit-trail");
    await expect(V(page, "report-list")).toBeVisible({ timeout: 20000 });
    for (let i = 0; i < 60 && !(await V(page, "report-file-excel").count()); i++) {
      await page.mouse.move(195, 500);
      await page.mouse.wheel(0, 2500);
      await page.waitForTimeout(150);
    }
    note(`${dark ? "dark " : ""}files: Excel + PDF buttons drawn on Audit Trail`, (await V(page, "report-file-excel").count()) === 1 && (await V(page, "report-file-pdf").count()) === 1);
    await V(page, "report-file-excel").scrollIntoViewIfNeeded();
    await V(page, "report-file-excel").click();
    await page.waitForTimeout(2500);
    for (let i = 0; i < 80 && !(await V(page, "report-file-excel").count()); i++) {
      await page.mouse.move(195, 500);
      await page.mouse.wheel(0, 2500);
      await page.waitForTimeout(150);
    }
    await V(page, "report-file-excel").scrollIntoViewIfNeeded();
    const shown = await page.locator("body").innerText();
    note(`${dark ? "dark " : ""}files: direct 409 → the website's line under the button, no background job`, shown.includes(line) && jobsAsked.length === 0, jobsAsked.join(" "));
    await shot(page, dark, "files-409-audit-trail");
  },
  // F-57-3 → Phase 61 (5.5.1 §6.1): Category Kharch rows open what the phone can open. `fixture` (p61): the recorded 5.5.1
  // answer with its first 4 Payment rows set to the four shapes: wallet-ledger of that day (as recorded), an entry,
  // a 5.5.0 website-page path only, a report this catalog does not list. The last two stay plain rows.
  async pathOnly(page) {
    const at = kharch61.blocks.findIndex((b) => b.type === "table" && b.page?.table === "payments");
    const row = (i) => V(page, `row-b-${at}-r${i}`);
    const go = async () => {
      await nav(page, "/report/category-kharch");
      await expect(V(page, "report-list")).toBeVisible({ timeout: 20000 });
      for (let i = 0; i < 40 && !(await row(3).count()); i++) {
        await page.mouse.move(195, 500);
        await page.mouse.wheel(0, 900);
        await page.waitForTimeout(150);
      }
    };
    const tap = async (i) => {
      await go();
      await row(i).click();
      await page.waitForTimeout(1800);
      const url = page.url();
      if (!url.includes("/report/category-kharch")) {
        await V(page, "back-button").click();
        await page.waitForTimeout(900);
      }
      return url;
    };
    const wallet = await tap(0);
    note("kharch: a Wallet Spend line opens wallet-ledger of that day", /\/report\/wallet-ledger/.test(wallet) && decodeURIComponent(wallet).includes(`"date_from":"${kharch61.blocks[at].rows[0].date}"`), decodeURIComponent(wallet));
    const entry = await tap(1);
    note("kharch: a Daily Kharch line (entry open) opens the entry", entry.includes("/entry") && decodeURIComponent(entry).includes(ENTRY61), decodeURIComponent(entry));
    const web = await tap(2);
    note("kharch: a website-page-only line stays a plain row (no 404 entry screen)", web.includes("/report/category-kharch") && !web.includes("/entry"), web);
    const unlisted = await tap(3);
    note("kharch: a line opening a report this catalog does not list stays a plain row", unlisted.includes("/report/category-kharch"), unlisted);
  },
};

const ENTRY61 = "/entries/bills/2d2196ba-55f1-422f-b513-c06f624491d3"; // a recorded ST7301 entry
const kharch61 = (() => {
  const rec = structuredClone(fromSnapshot("ST7301", "owner", "/reports/category-kharch").body);
  const pay = rec.blocks.find((b) => b.type === "table" && b.page?.table === "payments");
  pay.rows[1]._open = { entry: { module: "bills", id: ENTRY61.split("/").pop() }, path: ENTRY61, title: "Entry (fixture)" };
  pay.rows[2]._open = { path: "/roznamcha/ledger/fixture", title: "Website page only (5.5.0 shape)" };
  pay.rows[3]._open = { report: "no.such-report", params: {}, title: "Not in this catalog" };
  return { ...rec, _fixture: "p61 Category Kharch: four _open shapes on the first 4 Payment rows" };
})();

const PLAN = [
  ["hidden", "owner", { "/catalog": () => without30 }, true],
  ["naye30", "owner", {}],
  ["search", "owner", {}, true],
  ["either", "owner", {}],
  ["checkAll", "owner", {}],
  ["files", "owner", {}],
  ["pathOnly", "owner", { "/reports/category-kharch": () => kharch61 }, true],
];

for (const [name, persona, fx, lightOnly] of PLAN) {
  if (ONLY && !name.includes(ONLY)) continue;
  for (const dark of lightOnly ? [false] : [false, true]) {
    let opened;
    try {
      opened = await open({
        persona,
        dark,
        prep: async (pg) => {
          for (const [k, fn] of Object.entries(fx)) {
            await route(pg, new RegExp(`/owner-app/v1${k.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&")}$`), (r) => (r.request().method() !== "GET" ? r.fallback() : r.fulfill(J(fn()))));
          }
        },
      });
      await opened.page.waitForTimeout(1500);
      await CASES[name](opened.page, dark);
      if (opened.errors.length) note(`${dark ? "dark " : ""}${name}: no page errors`, false, opened.errors.join(" | "));
    } catch (e) {
      note(`${dark ? "dark " : ""}${name}`, false, String(e.message ?? e).split("\n")[0]);
    } finally {
      await opened?.close();
    }
  }
}
fs.mkdirSync("/tmp/p57", { recursive: true });
fs.writeFileSync("/tmp/p57/offline.json", JSON.stringify(R, null, 1));
console.log(`== p57: ${R.filter((x) => x.pass).length} pass, ${R.filter((x) => !x.pass).length} fail`);
