// Phase 36: error, empty and slow states, offline (snapshot answers + labelled fixtures; never the website).
// usage: node scripts/states/states.mjs [door|paging|empty|version ...] → /tmp/states36-<group>.json + reports-check/p36/*.png
import fs from "node:fs";
import { expect, fromSnapshot, open, V } from "../checking/rig55.mjs";

const R = [];
const note = (p, name, pass, detail = "") => {
  R.push({ p, name, pass: !!pass, detail });
  console.log(`${pass ? "PASS" : "FAIL"}  P${p}  ${name}${detail ? "  — " + String(detail).slice(0, 200) : ""}`);
};
const J = (o, status = 200, headers = {}) => ({ status, headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*", "Access-Control-Expose-Headers": "*", ...headers }, contentType: "application/json", body: JSON.stringify(o) });
const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, path);
const text = async (page, id) => ((await page.locator(`[data-testid="${id}"]:visible`).count()) ? (await V(page, id).innerText()).trim() : null);
fs.mkdirSync("/app/mobile/reports-check/p36", { recursive: true });
const shot = (page, n) => page.screenshot({ path: `/app/mobile/reports-check/p36/${n}.png` });

const groups = {
  // pockets 1, 2, 5, 6, 7, 15, 17: every door rule on a report screen (company-insights), fixture answers per status
  async door() {
    const { page, close, context } = await open();
    let mode = null;
    let n = 0;
    await page.route(/\/reports\/company-insights(\?|$)/, async (route) => {
      n += 1;
      const m = typeof mode === "function" ? mode(n) : mode;
      if (m === "pass") return route.fallback();
      if (m === "drop") return route.abort();
      if (m === "hang") return new Promise(() => {});
      if (m === "slow") {
        await new Promise((r) => setTimeout(r, 4500));
        return route.fallback();
      }
      return route.fulfill(m);
    });
    const ask = async (m, wait = 20000, id = "report-error") => {
      mode = m;
      n = 0;
      await nav(page, "/home");
      await page.waitForTimeout(500);
      await nav(page, "/report/company-insights");
      await expect(V(page, id)).toBeVisible({ timeout: wait });
      return { line: await text(page, `${id}-line`), again: (await page.locator(`[data-testid="${id}-try-again"]:visible`).count()) > 0, asks: n };
    };
    let r = await ask(J({ detail: "This report is not in your access. (fixture)" }, 403));
    note(1, "403 → website line, no Try again", r.line === "This report is not in your access. (fixture)" && !r.again, JSON.stringify(r));
    r = await ask(J({ detail: "Report not found (fixture)" }, 404));
    note(2, "404 with detail → website line + Try again", r.line === "Report not found (fixture)" && r.again, JSON.stringify(r));
    r = await ask(J({}, 404));
    note(2, "404 without detail → asked once more, then the guide line + Try again (F-62-3)", r.line === "Thodi der baad dobara kholiye" && r.again, JSON.stringify(r));
    r = await ask(J({ detail: "Loan schedule too long (fixture)" }, 409));
    note(2, "409 → website line + Try again", r.line === "Loan schedule too long (fixture)" && r.again, JSON.stringify(r));
    r = await ask(J({ detail: "Report is being updated (fixture)" }, 500));
    note(2, "500 with detail → website line (F-55-2)", r.line === "Report is being updated (fixture)" && r.again, JSON.stringify(r));
    r = await ask(J({ detail: "Locked (fixture)" }, 423), 20000);
    note(1, "423 ×4 → guide's 'Thodi der me dobara' + Try again after 3 silent retries", r.line === "Thodi der me dobara" && r.again && r.asks === 4, JSON.stringify(r));
    mode = (k) => (k === 1 ? J({ detail: "Locked" }, 423) : "pass");
    n = 0;
    await nav(page, "/home");
    await page.waitForTimeout(500);
    await nav(page, "/report/company-insights");
    await expect(page.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 15000 });
    note(1, "423 once → waited and asked again silently, report shown", n === 2 && (await page.locator('[data-testid="report-error"]:visible').count()) === 0, `asks=${n}`);
    r = await ask(J({ detail: "Down for maintenance (fixture)" }, 503), 30000);
    note(1, "503 ×4 → line + Try again (after 2 + 4 + 8 s)", !!r.line && r.again && r.asks === 4, JSON.stringify(r));
    // 429: show nothing, do not ask again until Retry-After
    mode = J({ detail: "Too many" }, 429, { "Retry-After": "120" });
    n = 0;
    await nav(page, "/home");
    await page.waitForTimeout(500);
    await nav(page, "/report/company-insights");
    await page.waitForTimeout(4000);
    note(1, "429 (Retry-After 120) → nothing shown, no line, one ask", (await page.locator('[data-testid="report-error"]:visible').count()) === 0 && n === 1, `asks=${n}`);
    await page.unroute(/\/reports\/company-insights(\?|$)/);
    await page.route(/\/reports\/current-status(\?|$)/, async (route) => {
      const m = typeof mode === "function" ? mode() : mode;
      if (m === "drop") return route.abort();
      if (m === "hang") return new Promise(() => {});
      if (m === "slow") {
        await new Promise((res) => setTimeout(res, 4500));
        return route.fallback();
      }
      return route.fallback();
    });
    const cs = async (m) => {
      mode = m;
      await nav(page, "/home");
      await page.waitForTimeout(500);
      await nav(page, "/report/current-status");
    };
    // slow: skeleton, then the calm line after 3 s, then the report
    await cs("slow");
    await page.waitForTimeout(3600);
    const slow = await text(page, "report-skeleton-slow");
    await shot(page, "slow-line");
    note(6, "slow (> 3 s) → skeleton + 'Thoda waqt lag raha hai…'", slow === "Thoda waqt lag raha hai…", String(slow));
    await expect(page.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 15000 });
    note(6, "then the report replaces it", (await page.locator('[data-testid="report-skeleton-slow"]:visible').count()) === 0);
    // offline: line + Try again; back online → asked again by itself
    await cs("drop");
    await expect(V(page, "report-error")).toBeVisible({ timeout: 20000 });
    note(5, "no answer → 'Internet nahi hai' + Try again", (await text(page, "report-error-line")) === "Internet nahi hai");
    await shot(page, "offline-line");
    mode = "pass";
    await context.setOffline(true);
    await page.evaluate(() => window.dispatchEvent(new Event("offline")));
    await page.waitForTimeout(600);
    await context.setOffline(false);
    await page.evaluate(() => window.dispatchEvent(new Event("online")));
    await expect(page.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 15000 });
    note(5, "back online → the read is asked again by itself (no tap)", (await page.locator('[data-testid="report-error"]:visible').count()) === 0);
    // timeout: no answer for 20 s → the same line
    await cs("hang");
    const t0 = Date.now();
    await expect(V(page, "report-error")).toBeVisible({ timeout: 30000 });
    const secs = Math.round((Date.now() - t0) / 1000);
    note(7, `no answer for 20 s (REQ-213) → 'Internet nahi hai' + Try again (${secs} s)`, (await text(page, "report-error-line")) === "Internet nahi hai" && secs >= 18 && secs <= 26);
    mode = "pass";
    await V(page, "report-error-try-again").click();
    await expect(page.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 15000 });
    note(7, "Try again → report", true);
    await close();
  },

  // pockets 15, 17: 401 / 451 on a report (another report: company-insights is held quiet by the 429 above)
  async lock() {
    const { page, close } = await open();
    // 401 / 451 → Darshan, nothing shown
    for (const [code, body] of [[401, { detail: "Token expired" }], [451, { detail: "" }]]) {
      await page.route(/\/reports\/expense.summary(\?|$)/, (route) => route.fulfill(J(body, code)));
      await nav(page, "/report/expense.summary");
      await expect(page.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 20000 });
      const line = await page.locator('[data-testid="report-error"]:visible').count();
      note(code === 401 ? 15 : 17, `${code} → Darshan, no line`, line === 0);
      await page.unroute(/\/reports\/expense.summary(\?|$)/);
      await page.mouse.move(195, 420);
      await page.mouse.down();
      await page.waitForTimeout(2300);
      await page.mouse.up();
      for (const d of "4643") await page.getByTestId("keypad-key-" + d).click();
      await expect(page.getByTestId("home")).toBeVisible({ timeout: 40000 });
    }
    await close();
  },

  // pockets 3, 4, 15: a paged table's next page
  async paging() {
    const { page, close } = await open();
    let mode = [];
    const asks = [];
    await page.route(/\/reports\/register\.bills\?.*(offset|cursor|after)=/, (route) => {
      asks.push(route.request().url().split("/v1")[1]);
      const m = mode.shift() ?? "pass";
      if (m === "pass") return route.fallback();
      return route.fulfill(m);
    });
    await nav(page, "/report/register.bills");
    await expect(page.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 30000 });
    const scrollY = () => page.evaluate(() => Math.max(0, ...[...document.querySelectorAll("div")].filter((d) => d.scrollHeight > d.clientHeight + 50 && d.getBoundingClientRect().height > 300).map((d) => d.scrollTop)));
    // the first next-page ask (made by reaching the end) answers 409
    mode = [J({ detail: "Rows changed while reading, try again (fixture)" }, 409)];
    const err = page.locator('[data-testid$="-more-error"]:visible').first();
    for (let i = 0; i < 80 && !(await err.count()); i++) {
      await page.mouse.move(195, 600);
      await page.mouse.wheel(0, 1500);
      await page.waitForTimeout(150);
    }
    await expect(err).toBeVisible({ timeout: 15000 });
    const more = page.locator('[data-testid$="-show-more"]:visible').first();
    const y0 = await scrollY();
    await page.waitForTimeout(1000);
    const y1 = await scrollY();
    note(3, "409 on the next page → website line under the table, button says Try again", (await err.innerText()).trim() === "Rows changed while reading, try again (fixture)" && (await more.innerText()).trim() === "Try again", asks.at(-1));
    note(3, "the scroll stays where it was (no jump to the top)", y0 > 1000 && Math.abs(y1 - y0) < 40, `${y0} → ${y1}`);
    mode = [J({ detail: "Locked" }, 423), "pass"];
    const n0 = asks.length;
    await more.click();
    await expect(err).toHaveCount(0, { timeout: 15000 });
    await page.waitForTimeout(4000);
    const y2 = await scrollY();
    note(4, "423 on Try again → waited, asked again, rows added; scroll kept", asks.length - n0 === 2 && y2 >= y0 - 40, `asks+${asks.length - n0} y ${y0} → ${y2}`);
    await shot(page, "paging-after-retry");
    // session expired mid-scroll
    mode = [J({ detail: "Token expired" }, 401)];
    for (let i = 0; i < 80 && !(await page.getByTestId("darshan-photo-01").count()); i++) {
      await page.mouse.move(195, 600);
      await page.mouse.wheel(0, 1500);
      await page.waitForTimeout(150);
    }
    await expect(page.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 20000 });
    note(15, "401 on the next page (session expired mid-scroll) → Darshan", true, asks.at(-1));
    await close();
  },

  // pockets 8-12: empty company / roles / reports (recorded where possible)
  async empty() {
    {
      const { page, close, errors } = await open({ company: "TE3200" });
      await page.waitForTimeout(2500);
      note(8, "TE3200 Home: no error card", (await page.locator('[data-testid="home-error"]:visible').count()) === 0);
      await shot(page, "te3200-home");
      await nav(page, "/report/current-status");
      await expect(page.locator('[data-testid^="block-"]:visible, [data-testid="report-error"]:visible').first()).toBeVisible({ timeout: 20000 });
      const cs = fromSnapshot("TE3200", "owner", "/reports/current-status");
      note(8, "TE3200 Current Status: the website's answer drawn, no error", cs?.status === 200 && (await page.locator('[data-testid="report-error"]:visible').count()) === 0, `recorded ${cs?.status}`);
      await shot(page, "te3200-current-status");
      const party = fromSnapshot("TE3200", "owner", "/masters/party?limit=50") ?? fromSnapshot("TE3200", "owner", "/masters/party?limit=200");
      await nav(page, "/master/party");
      await page.waitForTimeout(3500);
      const rows = party?.body?.rows?.length ?? null;
      const emptyShown = (await page.locator('[data-testid="master-rows-empty"]:visible').count()) > 0;
      note(8, `TE3200 Parties master: ${rows === null ? "not recorded (live pending); no crash" : rows === 0 ? "calm 'Koi row nahi'" : `${rows} recorded rows`}`, rows === null ? true : rows === 0 ? emptyShown : !emptyShown, `rows=${rows}`);
      await shot(page, "te3200-master-party");
      note(0, "no page errors (TE3200)", !errors.length, errors.join(" | "));
      await close();
    }
    {
      const { page, close } = await open({ persona: "supervisor" });
      await page.waitForTimeout(3000);
      const cat = fromSnapshot("ST7301", "supervisor", "/catalog").body;
      const nReports = cat.groups.flatMap((g) => g.reports).filter((x) => x.available).length;
      note(9, `Supervisor (catalog ${nReports} reports): Home without an error card`, (await page.locator('[data-testid="home-error"]:visible').count()) === 0);
      await shot(page, "supervisor-home");
      await nav(page, "/all-reports");
      await page.waitForTimeout(2000);
      // Phase 56 (D-49): the catalog's own `empty.text` replaces the app's line when the website sends it (5.4 §4)
      const said = fromSnapshot("ST7301", "supervisor", "/catalog")?.body?.empty?.text || "Aapke liye abhi koi report nahi";
      note(9, "Supervisor All Reports: the website's empty line (else 'Aapke liye abhi koi report nahi')", nReports > 0 || (await text(page, "all-reports-none-line")) === said, String(await text(page, "all-reports-none-line")));
      await close();
    }
    {
      const { page, close } = await open({ persona: "checker" });
      // fixture (labelled): a Checker with nothing waiting (recorded shape, entries [] and total 0)
      await page.route(/\/checking\?/, (route) => {
        const base = fromSnapshot("ST7301", "checker", "/checking?limit=1").body;
        return route.fulfill(J({ ...base, total: 0, next: null, entries: [], types: base.types.map((t) => ({ ...t, count: 0 })), _fixture: "Phase 36" }));
      });
      await page.getByTestId("tab-checking").click();
      await expect(V(page, "checking-empty")).toBeVisible({ timeout: 20000 });
      note(10, "Checker with nothing pending → calm empty line, header 0", (await text(page, "checking-list-total")) === "0" && (await page.locator('[data-testid="checking-error"]:visible').count()) === 0);
      await shot(page, "checker-empty");
      await close();
    }
    {
      const { page, close } = await open();
      // fixture (labelled): the recorded Bills register with its table rows emptied (0 rows), page.total 0
      await page.route(/\/reports\/register\.bills(\?|$)/, (route) => {
        const b = fromSnapshot("ST7301", "owner", "/reports/register.bills").body;
        const blocks = b.blocks.map((x) => (x.type === "table" ? { ...x, rows: [], page: x.page ? { ...x.page, total: 0, more: false } : x.page } : x));
        return route.fulfill(J({ ...b, blocks, _fixture: "Phase 36: 0 rows" }));
      });
      await nav(page, "/report/register.bills");
      await expect(page.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 20000 });
      const t = await page.evaluate(() => document.querySelector('[data-testid="report"]')?.innerText ?? "");
      note(11, "report with 0 rows → no crash, no error card, headings still drawn", (await page.locator('[data-testid="report-error"]:visible').count()) === 0 && t.length > 0);
      await shot(page, "report-0-rows");
      await close();
    }
  },

  // pockets 13, 14: book prepare failed / gone / file failed (fixture job answers)
  async books() {
    const { page, close } = await open();
    let job = { id: "fx1", status: "failed", step: "", error: "", state: {}, meta: null, sections: [], month: null };
    await page.route(/\/universal\/books\/fx[12]$/, (route) => (route.request().url().endsWith("fx2") ? route.fulfill(J({ detail: "This book is no longer kept. Prepare it again." }, 404)) : route.fulfill(J({ ...job, _fixture: "Phase 36" }))));
    await nav(page, "/book/fx1");
    await expect(V(page, "book-failed")).toBeVisible({ timeout: 15000 });
    note(14, "book job failed without an error → the app's line (F-36-2), not an empty card", (await text(page, "book-failed-line")) === "This book could not be made", JSON.stringify(await text(page, "book-failed-line")));
    await shot(page, "book-failed-app-line");
    job = { ...job, error: "Chapter Stock status failed (fixture)" };
    await nav(page, "/home");
    await page.waitForTimeout(400);
    await nav(page, "/book/fx1");
    await expect(V(page, "book-failed")).toBeVisible({ timeout: 15000 });
    note(14, "book job failed with the website's error → that line", (await text(page, "book-failed-line")) === "Chapter Stock status failed (fixture)");
    await nav(page, "/book/fx2");
    await expect(V(page, "book-gone")).toBeVisible({ timeout: 15000 });
    note(13, "book no longer kept (404) → the website's line", (await text(page, "book-gone-line")) === "This book is no longer kept. Prepare it again.");
    await close();
  },

  // pocket 16: version
  async version() {
    // Phase 62: the app speaks 5.6.0, so 5.7.0 is the newer minor; a different major is D-43 ("Naya app chahiye", Phase 39)
    for (const v of ["5.7.0", "6.0.0"]) {
      const { page, close } = await open({
        until: v === "6.0.0" ? "new-app" : "home",
        prep: (pg) => pg.route(/\/version$/, (route) => {
          const b = fromSnapshot("ST7301", "owner", "/version").body;
          return route.fulfill(J({ ...b, guide_version: v, _fixture: "Phase 36" }));
        }),
      });
      await nav(page, "/profile");
      await page.waitForTimeout(2500);
      const dot = (await page.locator('[data-testid="settings-guide-newer"]').count()) > 0;
      const guideLine = await page.evaluate(() => (document.body.innerText.match(/Guide [^\n]*/) ?? [""])[0]);
      console.log("GUIDE", v, guideLine, page.url());
      note(16, `website guide ${v}: ${v === "5.7.0" ? "Settings dot (newer minor, D-41)" : "different major: 'Naya app chahiye' (D-43), no dot"}`, v === "5.7.0" ? dot : !dot && (await page.getByTestId("new-app").count()) === 1);
      await close();
    }
  },
};

const pick = process.argv.slice(2);
for (const g of pick.length ? pick : Object.keys(groups)) {
  R.length = 0;
  try {
    await groups[g]();
  } catch (e) {
    note(-1, `${g} stopped`, false, String(e.message ?? e).split("\n").slice(0, 3).join(" | "));
  }
  fs.writeFileSync(`/tmp/states36-${g}.json`, JSON.stringify(R, null, 1));
  console.log(`== ${g}: ${R.filter((x) => x.pass).length} pass, ${R.filter((x) => !x.pass).length} fail`);
}
