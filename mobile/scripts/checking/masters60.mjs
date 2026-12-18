// Phase 60 pocket 5: the masters change form after the lint fix (held → markStale / takeStale / holdRow), offline
// (snapshot answers; the save answers are fixtures through page.route). Proves, on the same screens:
//  1 a change form opens with the picked row (holdRow)     2 refused save → its lines, form stays
//  3 409 → the website line, Back → the list is read again (markStale + takeStale)
//  4 good save → toast, back to the list, the list is read again   5 a plain Back (no save) does not read it again
// usage: node scripts/checking/masters60.mjs
import { chromium, expect, open, V } from "./rig55.mjs";

const { EXE } = await import("../offline-checks/run.mjs");
const browser = await chromium.launch({ executablePath: EXE });
const s = await open({ browser });
const p = s.page;
let pass = 0, fail = 0;
const note = (n, what, ok, extra = "") => { if (ok) pass++; else fail++; console.log(`${ok ? "PASS" : "FAIL"} ${n} ${what}${extra ? " · " + extra : ""}`); };
const nav = (path) => p.evaluate((x) => { history.pushState({}, "", x); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, path);
const KEY = "item";
let lists = 0;
p.on("request", (r) => { if (r.method() === "GET" && new RegExp(`/masters/${KEY}\\?`).test(r.url())) lists++; });
let answer = null;
await p.route(new RegExp(`/api/owner-app/v1/masters/${KEY}/[^/?]+$`), (route) => (route.request().method() === "PUT" && answer ? route.fulfill(answer()) : route.fallback()));
const J = (body, status = 200) => () => ({ status, contentType: "application/json", body: JSON.stringify(body) });

try {
  await nav(`/master/${KEY}`);
  const row = p.locator('[data-testid^="master-row-"]:visible:not([data-testid$="-status"])').first();
  await expect(row).toBeVisible({ timeout: 30000 });
  const rowId = (await row.getAttribute("data-testid")).replace("master-row-", "");
  const openForm = async () => {
    await V(p, `master-row-${rowId}`).click();
    await expect(V(p, "master-change")).toBeVisible({ timeout: 10000 });
    await V(p, "master-change").click();
    await expect(V(p, "master-form-save")).toBeVisible({ timeout: 10000 });
    await p.waitForTimeout(500);
  };
  await openForm();
  const title = await V(p, "master-form-title").innerText();
  note(1, "change form opens with the picked row", /badlo/.test(title), title);

  answer = J({ ok: false, errors: ["Rate must be a number (fixture)"] });
  await V(p, "master-form-save").click();
  await expect(p.getByText("Rate must be a number (fixture)").first()).toBeVisible({ timeout: 10000 });
  note(2, "refused save → its line, the form stays", (await V(p, "master-form-save").count()) === 1);

  const before409 = lists;
  answer = J({ detail: "Kisi ne badal diya — dobara kholiye" }, 409);
  await V(p, "master-form-save").click();
  await expect(p.getByText("Kisi ne badal diya — dobara kholiye").first()).toBeVisible({ timeout: 10000 });
  await V(p, "back-button").click();
  await expect(V(p, "master-rows")).toBeVisible({ timeout: 10000 });
  await p.waitForTimeout(1500);
  note(3, "409 → line; Back → the list is read again", lists === before409 + 1, `list reads ${before409} → ${lists}`);

  await openForm();
  const beforeOk = lists;
  answer = J({ ok: true, message: "Item saved (fixture)" });
  await V(p, "master-form-save").click();
  await expect(p.getByText("Item saved (fixture)").first()).toBeVisible({ timeout: 10000 });
  await expect(V(p, "master-rows")).toBeVisible({ timeout: 10000 });
  await p.waitForTimeout(1500);
  note(4, "good save → toast, back on the list, read again", lists === beforeOk + 1 && (await V(p, "master-form-save").count()) === 0, `list reads ${beforeOk} → ${lists}`);

  const beforePlain = lists;
  await openForm();
  await V(p, "back-button").click();
  await expect(V(p, "master-rows")).toBeVisible({ timeout: 10000 });
  await p.waitForTimeout(1500);
  note(5, "plain Back (no save) → not read again", lists === beforePlain, `list reads ${beforePlain} → ${lists}`);
} catch (e) {
  fail++;
  console.log("FAIL", String(e.message).split("\n")[0]);
}
await browser.close();
console.log(`== masters60: ${pass} pass, ${fail} fail`);
