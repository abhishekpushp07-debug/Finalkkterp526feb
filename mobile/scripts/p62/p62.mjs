// Phase 62 (guide 5.6.0): offline checks, no website. Answers come from the snapshot (ST7301, refreshed under 5.6.0 by
// scripts/verify/rec62.py). Fixtures are labelled `_fixture` and live here only (test-side): a catalog with `pinned`,
// the website's PUT /pins answers (held back, as the website would be slow), and the recorded WA2606 reverse / original
// entries (recorded-wa2606.json). Shots go to look/p62/{light,dark}/<name>.png.
// usage: node scripts/p62/p62.mjs [only-substring] → /tmp/p62/offline.json
import fs from "node:fs";
import { expect, fromSnapshot, open, URL0, V } from "../checking/rig55.mjs";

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
  const dir = `/app/mobile/look/p62/${dark ? "dark" : "light"}`;
  fs.mkdirSync(dir, { recursive: true });
  await page.screenshot({ path: `${dir}/${name}.png` });
};
const txt = async (page, id) => ((await V(page, id).count()) ? (await V(page, id).innerText()).trim() : "");
const route = (page, re, fn) => page.route(re, (r) => (r.request().method() === "OPTIONS" ? r.fulfill({ status: 204, headers: H }) : fn(r)));
const esc = (k) => k.replace(/[.*+?^${}()|[\]\\/]/g, "\\$&");

const cat = fromSnapshot("ST7301", "owner", "/catalog").body; // real 5.6.0 (pinned: most 8, none)
const top = cat.groups.flatMap((g) => g.reports).filter((r) => r.available && !r.level_of);
const two = [top.find((r) => r.id === "cash-day-book") ?? top[1], top[0]];
const pinnedCat = { ...cat, _fixture: "p62 catalog with two pins (cash-day-book, then current-status)", pinned: { most: 8, reports: two } };
const A = "19d839b6-160b-4059-a39b-fbf5d0488528", B = "d4ba400d-26f2-4eac-9137-0e13b9629c50";
const SP = "full.projects.site-performance", OV = "full.projects.overview";
const WA = JSON.parse(fs.readFileSync(new URL("./recorded-wa2606.json", import.meta.url), "utf8"));
const LIMIT = "Zyada se zyada 8 reports pin ho sakti hain."; // the website's own line (live 2026-12-18)

const tops = (page, ids) =>
  page.evaluate((list) => list.map((t) => { const e = [...document.querySelectorAll(`[data-testid="${t}"]`)].find((x) => x.checkVisibility()); return e ? Math.round(e.getBoundingClientRect().top) : null; }), ids);
const pressed = (page) => V(page, "report-pin").getAttribute("aria-pressed");

const CASES = {
  async settings(page, dark) {
    await nav(page, "/profile");
    await expect(V(page, "settings-guide")).toBeVisible({ timeout: 15000 });
    note(`${dark ? "dark " : ""}settings: Guide 5.6.0, no newer-guide dot`, (await txt(page, "settings-guide")).startsWith("Guide 5.6.0 ") && !(await V(page, "settings-guide-newer").count()), await txt(page, "settings-guide"));
  },
  async pinnedHome(page, dark) {
    await expect(V(page, "pinned")).toBeVisible({ timeout: 20000 });
    const lines = await page.$$eval('[data-testid^="pinned-line-"]', (els) => els.filter((e) => e.checkVisibility()).map((e) => e.dataset.testid.replace("pinned-line-", "")));
    const [p, g] = await tops(page, ["pinned", "grid-all-reports"]);
    note(`${dark ? "dark " : ""}pinnedHome: "Pinned" first, the website's order`, lines.join() === two.map((r) => r.id).join() && p < g && (await txt(page, "pinned-title")) === "Pinned", `${lines.join(",")}; top ${p} < ${g}`);
    const sizes = await page.$$eval('[data-testid^="pinned-line-"]', (els) => els.filter((e) => e.checkVisibility()).map((e) => [e.getBoundingClientRect().height, e.getAttribute("aria-label"), e.getAttribute("role")]));
    note(`${dark ? "dark " : ""}pinnedHome: lines ≥ 44 px, labelled, buttons`, sizes.every(([h, l, r], i) => h >= 44 && l === two[i].name && r === "button"), JSON.stringify(sizes));
    await shot(page, dark, "home-pinned");
    if (dark) return;
    await V(page, `pinned-line-${two[0].id}`).click();
    await expect(V(page, "report")).toBeVisible({ timeout: 20000 });
    note("pinnedHome: a line opens its report", page.url().includes(`/report/${two[0].id}`), page.url());
  },
  async emptyPins(page) {
    await expect(V(page, "home")).toBeVisible({ timeout: 20000 });
    await page.waitForTimeout(1500);
    note("emptyPins: no pins → no section", !(await V(page, "pinned").count()) && cat.pinned?.reports?.length === 0, JSON.stringify(cat.pinned));
  },
  async pinToggle(page, dark) {
    const puts = [];
    let srv = []; // the website's list (fixture): GET /pins answers it, a 200 PUT sets it
    const list = () => ({ pipeline: "owner-app/v1", guide_version: "5.6.0", most: 8, reports: srv.map((id) => top.find((r) => r.id === id)), _fixture: "p62 /pins answer" });
    let answer = (ids) => ((srv = ids), J(list()));
    await route(page, /\/owner-app\/v1\/pins$/, async (r) => {
      if (r.request().method() === "GET") return r.fulfill(J(list()));
      puts.push(r.request().postData());
      await new Promise((ok) => setTimeout(ok, 1500));
      return r.fulfill(answer(JSON.parse(r.request().postData()).pins));
    });
    await nav(page, `/report/${top[0].id}`);
    await expect(V(page, "report-pin")).toBeVisible({ timeout: 20000 });
    const was = await pressed(page);
    note(`${dark ? "dark " : ""}pinToggle: a labelled 44 px button in the title bar`, (await V(page, "report-pin").getAttribute("aria-label")) === "Pin to Home" && (await V(page, "report-pin").boundingBox()).height >= 44, was);
    await shot(page, dark, "pin-off");
    await V(page, "report-pin").click();
    await page.waitForTimeout(500);
    const busy = (await V(page, "report-pin-busy").count()) === 1;
    const mid = await pressed(page);
    await expect(V(page, "report-pin-busy")).toHaveCount(0, { timeout: 8000 });
    const after = await pressed(page);
    note(`${dark ? "dark " : ""}pinToggle: no flip before the website answers; on after it`, was === "false" && busy && mid === "false" && after === "true" && puts[0] === JSON.stringify({ pins: [top[0].id] }), `${was} → busy ${busy} ${mid} → ${after}; PUT ${puts[0]}`);
    note(`${dark ? "dark " : ""}pinToggle: label turns to Unpin`, (await V(page, "report-pin").getAttribute("aria-label")) === "Unpin from Home");
    await shot(page, dark, "pin-on");
    if (dark) return;
    await nav(page, "/home");
    await expect(V(page, `pinned-line-${top[0].id}`)).toBeVisible({ timeout: 15000 });
    note("pinToggle: Home shows the website's new list", true);
    // a refusal: the website's own line, the button stays as it was
    answer = () => J({ detail: LIMIT }, 400);
    await nav(page, `/report/${top[2].id}`);
    await expect(V(page, "report-pin")).toBeVisible({ timeout: 20000 });
    await V(page, "report-pin").click();
    await expect(V(page, "toast-line")).toBeVisible({ timeout: 8000 });
    note("pinToggle: 400 → the website's line, still unpinned", (await txt(page, "toast-line")) === LIMIT && (await pressed(page)) === "false" && puts[1] === JSON.stringify({ pins: [top[0].id, top[2].id] }), `${await txt(page, "toast-line")}; PUT ${puts[1]}`);
    answer = () => J({ detail: "Not in your access" }, 403);
    await page.waitForTimeout(3500);
    await V(page, "report-pin").click();
    await page.waitForTimeout(2500);
    note("pinToggle: 403 → the website's line", (await txt(page, "toast-line")) === "Not in your access" && (await pressed(page)) === "false", await txt(page, "toast-line"));
  },
  async freshPins(page) {
    // F-62-1: Home loaded with [top0]; another phone then pins top1 on the website; this phone pins top2 → top1 is kept
    let srv = [top[0].id];
    const puts = [];
    let getFails = false;
    const list = () => ({ pipeline: "owner-app/v1", guide_version: "5.6.0", most: 8, reports: srv.map((id) => top.find((r) => r.id === id)), _fixture: "F-62-1 /pins" });
    await route(page, /\/owner-app\/v1\/pins$/, async (r) => {
      if (r.request().method() === "GET") return getFails ? r.fulfill(J({ detail: "Pins abhi nahi padh paaye" }, 400)) : r.fulfill(J(list()));
      puts.push(r.request().postData());
      srv = JSON.parse(r.request().postData()).pins;
      return r.fulfill(J(list()));
    });
    await expect(V(page, `pinned-line-${top[0].id}`)).toBeVisible({ timeout: 20000 });
    srv = [top[0].id, top[1].id]; // the other phone
    await nav(page, `/report/${top[2].id}`);
    await expect(V(page, "report-pin")).toBeVisible({ timeout: 20000 });
    await V(page, "report-pin").click();
    await expect(V(page, "report-pin")).toHaveAttribute("aria-pressed", "true", { timeout: 8000 });
    note("freshPins: the pin from the other phone is kept", puts[0] === JSON.stringify({ pins: [top[0].id, top[1].id, top[2].id] }), puts[0]);
    await nav(page, "/home");
    await expect(V(page, `pinned-line-${top[1].id}`)).toBeVisible({ timeout: 15000 });
    const lines = await page.$$eval('[data-testid^="pinned-line-"]', (els) => els.filter((e) => e.checkVisibility()).map((e) => e.dataset.testid.replace("pinned-line-", "")));
    note("freshPins: Home shows the website's answer", lines.join() === [top[0].id, top[1].id, top[2].id].join(), lines.join());
    // the fresh read fails → its line, nothing sent, the button unchanged
    getFails = true;
    await nav(page, `/report/${top[3].id}`);
    await expect(V(page, "report-pin")).toBeVisible({ timeout: 20000 });
    await V(page, "report-pin").click();
    await expect(V(page, "toast-line")).toBeVisible({ timeout: 8000 });
    note("freshPins: GET fails → its line, no PUT", (await txt(page, "toast-line")) === "Pins abhi nahi padh paaye" && puts.length === 1 && (await pressed(page)) === "false", `${await txt(page, "toast-line")}; PUTs ${puts.length}`);
  },
  async deepLink(page) {
    // F-62-2: a cold load of /report/<id> (the session is memory-only) → Darshan → PIN → that report, Back → Home
    const cold = async (path) => {
      await page.goto(URL0 + path, { waitUntil: "domcontentloaded", timeout: 90000 });
      await expect(page.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 60000 });
      await page.mouse.move(195, 420);
      await page.mouse.down();
      await page.waitForTimeout(2300);
      await page.mouse.up();
      for (const d of "4643") await page.getByTestId("keypad-key-" + d).click();
      await expect(V(page, "report")).toBeVisible({ timeout: 40000 });
      await page.waitForTimeout(1500);
    };
    await cold(`/report/${OV}`);
    note("deepLink: after the PIN the linked report opens", page.url().includes(`/report/${OV}`) && (await txt(page, "report-title")) === "Project Overview", `${page.url()} · ${await txt(page, "report-title")}`);
    await V(page, "back-button").click();
    await expect(V(page, "home")).toBeVisible({ timeout: 15000 });
    note("deepLink: Back returns Home", true);
    await cold("/report/no.such-report");
    note("deepLink: an id the catalog does not list → the clean line", (await V(page, "report-not-listed").count()) === 1, await txt(page, "report-not-listed"));
  },
  async searchAll(page) {
    // F-62-2: All Reports search finds every catalog report by its website name (Full Reports' views too). A Home line
    // keeps its own wording ("3. Universal Report"), and the search reads the catalog name behind it.
    await nav(page, "/all-reports");
    await expect(V(page, "all-reports-search")).toBeVisible({ timeout: 15000 });
    const views = cat.groups.flatMap((g) => g.reports.filter((r) => r.available && !r.level_of).flatMap((r) => [r, ...(r.dikhao ?? []).filter((v) => v.available !== false)]));
    const miss = [];
    for (const r of views) {
      await V(page, "all-reports-search").fill(r.name);
      await page.waitForTimeout(250);
      const hit = await page.$$eval('[data-testid^="all-reports-line-"]', (els, [id, n]) => els.some((e) => e.checkVisibility() && (e.innerText.includes(n) || e.dataset.testid.endsWith(id) || e.dataset.testid.includes("-home-"))), [r.id, r.name]);
      if (!hit) miss.push(r.id);
    }
    note("searchAll: every openable catalog report is found by its name", miss.length === 0, `${views.length} names; missed ${miss.join(",")}`);
    await V(page, "all-reports-search").fill("Project Overview");
    await page.waitForTimeout(400);
    await page.locator('[data-testid^="all-reports-line-"]:visible', { hasText: "Project Overview" }).first().click();
    await expect(V(page, "report")).toBeVisible({ timeout: 15000 });
    note("searchAll: 'Project Overview' opens it", page.url().includes(`/report/${OV}`), page.url());
  },
  async multiSite(page, dark) {
    const sent = [];
    page.on("request", (r) => r.url().includes("/reports/full.projects.") && sent.push(r.url().split("/v1")[1]));
    await nav(page, `/report/${SP}`);
    await expect(V(page, "report-filters")).toBeVisible({ timeout: 20000 });
    await V(page, "report-filters").click();
    await V(page, "filter-site").click();
    for (const x of [A, B]) await V(page, `multi-picker-item-${x}`).click();
    await V(page, "multi-picker-done").click();
    await V(page, "filter-apply").click();
    await expect(V(page, "report-list")).toBeVisible({ timeout: 20000 });
    await page.waitForTimeout(1500);
    const want = `/reports/${SP}?site=${A},${B}`;
    const rec = fromSnapshot("ST7301", "owner", want).body;
    const kitni = rec.blocks.find((b) => b.type === "tiles").items.find((t) => t.label === "total sites");
    const body = await page.locator('[data-testid="report"]').first().innerText();
    note(`${dark ? "dark " : ""}multiSite: asks site=a,b (plain comma); total sites 2 drawn`, sent.includes(want) && kitni.value === 2 && /total sites\s*2/i.test(body), `${sent.at(-1)}; tile ${kitni.value}`);
    const chips = await page.$$eval('[data-testid^="report-filter-"]', (els) => els.filter((e) => e.checkVisibility()).map((e) => e.innerText.trim()));
    note(`${dark ? "dark " : ""}multiSite: the chip says the website's names`, chips.some((c) => c.includes("S1 Site, Lock Test Site")), chips.join(" | "));
    await shot(page, dark, "multi-site");
    if (dark) return;
    await V(page, `dikhao-chip-${OV}`).click();
    await page.waitForTimeout(2500);
    note("multiSite: D-31 carries both sites to the roop", sent.includes(`/reports/${OV}?site=${A},${B}`), sent.at(-1));
    await nav(page, "/home");
    await page.waitForTimeout(800);
    await nav(page, `/report/${SP}?p=${encodeURIComponent(JSON.stringify({ site: A }))}`);
    await page.waitForTimeout(2500);
    note("multiSite: a one-site link asks as before", sent.at(-1) === `/reports/${SP}?site=${A}`, sent.at(-1));
  },
  async original(page, dark) {
    const asked = [];
    page.on("request", (r) => r.url().includes("/entries/") && asked.push(r.url().split("/v1")[1]));
    await nav(page, `/entry?path=${encodeURIComponent(WA.reverse.path)}&title=REV00040%2F2026-27`);
    await expect(V(page, "entry-facts")).toBeVisible({ timeout: 20000 });
    note(`${dark ? "dark " : ""}original: the reverse entry shows the "Asli entry" pill`, (await txt(page, "entry-original")) === "Asli entry" && (await txt(page, "entry-facts")).includes("REV00040"), await txt(page, "entry-original"));
    const box = await V(page, "entry-original").boundingBox();
    await shot(page, dark, "asli-entry");
    if (dark) return;
    await V(page, "entry-original").click();
    await expect(page.locator('[data-testid="entry-facts"]:visible', { hasText: "EXP00039" })).toBeVisible({ timeout: 15000 });
    note("original: the pill opens the original through the entry path; no pill there", asked.at(-1) === WA.original.path && !(await V(page, "entry-original").count()), `${asked.join(" → ")}; pill ${Math.round(box.height)} px + 4 slop`);
    await V(page, "back-button").click();
    await expect(page.locator('[data-testid="entry-facts"]:visible', { hasText: "REV00040" })).toBeVisible({ timeout: 15000 });
    note("original: Back returns to the reverse entry", (await V(page, "entry-original").count()) === 1);
    const plain = Object.keys(JSON.parse(fs.readFileSync("/app/mobile/.snapshot/ST7301/owner/manifest.json", "utf8")).answers).find((k) => k.startsWith("/entries/bills/"));
    await nav(page, `/entry?path=${encodeURIComponent(plain)}`);
    await expect(V(page, "entry-facts")).toBeVisible({ timeout: 15000 });
    await page.waitForTimeout(800);
    note("original: an entry without `original` has no pill", !(await V(page, "entry-original").count()), plain);
  },
};

const fx = (o) => () => o;
const PLAN = [
  ["settings", {}],
  ["pinnedHome", { "/catalog": fx(pinnedCat) }],
  ["emptyPins", {}, true],
  ["pinToggle", {}],
  ["freshPins", { "/catalog": fx({ ...cat, _fixture: "F-62-1 catalog: Home loaded with one pin", pinned: { most: 8, reports: [top[0]] } }) }, true],
  ["multiSite", {}],
  ["deepLink", {}, true],
  ["searchAll", {}, true],
  ["original", { [WA.reverse.path]: fx({ ...WA.reverse.body, _fixture: WA._fixture }), [WA.original.path]: fx({ ...WA.original.body, _fixture: WA._fixture }) }],
];

for (const [name, fixtures, lightOnly] of PLAN) {
  if (ONLY && !name.includes(ONLY)) continue;
  for (const dark of lightOnly ? [false] : [false, true]) {
    let opened;
    try {
      opened = await open({
        persona: "owner",
        dark,
        prep: async (pg) => {
          for (const [k, fn] of Object.entries(fixtures)) await route(pg, new RegExp(`/owner-app/v1${esc(k)}$`), (r) => (r.request().method() !== "GET" ? r.fallback() : r.fulfill(J(fn()))));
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
fs.mkdirSync("/tmp/p62", { recursive: true });
fs.writeFileSync("/tmp/p62/offline.json", JSON.stringify(R, null, 1));
console.log(`== p62: ${R.filter((x) => x.pass).length} pass, ${R.filter((x) => !x.pass).length} fail`);
