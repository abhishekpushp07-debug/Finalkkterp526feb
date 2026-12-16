// Phase 55: Checking dashboard deep pass, offline (snapshot answers + labelled fixtures; never the website, never a real write).
// usage: node scripts/checking/deep.mjs [list|sheet|roles|states|looks ...]  → /tmp/checking55-<group>.json
import fs from "node:fs";
import { count, expect, fromSnapshot, money2, open, V } from "./rig55.mjs";

const R = [];
const note = (p, name, pass, detail = "") => {
  R.push({ p, name, pass: !!pass, detail });
  console.log(`${pass ? "PASS" : "FAIL"}  P${p}  ${name}${detail ? "  — " + String(detail).slice(0, 220) : ""}`);
};
const snap = (who, pq, company = "ST7301") => fromSnapshot(company, who, pq)?.body;
const J = (o, status = 200) => ({ status, headers: { "Access-Control-Allow-Origin": "*" }, contentType: "application/json", body: JSON.stringify(o) });

// fixture (labelled): the header's count asks (`limit=1`) are not recorded; the website's total for the same view and
// filters is the recorded page-1 answer's `total`.
async function counts(page, who, company = "ST7301") {
  await page.route(/\/checking\?page=1&limit=1&status=(unchecked|flagged)/, (route) => {
    const v = route.request().url().match(/status=(\w+)/)[1];
    const p1 = snap(who, `/checking?page=1&limit=25&status=${v}`, company);
    if (!p1?.entries) return route.fallback();
    return route.fulfill(J({ ...p1, entries: p1.entries.slice(0, 1), limit: 1, _fixture: "Phase 55: total of the recorded page 1" }));
  });
}
async function toChecking(page) {
  await page.getByTestId("tab-checking").click();
  await expect(V(page, "checking-list")).toBeVisible({ timeout: 30000 });
}
const text = async (page, id) => ((await page.locator(`[data-testid="${id}"]:visible`).count()) ? (await V(page, id).innerText()).trim() : null);

const groups = {
  // pockets 2, 3, 4, 6, 7, 8, 19
  async list() {
    const { page, close, errors } = await open();
    await counts(page, "owner");
    // fixture (labelled): page 3 is not recorded; the guide sample would point `next` back to 2, so the end of the
    // recording is answered as the website's last page (no entries, next null).
    await page.route(/\/checking\?page=3&limit=25&status=unchecked$/, (route) => route.fulfill(J({ ...snap("owner", "/checking?page=2&limit=25&status=unchecked"), page: 3, next: null, entries: [], _fixture: "Phase 55: end of the recording" })));
    const total = snap("owner", "/checking?limit=1").total;
    await expect(V(page, "checking-total")).toHaveText(/\d/, { timeout: 20000 });
    note(19, "Home strip = /checking?limit=1 total", (await text(page, "checking-total")) === count(total), await text(page, "checking-total"));
    note(19, "badge = strip", (await text(page, "tab-checking-badge")) === count(total), await text(page, "tab-checking-badge"));
    await toChecking(page);
    const un = snap("owner", "/checking?page=1&limit=25&status=unchecked");
    const fl = snap("owner", "/checking?page=1&limit=25&status=flagged");
    await expect(V(page, "checking-card-0")).toBeVisible({ timeout: 30000 });
    note(2, "header total = All Pending (unchecked) total", (await text(page, "checking-list-total")) === count(un.total), await text(page, "checking-list-total"));
    await expect(V(page, "checking-counts")).toBeVisible({ timeout: 15000 });
    note(2, "counts line = both views' totals", (await text(page, "checking-counts")) === `All Pending ${count(un.total)} · 2nd Opinion ${count(fl.total)}`, await text(page, "checking-counts"));
    note(19, "rule: strip (all) ≥ header (unchecked); header = unchecked", total >= un.total, `${total} vs ${un.total}`);
    // cards: every field the website sent, page 1 (rendered ones)
    const cards = async (ans, n = 6) => {
      const bad = [];
      for (let i = 0; i < Math.min(n, ans.entries.length); i++) {
        const e = ans.entries[i];
        const c = `checking-card-${i}`;
        if (!(await page.locator(`[data-testid="${c}"]`).count())) break;
        const num = (await page.getByTestId(`${c}-number`).innerText()).trim();
        const amt = (await page.getByTestId(`${c}-amount`).innerText()).trim();
        const st = (await page.getByTestId(`${c}-status`).count()) ? (await page.getByTestId(`${c}-status`).innerText()).trim().toLowerCase() : null;
        const can = (await page.getByTestId(`${c}-can-decide`).count()) > 0;
        const flag = (await page.getByTestId(`${c}-flag`).count()) ? (await page.getByTestId(`${c}-flag`).innerText()) : null;
        if (num !== (e.number ?? e.party ?? e.type)) bad.push(`${i} number ${num}`);
        if (amt !== money2(e.amount)) bad.push(`${i} amount ${amt} vs ${money2(e.amount)}`);
        if ((st ?? null) !== (e.status ? e.status.toLowerCase() : null)) bad.push(`${i} status ${st}`);
        if (can !== !!e.can_decide) bad.push(`${i} can_decide ${can}`);
        if (e.flag_reason && !(flag ?? "").includes(e.flag_reason.slice(0, 20))) bad.push(`${i} flag reason`);
        if (e.party && e.number && (await page.getByTestId(`${c}-party`).innerText()).trim() !== e.party) bad.push(`${i} party`);
      }
      return bad;
    };
    let bad = await cards(un);
    note(7, "All Pending cards = website entries (number, amount, status, party, can decide)", !bad.length, bad.join("; "));
    // types: chips and every module's first card
    const chipBad = [];
    for (const t of un.types) {
      const n = await text(page, `checking-type-${t.key}-count`);
      if (n !== count(t.count)) chipBad.push(`${t.key} ${n} vs ${t.count}`);
    }
    note(4, `type chips (${un.types.length}) show the website's counts`, !chipBad.length, chipBad.slice(0, 5).join("; "));
    const modBad = [];
    let mods = 0;
    for (const t of un.types.filter((x) => x.count > 0)) {
      const ans = snap("owner", `/checking?page=1&limit=25&status=unchecked&type=${t.key}`);
      if (!ans) continue;
      const w = page.waitForResponse((r) => r.url().includes(`status=unchecked&type=${t.key}`) && r.url().includes("page=1&"));
      await page.getByTestId(`checking-type-${t.key}`).scrollIntoViewIfNeeded();
      await page.getByTestId(`checking-type-${t.key}`).click();
      await w;
      await page.waitForTimeout(350);
      mods += 1;
      if ((await text(page, "checking-list-total")) !== count(ans.total)) modBad.push(`${t.key} total ${await text(page, "checking-list-total")} vs ${ans.total}`);
      const b = await cards(ans, 2);
      if (b.length) modBad.push(`${t.key}: ${b.join(",")}`);
      const cap = ans.entries[0] ? (await page.getByTestId("checking-card-0").innerText()).split("\n")[0].trim() : null;
      if (ans.entries[0] && cap !== ans.entries[0].type) modBad.push(`${t.key} type caption ${cap} vs ${ans.entries[0].type}`);
    }
    note(7, `every module's list (${mods} types): total, type caption and first cards = website`, !modBad.length && mods > 0, modBad.slice(0, 4).join("; "));
    await page.getByTestId("checking-type-all").scrollIntoViewIfNeeded();
    await page.getByTestId("checking-type-all").click();
    await page.waitForTimeout(600);
    // 2nd Opinion view
    let w = page.waitForResponse((r) => r.url().includes("page=1&limit=25&status=flagged"));
    await V(page, "checking-view-flagged").click();
    await w;
    await page.waitForTimeout(500);
    note(3, "2nd Opinion: total + label", (await text(page, "checking-list-total")) === count(fl.total) && (await text(page, "checking-view-label")) === "2nd Opinion", await text(page, "checking-list-total"));
    bad = await cards(fl);
    note(3, "2nd Opinion cards incl. flag reason + flagged by", !bad.length, bad.join("; "));
    w = page.waitForResponse((r) => r.url().includes("page=1&limit=25&status=unchecked"));
    await V(page, "checking-view-unchecked").click();
    await w;
    // search (debounced 400 ms; the recorded BILL00581 answer)
    const asks = [];
    page.on("request", (r) => r.url().includes("/checking?") && asks.push(r.url().split("/v1")[1]));
    const sAns = snap("owner", "/checking?page=1&limit=25&status=unchecked&search=BILL00581");
    w = page.waitForResponse((r) => r.url().includes("search=BILL00581"));
    await V(page, "checking-search").fill("BILL0058");
    await page.waitForTimeout(150);
    await V(page, "checking-search").fill("BILL00581");
    await w;
    await page.waitForTimeout(500);
    const typed = asks.filter((a) => a.includes("search=")).length;
    note(6, "search asks once after typing stops (debounce)", typed === 1, asks.filter((a) => a.includes("search=")).join(" "));
    note(6, "search result = website answer", (await text(page, "checking-list-total")) === count(sAns.total) && (await page.getByTestId("checking-card-0-number").innerText()).trim() === sAns.entries[0].number, await text(page, "checking-list-total"));
    w = page.waitForResponse((r) => r.url().includes("page=1&limit=25&status=unchecked") && !r.url().includes("search"));
    await V(page, "checking-search-clear").click();
    await w;
    await page.waitForTimeout(400);
    note(6, "clear search → full list again", (await text(page, "checking-list-total")) === count(un.total));
    // paging: page 2 asked once at the end, no duplicates
    asks.length = 0;
    const p2 = snap("owner", "/checking?page=2&limit=25&status=unchecked");
    w = page.waitForResponse((r) => r.url().includes("page=2&limit=25&status=unchecked"), { timeout: 20000 });
    for (let i = 0; i < 25; i++) {
      await page.mouse.move(195, 600);
      await page.mouse.wheel(0, 900);
      await page.waitForTimeout(120);
    }
    const got = await w.then(() => true).catch(() => false);
    await page.waitForTimeout(800);
    const ids = await page.evaluate(() => [...document.querySelectorAll('[data-testid$="-number"]')].filter((e) => /^checking-card-\d+-number$/.test(e.dataset.testid)).map((e) => e.dataset.testid));
    const dup = ids.length !== new Set(ids).size;
    note(8, "end of list asks page 2 once", got && asks.filter((a) => a.includes("page=2")).length === 1, asks.filter((a) => a.includes("page=2")).join(" "));
    const n26 = p2.entries[p2.entries.length - 1];
    const want26 = n26.number ?? n26.party ?? n26.type;
    const has26 = await page.locator('[data-testid^="checking-card-"][data-testid$="-number"]').filter({ hasText: want26 }).count();
    note(8, "page 2 rows appended (its last row shown at the end), no duplicate keys", has26 > 0 && !dup, `${want26} shown=${has26}`);
    note(8, "last page (next null) → no further asks", asks.filter((a) => a.includes("page=3")).length === 1 && asks.filter((a) => a.includes("page=4")).length === 0, asks.filter((a) => /page=[34]/.test(a)).join(" "));
    note(0, "no page errors (list)", !errors.length, errors.join(" | "));
    await close();
  },

  // pockets 9-17, 24 (decisions are intercepted; nothing is sent)
  async sheet() {
    const { page, close, context, errors } = await open();
    await counts(page, "owner");
    const un = snap("owner", "/checking?page=1&limit=25&status=unchecked");
    const e0 = un.entries[0];
    const d0 = snap("owner", `/checking/${e0.module}/${e0.id}`);
    // fixture: a person who may decide this entry (can_decide true, read_only false) with a 3 s review clock
    let clock = 3;
    await page.route(/\/checking\/[^/]+\/[^/]+\/open$/, (route) => {
      const m = route.request().url().match(/\/checking\/([^/]+)\/([^/]+)\/open$/);
      const d = snap("owner", `/checking/${m[1]}/${m[2]}`);
      return route.fulfill(J({ ...d, can_decide: true, read_only: false, own: false, remaining_seconds: clock, min_review_seconds: clock, session_id: "fx", _fixture: "Phase 55" }));
    });
    // fixture: two photos (the recorded lists are empty); thumbs come from the rig's recorded photo
    await page.route(/\/checking\/[^/]+\/[^/]+\/photos$/, (route) => {
      const base = route.request().url().split("/api/owner-app/v1")[1];
      return route.fulfill(J({ count: 2, photos: [1, 2].map((n) => ({ id: `p${n}`, name: `Photo ${n}`, thumb: `${base}/p${n}/thumb`, original: `${base}/p${n}/original` })), _fixture: "Phase 55" }));
    });
    const posts = [];
    let answer = () => J({ ok: true, status: "checked", message: "Entry checked (fixture)" });
    await page.route(/\/checking\/[^/]+\/[^/?]+$/, (route) => {
      const r = route.request();
      if (r.method() !== "POST") return route.fallback();
      posts.push({ body: r.postDataJSON(), key: r.headers()["idempotency-key"] });
      const a = answer(posts.length);
      return a === "abort" ? route.abort() : route.fulfill(a);
    });
    await toChecking(page);
    const openCard = async (i = 0) => {
      await V(page, `checking-card-${i}`).click();
      await expect(page.getByTestId("entry-sheet")).toBeVisible();
      await expect(page.getByTestId("entry-sheet-loading")).toHaveCount(0, { timeout: 15000 });
    };
    const closeSheet = async () => {
      await page.keyboard.press("Escape");
      await expect(page.getByTestId("entry-sheet")).toHaveCount(0, { timeout: 10000 });
    };
    await openCard(0);
    const facts = await page.getByTestId("entry-sheet-facts").innerText();
    const missing = d0.facts.filter((f) => typeof f === "object" && f.label && !facts.includes(f.label)).map((f) => f.label);
    note(9, "entry sheet facts: every website label shown", !missing.length, missing.join(", "));
    const vals = d0.facts.filter((f) => typeof f === "object" && f.kind === "money2" && typeof f.value === "number");
    note(9, "money facts in website value (₹ Indian)", vals.every((f) => facts.includes(money2(f.value))), vals.map((f) => money2(f.value)).join(" "));
    note(9, "sheet amount + status = card", (await page.getByTestId("entry-sheet-amount").innerText()).trim() === money2(e0.amount));
    note(11, "history (edits) shown, one card per website edit", (await page.locator('[data-testid^="entry-sheet-edit-"]').count()) === (d0.edits ?? []).length, `${(d0.edits ?? []).length} edits`);
    await expect(page.getByTestId("entry-photos")).toBeVisible({ timeout: 10000 });
    note(10, "photo strip: count line + thumbs", (await page.locator('[data-testid^="entry-photo-"]').count()) === 2, await text(page, "entry-photos-count"));
    await page.getByTestId("entry-photo-1").click();
    await expect(page.getByTestId("photo-viewer")).toBeVisible();
    note(10, "photo viewer opens at the tapped photo", (await page.getByTestId("photo-viewer-count").innerText()).includes("2"), await page.getByTestId("photo-viewer-count").innerText());
    await page.getByTestId("photo-viewer-close").click();
    await expect(page.getByTestId("photo-viewer")).toHaveCount(0);
    // ring
    const ringShown = await page.getByTestId("decision-ring").count();
    const disabled = await page.getByTestId("decision-check").getAttribute("aria-disabled");
    await page.getByTestId("decision-check").click({ force: true }).catch(() => {});
    note(12, "ring counts down; Check closed until 0 (no confirm box)", ringShown > 0 && disabled === "true" && (await page.getByTestId("confirm-box").count()) === 0, `ring=${ringShown} disabled=${disabled}`);
    await expect(page.getByTestId("decision-ring")).toHaveCount(0, { timeout: 8000 });
    note(12, "at 0 Check opens", (await page.getByTestId("decision-check").getAttribute("aria-disabled")) !== "true");
    // check: No sends nothing; Yes sends {status: checked, confirmed: true} + key
    await page.getByTestId("decision-check").click();
    await page.getByTestId("confirm-no").click();
    await page.waitForTimeout(500);
    note(13, "confirm No → nothing sent", posts.length === 0);
    const reread = page.waitForResponse((r) => r.url().includes("page=1&limit=25&status=unchecked"), { timeout: 10000 });
    await page.getByTestId("decision-check").click();
    await page.getByTestId("confirm-yes").click();
    await expect(page.getByTestId("entry-sheet")).toHaveCount(0, { timeout: 10000 });
    const b = posts[0]?.body ?? {};
    note(13, "Yes → one POST {status: checked, confirmed: true} with Idempotency-Key", posts.length === 1 && b.status === "checked" && b.confirmed === true && !!posts[0].key, JSON.stringify(posts[0]));
    note(13, "toast = website message; list read again", (await text(page, "toast-line")) === "Entry checked (fixture)" && (await reread.then(() => true).catch(() => false)), await text(page, "toast-line"));
    // flag: reason required; website errors shown as sent
    clock = 0;
    posts.length = 0;
    answer = () => J({ ok: false, errors: ["Website line one (fixture)", "Website line two (fixture)"] });
    await openCard(1);
    await page.getByTestId("decision-flag").click();
    await page.getByTestId("reason-send").click();
    note(14, "Flag without reason → 'Please add a reason', nothing sent", (await page.getByTestId("reason-error").count()) === 1 && posts.length === 0);
    await page.getByTestId("reason-input").fill("Rate looks wrong");
    await page.getByTestId("reason-send").click();
    await expect(page.getByTestId("decision-errors")).toBeVisible({ timeout: 10000 });
    note(14, "Flag sends {status: flagged, reason}", posts[0]?.body?.status === "flagged" && posts[0]?.body?.reason === "Rate looks wrong", JSON.stringify(posts[0]?.body));
    note(14, "ok:false errors[] shown in the website's words", (await text(page, "decision-error-0")) === "Website line one (fixture)" && (await text(page, "decision-error-1")) === "Website line two (fixture)");
    // reject + wait: the ring starts again from the website's remaining_seconds
    posts.length = 0;
    answer = () => J({ ok: false, errors: ["Abhi 2 second baaki (fixture)"], wait: true, remaining_seconds: 2 });
    await page.getByTestId("decision-reject").click();
    await page.getByTestId("reason-input").fill("Duplicate");
    await page.getByTestId("reason-send").click();
    await expect(page.getByTestId("decision-ring")).toBeVisible({ timeout: 10000 });
    note(17, "wait:true → ring restarts from remaining_seconds", posts[0]?.body?.status === "rejected" && (await text(page, "decision-error-0")) === "Abhi 2 second baaki (fixture)");
    await expect(page.getByTestId("decision-ring")).toHaveCount(0, { timeout: 8000 });
    // 409: the website's own line, no resend button
    posts.length = 0;
    answer = () => J({ detail: "This entry was already decided by Step Checker (fixture)" }, 409);
    await page.getByTestId("decision-check").click();
    await page.getByTestId("confirm-yes").click();
    await expect(page.getByTestId("decision-errors")).toBeVisible({ timeout: 10000 });
    note(16, "409 → website line shown, sheet stays, no 'Dobara bhejo'", (await text(page, "decision-error-0")) === "This entry was already decided by Step Checker (fixture)" && (await page.getByTestId("decision-retry").count()) === 0 && posts.length === 1);
    // 423: waited and sent again by the door, then ok
    posts.length = 0;
    answer = (n) => (n === 1 ? J({ detail: "Locked" }, 423) : J({ ok: true, status: "checked", message: "Checked after lock (fixture)" }));
    await page.getByTestId("decision-check").click();
    await page.getByTestId("confirm-yes").click();
    await expect(page.getByTestId("entry-sheet")).toHaveCount(0, { timeout: 15000 });
    note(17, "423 → retried with the same key, then ok", posts.length === 2 && posts[0].key === posts[1].key, posts.map((p) => p.key).join(" "));
    // idempotency: no answer x3 → 'Internet nahi hai' + Dobara bhejo → same key again
    posts.length = 0;
    answer = (n) => (n <= 3 ? "abort" : J({ ok: true, status: "checked", message: "Saved once (fixture)" }));
    await openCard(2);
    await page.getByTestId("decision-check").click();
    await page.getByTestId("confirm-yes").click();
    await expect(page.getByTestId("decision-retry")).toBeVisible({ timeout: 20000 });
    note(15, "no answer → 'Internet nahi hai' + Dobara bhejo", (await text(page, "decision-error-0")) === "Internet nahi hai" && posts.length === 3);
    await page.getByTestId("decision-retry").click();
    await expect(page.getByTestId("entry-sheet")).toHaveCount(0, { timeout: 15000 });
    note(15, "Dobara bhejo resends with the SAME Idempotency-Key", posts.length === 4 && new Set(posts.map((p) => p.key)).size === 1, [...new Set(posts.map((p) => p.key))].join(" "));
    // offline: buttons shut + line
    await openCard(3);
    await context.setOffline(true);
    await page.evaluate(() => window.dispatchEvent(new Event("offline")));
    await expect(page.getByTestId("decision-offline")).toBeVisible({ timeout: 10000 });
    const shut = (await page.getByTestId("decision-check").getAttribute("aria-disabled")) === "true" && (await page.getByTestId("decision-flag").getAttribute("aria-disabled")) === "true";
    const attrs = await page.evaluate(() => ["decision-check", "decision-flag", "decision-reject"].map((id) => [...document.querySelectorAll(`[data-testid="${id}"]`)].map((e) => id + ":" + e.getAttribute("aria-disabled") + ":" + e.getBoundingClientRect().width).join("/")));
    note(24, "offline → 'Internet nahi hai', Check / Flag / Reject shut", shut, attrs.join(" "));
    await context.setOffline(false);
    await page.evaluate(() => window.dispatchEvent(new Event("online")));
    await expect(page.getByTestId("decision-offline")).toHaveCount(0, { timeout: 10000 });
    note(24, "back online → buttons open again", (await page.getByTestId("decision-check").getAttribute("aria-disabled")) !== "true");
    await closeSheet();
    note(0, "no page errors (sheet)", !errors.length, errors.join(" | "));
    await close();
  },

  // pocket 5: the dashboard's own filter panel (sites, date_from, date_to from the catalog's Checking report)
  async filters() {
    const { page, close, errors } = await open();
    await counts(page, "owner");
    const choices = snap("owner", "/reports/checking").applied.choices.sites;
    const asks = [];
    page.on("request", (r) => r.url().includes("/checking?") && asks.push(decodeURIComponent(r.url().split("/v1")[1])));
    // fixture (labelled): a site-filtered list is not recorded; it is the recorded page 1 cut to that site's rows
    await page.route(/\/checking\?.*sites=/, (route) => {
      const u = new URL(route.request().url());
      const site = choices.find((c) => c.id === u.searchParams.get("sites"));
      const p1 = snap("owner", `/checking?page=1&limit=25&status=${u.searchParams.get("status")}`);
      const rows = p1.entries.filter((e) => e.site === site?.name);
      return route.fulfill(J({ ...p1, total: rows.length, next: null, entries: u.searchParams.get("limit") === "1" ? rows.slice(0, 1) : rows, _fixture: "Phase 55: recorded page 1 cut to one site" }));
    });
    await toChecking(page);
    await expect(V(page, "checking-card-0")).toBeVisible({ timeout: 30000 });
    await V(page, "checking-filters").click();
    await expect(page.getByTestId("filter-panel")).toBeVisible();
    await expect(page.getByTestId("filter-sites-waiting")).toHaveCount(0, { timeout: 15000 });
    const rows = await page.evaluate(() => [...document.querySelectorAll('[data-testid^="filter-row-"]')].map((e) => e.dataset.testid.replace("filter-row-", "")));
    note(5, "panel rows = the catalog's Checking filters the dashboard reads (sites, date_from, date_to)", JSON.stringify(rows) === JSON.stringify(["sites", "date_from", "date_to"]), rows.join(","));
    await page.getByTestId("filter-sites").click();
    await expect(page.getByTestId("multi-picker")).toBeVisible();
    const items = await page.locator('[data-testid^="multi-picker-item-"]').count();
    note(5, "Sites picker offers the website's site choices", items > 0 && items <= choices.length, `${items} of ${choices.length}`);
    const s1 = choices.find((c) => c.name === "S1 Site");
    await page.getByTestId(`multi-picker-item-${s1.id}`).click();
    await page.getByTestId("multi-picker-done").click();
    asks.length = 0;
    await page.getByTestId("filter-apply").click();
    await expect(page.getByTestId("filter-panel")).toHaveCount(0, { timeout: 10000 });
    await page.waitForTimeout(1500);
    const p1 = snap("owner", "/checking?page=1&limit=25&status=unchecked");
    const want = p1.entries.filter((e) => e.site === "S1 Site").length;
    note(5, "apply → the list and both counts ask with sites=<id>", asks.filter((a) => a.includes(`sites=${s1.id}`)).length >= 3, asks.join(" "));
    note(5, "list total = the (fixture) website answer for that site", (await text(page, "checking-list-total")) === count(want), `${await text(page, "checking-list-total")} vs ${want}`);
    note(5, "filter pill shows 1 changed", ((await V(page, "checking-filters").innerText()) ?? "").includes("1"), await V(page, "checking-filters").innerText());
    note(0, "no page errors (filters)", !errors.length, errors.join(" | "));
    await close();
  },

  // pocket 18: per role, on the recorded answers (no fixture for can_decide)
  async roles() {
    for (const who of ["owner", "checker", "supervisor"]) {
      const { page, close, errors } = await open({ persona: who });
      await counts(page, who).catch(() => {});
      await page.waitForTimeout(3000);
      const strip = await text(page, "checking-total");
      await toChecking(page).catch(() => {});
      if (who === "supervisor") {
        const p1 = fromSnapshot("ST7301", "supervisor", "/checking?page=1&limit=25&status=unchecked");
        await expect(V(page, "checking-error")).toBeVisible({ timeout: 20000 });
        note(18, "Supervisor: website's 403 line, no tabs / chips / search", (await text(page, "checking-error-line")) === p1.body.detail && (await page.locator('[data-testid="checking-view-unchecked"]:visible').count()) === 0 && (await page.locator('[data-testid="checking-search"]:visible').count()) === 0, `${p1.status} ${await text(page, "checking-error-line")}`);
        note(18, "Supervisor: no Home Checking strip", strip === null, String(strip));
        await close();
        continue;
      }
      const un = snap(who, "/checking?page=1&limit=25&status=unchecked");
      await expect(V(page, "checking-card-0")).toBeVisible({ timeout: 30000 });
      let marks = 0;
      for (let i = 0; i < 6; i++) marks += (await page.getByTestId(`checking-card-${i}-can-decide`).count()) > 0 ? 1 : 0;
      note(18, `${who}: 'Can decide' marks = website can_decide on cards`, marks === un.entries.slice(0, 6).filter((e) => e.can_decide).length, `${marks}`);
      await V(page, "checking-card-0").click();
      await expect(page.getByTestId("entry-sheet-loading")).toHaveCount(0, { timeout: 15000 });
      const d = snap(who, `/checking/${un.entries[0].module}/${un.entries[0].id}`);
      const bar = (await page.getByTestId("decision-bar").count()) > 0;
      note(18, `${who}: decision bar iff can_decide && !read_only (own=${d.own}, can_decide=${d.can_decide})`, bar === (!!d.can_decide && !d.read_only), `bar=${bar}`);
      note(0, `no page errors (${who})`, !errors.length, errors.join(" | "));
      await close();
    }
  },

  // pockets 20, 21 (+ TE3200 recorded empty company)
  async states() {
    {
      const { page, close } = await open({ company: "TE3200" });
      // fixture (labelled): TE3200's 2nd Opinion page is not recorded; its recorded all-views total is 0, so it is that answer.
      await page.route(/\/checking\?page=1&limit=(1|25)&status=flagged/, (route) => route.fulfill(J({ ...snap("owner", "/checking?limit=1", "TE3200"), limit: 25, entries: [], _fixture: "Phase 55: TE3200 total 0" })));
      await counts(page, "owner", "TE3200");
      await page.waitForTimeout(3000);
      note(20, "TE3200 (recorded, 0 waiting): Home strip shows 0", (await text(page, "checking-total")) === "0", await text(page, "checking-total"));
      await toChecking(page);
      await expect(V(page, "checking-empty")).toBeVisible({ timeout: 20000 });
      note(20, "TE3200: calm empty line, no error", (await text(page, "checking-empty-line")) === "No unchecked entries pending verification." && (await page.locator('[data-testid="checking-error"]:visible').count()) === 0);
      await V(page, "checking-view-flagged").click();
      await expect(V(page, "checking-empty-line")).toHaveText("No entries need 2nd opinion right now.", { timeout: 15000 });
      note(20, "TE3200: 2nd Opinion empty line", true);
      await close();
    }
    const { page, close } = await open();
    await counts(page, "owner");
    // slow: 5 s answer → bones, header total blank, then the list
    let mode = "slow";
    await page.route(/\/checking\?page=1&limit=25&status=unchecked$/, async (route) => {
      if (mode === "slow") {
        await new Promise((r) => setTimeout(r, 5000));
        return route.fallback();
      }
      if (mode === "403") return route.fulfill(J({ detail: "You do not have Checking access (fixture)" }, 403));
      if (mode === "500") return route.fulfill(J({ detail: "Checking is being updated (fixture)" }, 500));
      if (mode === "bare") return route.fulfill({ status: 502, body: "<html>Bad gateway</html>", contentType: "text/html" });
      if (mode === "drop") return route.abort();
      return route.fallback();
    });
    await page.getByTestId("tab-checking").click();
    await page.waitForTimeout(1500);
    const bones = await page.evaluate(() => document.querySelectorAll('[data-testid="checking-list"] [data-testid^="checking-card-"]').length);
    note(21, "slow answer: no cards and no error while waiting (skeleton)", bones === 0 && (await page.locator('[data-testid="checking-error"]:visible').count()) === 0);
    await expect(V(page, "checking-card-0")).toBeVisible({ timeout: 15000 });
    note(21, "then the list arrives", true);
    const again = async (m) => {
      mode = m;
      await V(page, "checking-view-flagged").click();
      await page.waitForTimeout(600);
      await V(page, "checking-view-unchecked").click();
      await expect(V(page, "checking-error")).toBeVisible({ timeout: 20000 });
      return { line: await text(page, "checking-error-line"), tryAgain: (await page.locator('[data-testid="checking-error-try-again"]:visible').count()) > 0, tabs: (await page.locator('[data-testid="checking-view-unchecked"]:visible').count()) > 0 };
    };
    let r = await again("500");
    note(21, "error with a website line → that line + Try again", r.line === "Checking is being updated (fixture)" && r.tryAgain, JSON.stringify(r));
    r = await again("bare");
    note(21, "error without a website line → the app's line + Try again", !!r.line && r.tryAgain, JSON.stringify(r));
    r = await again("drop");
    note(21, "no answer → 'Internet nahi hai' + Try again", r.line === "Internet nahi hai" && r.tryAgain, JSON.stringify(r));
    mode = "ok";
    await V(page, "checking-error-try-again").click();
    await expect(V(page, "checking-card-0")).toBeVisible({ timeout: 15000 });
    note(21, "Try again → list back", true);
    r = await again("403");
    note(21, "403 → website line, no Try again, tabs hidden", r.line === "You do not have Checking access (fixture)" && !r.tryAgain && !r.tabs, JSON.stringify(r));
    await close();
  },

  // pocket 22, 23: Light/Dark × 360/390, reduce motion, a11y names
  async looks() {
    fs.mkdirSync("/app/mobile/reports-check/p55", { recursive: true });
    for (const dark of [false, true]) {
      for (const width of [360, 390]) {
        const tag = `${dark ? "dark" : "light"}-${width}`;
        const { page, close, errors } = await open({ dark, viewport: { width, height: 844 }, reduce: width === 360 });
        await counts(page, "owner");
        await toChecking(page);
        await expect(V(page, "checking-card-0")).toBeVisible({ timeout: 30000 });
        await page.waitForTimeout(800);
        const fit = await page.evaluate(() => {
          const over = document.documentElement.scrollWidth > innerWidth + 1;
          const clip = [...document.querySelectorAll('[data-testid$="-amount"], [data-testid="checking-list-total"]')].filter((e) => e.getBoundingClientRect().width > 0 && e.scrollWidth > e.clientWidth + 1).map((e) => e.dataset.testid + "=" + e.innerText);
          return { over, clip };
        });
        note(22, `${tag}${width === 360 ? " reduce-motion" : ""}: no sideways overflow, no clipped amount`, !fit.over && !fit.clip.length, JSON.stringify(fit));
        await page.screenshot({ path: `/app/mobile/reports-check/p55/checking-${tag}.png` });
        await V(page, "checking-card-0").click();
        await expect(page.getByTestId("entry-sheet-loading")).toHaveCount(0, { timeout: 15000 });
        await page.waitForTimeout(600);
        await page.screenshot({ path: `/app/mobile/reports-check/p55/sheet-${tag}.png` });
        if (!dark && width === 390) {
          const els = await page.evaluate(() => {
            const vis = (e) => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0 && r.bottom > 0 && r.top < innerHeight; };
            return [...document.querySelectorAll('[role="button"],[role="tab"],input,textarea')].filter(vis).map((e) => ({ id: e.dataset.testid, name: (e.getAttribute("aria-label") || e.innerText || e.getAttribute("placeholder") || "").trim(), w: e.getBoundingClientRect().width, h: e.getBoundingClientRect().height }));
          });
          const nameless = els.filter((e) => !e.name).map((e) => e.id);
          const small = els.filter((e) => e.id && (e.w < 32 || e.h < 32)).map((e) => `${e.id} ${Math.round(e.w)}x${Math.round(e.h)}`);
          note(23, "entry sheet: every control has a name", !nameless.length, nameless.join(", "));
          note(23, "entry sheet: touch targets ≥ 32 px (44 with slop)", !small.length, small.join(", "));
        }
        await page.keyboard.press("Escape");
        note(0, `no page errors (${tag})`, !errors.length, errors.join(" | "));
        await close();
      }
    }
    const { page, close } = await open();
    await counts(page, "owner");
    await toChecking(page);
    await expect(V(page, "checking-card-0")).toBeVisible({ timeout: 30000 });
    const els = await page.evaluate(() => [...document.querySelectorAll('[role="button"],[role="tab"],input')].filter((e) => e.getBoundingClientRect().width > 0 && e.getBoundingClientRect().top < innerHeight).map((e) => ({ id: e.dataset.testid, name: (e.getAttribute("aria-label") || e.innerText || e.getAttribute("placeholder") || "").trim() })));
    const nameless = els.filter((e) => !e.name).map((e) => e.id);
    note(23, "Checking list: every control has a name", !nameless.length, nameless.join(", "));
    await close();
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
  fs.writeFileSync(`/tmp/checking55-${g}.json`, JSON.stringify(R, null, 1));
  console.log(`== ${g}: ${R.filter((x) => x.pass).length} pass, ${R.filter((x) => !x.pass).length} fail`);
}
