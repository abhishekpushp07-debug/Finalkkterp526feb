// Phase 58 pocket 7b check (snapshot answers, never the website): the Files pill in a long report's title bar opens the
// same Excel / PDF buttons; a tap asks exactly the address the footer button asks; the footer buttons are still there;
// the pill is absent when the catalog lists no files. usage: node scripts/look/files7b.mjs → look/v5/7b-*.png
import { chromium, expect, open, V } from "../checking/rig55.mjs";

const J = (o, status = 200) => ({ status, headers: { "Access-Control-Allow-Origin": "*" }, contentType: "application/json", body: JSON.stringify(o) });
const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, path);
const { EXE } = await import("../offline-checks/run.mjs");
const browser = await chromium.launch({ executablePath: EXE });
let pass = 0, fail = 0;
const ok = (c, m) => { console.log(c ? "PASS" : "FAIL", m); c ? pass++ : fail++; };
for (const dark of [false, true]) {
  const mode = dark ? "dark" : "light";
  const s = await open({ dark, reduce: true, browser });
  const p = s.page;
  const asks = [];
  // fixture: Audit Trail's whole-range Excel is the website's 5.5 §3 409 line
  await p.route(/\/reports\/audit-trail\/files\/excel/, (r) => { asks.push(new URL(r.request().url()).pathname + new URL(r.request().url()).search); return r.fulfill(J({ detail: "Is export me 10,000 se zyada entries hain. Tareekh ya site chhoti karke dobara try karein. (fixture)" }, 409)); });
  try {
    await nav(p, "/report/audit-trail");
    await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 30000 });
    await expect(V(p, "report-files-pill")).toBeVisible({ timeout: 10000 });
    const box = await V(p, "report-files-pill").boundingBox();
    ok(box && box.y < 120 && box.height >= 44, `${mode}: Files pill in the title bar (y ${Math.round(box?.y)}, ${Math.round(box?.height)} px tall)`);
    await V(p, "report-files-pill").click();
    await expect(V(p, "files-sheet")).toBeVisible({ timeout: 10000 });
    ok((await p.getByTestId("files-sheet-excel").count()) === 1 && (await p.getByTestId("files-sheet-pdf").count()) === 1, `${mode}: the sheet has the Excel and PDF buttons`);
    await p.waitForTimeout(800);
    await p.screenshot({ path: `/app/mobile/look/v5/7b-files-sheet-${mode}.png`, animations: "disabled" });
    await V(p, "files-sheet-excel").click();
    await expect(V(p, "files-sheet-excel-error")).toBeVisible({ timeout: 15000 });
    ok(asks.length === 1 && asks[0] === "/api/owner-app/v1/reports/audit-trail/files/excel" || asks.length === 1 && asks[0].endsWith("/reports/audit-trail/files/excel"), `${mode}: one ask, the footer's address — ${asks.join(",")}`);
    ok(/10,000/.test(await V(p, "files-sheet-excel-error").innerText()), `${mode}: the website's 409 line shows under the button`);
    await p.screenshot({ path: `/app/mobile/look/v5/7b-files-409-${mode}.png`, animations: "disabled" });
    await p.keyboard.press("Escape");
    await p.waitForTimeout(600);
    // the footer buttons stay: a short report with files (Loan & Interest) shows both the pill and the footer buttons
    await nav(p, "/home");
    await p.waitForTimeout(700);
    await nav(p, "/report/loan-interest");
    await expect(V(p, "report-files-pill")).toBeVisible({ timeout: 30000 });
    const foot = p.locator('[data-testid="report-file-excel"]');
    for (let i = 0; i < 12 && !(await foot.count()); i++) { await p.mouse.wheel(0, 1500); await p.waitForTimeout(400); }
    ok((await foot.count()) === 1, `${mode}: footer Excel button still drawn at the list end (Loan & Interest)`);
    // no files in the catalog (Current Status) → no pill
    await nav(p, "/home");
    await p.waitForTimeout(700);
    await nav(p, "/report/current-status");
    await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 30000 });
    ok((await p.getByTestId("report-files-pill").count()) === 0, `${mode}: no Files pill where the catalog lists no files (Current Status)`);
  } catch (e) {
    ok(false, `${mode}: ${String(e.message).split("\n")[0]}`);
  }
  await s.close();
}
await browser.close();
console.log(`== 7b: ${pass} pass, ${fail} fail`);
