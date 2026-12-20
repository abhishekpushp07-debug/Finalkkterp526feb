// Phase 78 REQ-1222 (test-side, snapshot answers, zero writes): every website `open` — a tile's items[i].open and a whole
// table's block.open (tap its first line) — on all 147 screens; the tap must open the target report with exactly the open's params.
// usage: node scripts/p78/open78.mjs k/N → /tmp/p78/open-<k>.json
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";

const [k, n] = (process.argv[2] ?? "0/1").split("/").map(Number);
const SNAP = "/app/mobile/.snapshot/ST7301/owner/";
const man = JSON.parse(fs.readFileSync(SNAP + "manifest.json", "utf8")).answers;
const body = (p) => (man[p] ? JSON.parse(fs.readFileSync(SNAP + man[p].file, "utf8")).body : null);
const list = JSON.parse(fs.readFileSync(new URL("../p76/screens76.json", import.meta.url), "utf8"));
const cases = [];
for (const [kind, rid] of list) {
  (body(`/reports/${rid}`)?.blocks ?? []).forEach((b, i) => {
    if (b.open && b.type === "table") cases.push({ kind, rid, tid: `row-b-${i}-r0`, open: b.open, where: "table" });
    (b.items ?? []).forEach((t, j) => t?.open && !t.lock && cases.push({ kind, rid, tid: `block-b-${i}-tile-${j}`, open: t.open, where: "tile" }));
  });
}
const redo = process.env.REDO ? new Set(JSON.parse(fs.readFileSync(process.env.REDO, "utf8"))) : null;
const mine = cases.filter((c, i) => (redo ? redo.has(`${c.rid}|${c.tid}`) : true) && i % n === k);
const { browser, page } = await open({});
const seen = [];
page.on("request", (r) => { if (r.url().includes("/api/owner-app/v1/reports/")) seen.push(decodeURIComponent(r.url().split("/api/owner-app/v1")[1])); });
const go = async (p, ms) => { await page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate", { state: history.state })); }, p); await page.waitForTimeout(ms); };
const out = [];
for (const c of mine) {
  const row = { ...c, ok: false };
  try {
    await go("/all-reports", 400);
    await go(`/report/${c.rid}`, 2600);
    const el = page.locator(`[data-testid="${c.tid}"]:visible`).first();
    await page.mouse.move(195, 500);
    for (let i = 0; i < 40 && !(await el.count()); i++) { await page.mouse.wheel(0, 650); await page.waitForTimeout(220); } // the list draws lines as they come
    await el.scrollIntoViewIfNeeded({ timeout: 8000 });
    const before = seen.length;
    await el.click();
    await page.waitForTimeout(1800);
    const asked = seen.slice(before).find((s) => s.includes(`/reports/${c.open.report}`)) ?? null;
    const q = asked && asked.includes("?") ? Object.fromEntries(asked.split("?")[1].split("&").map((x) => x.split("="))) : {};
    const want = Object.fromEntries(Object.entries(c.open.params ?? {}).map(([a, b]) => [a, Array.isArray(b) ? b.join(",") : String(b)]));
    Object.assign(row, { asked, path: await page.evaluate(() => location.pathname), ok: !!asked && Object.entries(want).every(([a, b]) => q[a] === b) });
  } catch (e) {
    row.error = String(e).slice(0, 140);
  }
  out.push(row);
  fs.mkdirSync("/tmp/p78", { recursive: true });
  fs.writeFileSync(`/tmp/p78/open-${k}.json`, JSON.stringify(out));
}
console.log("cases", cases.length, "mine", mine.length, "ok", out.filter((r) => r.ok).length);
await browser.close();
