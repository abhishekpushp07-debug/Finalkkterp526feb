// Phase 86 (test-side, snapshot answers + in-browser fixtures, ZERO writes: every decision is answered here, never sent):
// 8 Checking screens (light / dark), ok → liquid done + next, refusal → website words + entry kept, the request log,
// and the 500-entry list fps at 4× CPU.
// usage: node scripts/p86/check86.mjs [--dark] [--fps] → reports-check/checking86/<mode>-*.jpg + CHECK86 json line
import fs from "node:fs";
import { open } from "../a11y/rig.mjs";

const dark = process.argv.includes("--dark");
const onlyFps = process.argv.includes("--fps");
const mode = dark ? "dark" : "light";
const dir = "/app/mobile/reports-check/checking86";
fs.mkdirSync(dir, { recursive: true });
const SNAP = "/app/mobile/.snapshot/ST7301/owner/";
const MAN = JSON.parse(fs.readFileSync(SNAP + "manifest.json", "utf8")).answers;
const body = (p) => JSON.parse(fs.readFileSync(SNAP + MAN[p].file, "utf8")).body;
const list = body("/checking?page=1&limit=25&status=unchecked");
const out = { mode, sent: [] };
let answer = { ok: true, status: "checked", message: "Entry check ho gayi" };

const { browser, page } = await open({ dark, cpu: onlyFps ? 4 : 1 });
const json = (r, b) => r.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(b) });
await page.route((u) => /\/v1\/checking\/[a-z_0-9]+\/[^/?]+(\/open)?$/.test(u.pathname), (r) => {
  const req = r.request();
  if (req.url().endsWith("/open")) {
    const p = new URL(req.url()).pathname.split("/v1")[1].replace(/\/open$/, "");
    const d = MAN[p] ? body(p) : null;
    return d ? json(r, { ...d, can_decide: true, read_only: false, remaining_seconds: 0, min_review_seconds: 0 }) : r.fallback();
  }
  out.sent.push({ method: req.method(), path: new URL(req.url()).pathname.split("/v1")[1], body: req.postDataJSON(), key: req.headers()["idempotency-key"] ?? null });
  return json(r, answer);
});
if (onlyFps && !process.env.NOFX86) {
  const many = Array.from({ length: 500 }, (_, i) => ({ ...list.entries[i % list.entries.length], id: `fx-${i}` }));
  await page.route((u) => u.pathname.endsWith("/v1/checking") && u.search === "?page=1&limit=25&status=unchecked", (r) => json(r, { ...list, entries: many, next: null }));
}
const wait = (ms) => page.waitForTimeout(ms);
const V = (id) => page.locator(`[data-testid="${id}"]:visible`).first();
const shot = (n) => page.screenshot({ path: `${dir}/${mode}-${n}.jpg`, type: "jpeg", quality: 72 });
await V("tab-checking").click();
await V("checking-card-0").waitFor({ timeout: 40000 });
await wait(1800);
if (process.env.CSS86) await page.addStyleTag({ content: process.env.CSS86 }); // test-side probe only (what costs frames)
if (onlyFps) await fps(); else await flow();
console.log("CHECK86", JSON.stringify(out));
await browser.close();

async function flow() {
  await shot("1-list");
  out.card0 = await V("checking-card-0").innerText();
  await V("checking-type-bills").click().catch(() => {}); await wait(1800); await shot("2-type-bills");
  await V("checking-type-all").click().catch(() => {}); await wait(1500);
  await V("checking-card-0").click(); await V("entry-sheet").waitFor(); await wait(2500); await shot("3-detail");
  await page.mouse.move(195, 400); await page.mouse.wheel(0, 700); await wait(900); await shot("4-detail-lower");
  out.barBox = await V("decision-check").boundingBox();
  answer = { ok: false, errors: ["Yeh entry kisi aur ne pehle hi check kar di hai"] };
  await V("decision-check").click(); await V("confirm-yes").click(); await wait(1500); await shot("5-refused");
  out.refusedShown = await page.getByText("Yeh entry kisi aur ne pehle hi check kar di hai").count();
  out.keptOpen = await V("entry-sheet").count();
  answer = { ok: true, status: "checked", message: "Entry check ho gayi" };
  await V("decision-check").click(); await V("confirm-yes").click(); await wait(250); await shot("6-done");
  out.doneSeen = await page.locator('[data-testid="decision-done"]').count();
  await wait(1800); await shot("7-after"); out.sheetAfter = await V("entry-sheet").count();
  await V("checking-type-staff_advances").click().catch(() => {}); await wait(2000); await shot("8-type-other");
}

async function fps() {
  const runs = [], cdp = process.env.PROF86 ? await page.context().newCDPSession(page) : null; // test-side profile probe
  const met = async () => cdp && Object.fromEntries((await cdp.send("Performance.getMetrics")).metrics.map((m) => [m.name, m.value]));
  if (cdp) await cdp.send("Performance.enable");
  const m0 = await met();
  if (cdp) { await cdp.send("Profiler.enable"); await cdp.send("Profiler.setSamplingInterval", { interval: 200 }); await cdp.send("Profiler.start"); }
  for (let k = 0; k < 3; k++) {
    await page.evaluate(() => { window.__f = []; const t = (x) => { window.__f.push(x); if (window.__f.length < 5000) requestAnimationFrame(t); }; requestAnimationFrame(t); });
    const box = await V("checking-list").boundingBox();
    await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
    const t0 = await page.evaluate(() => performance.now());
    for (let i = 0; i < 60; i++) { if (!process.env.IDLE86) await page.mouse.wheel(0, k % 2 ? -200 : 200); await wait(50); }
    runs.push(await page.evaluate((t0) => { const f = window.__f.filter((x) => x >= t0); const slots = new Set(f.map((x) => Math.floor(x / (1000 / 60)))).size; return Math.min(60, Math.round(slots / ((f[f.length - 1] - f[0]) / 1000))); }, t0));
  }
  if (cdp) { const m1 = await met(); out.met = Object.fromEntries(["TaskDuration", "ScriptDuration", "LayoutDuration", "RecalcStyleDuration", "LayoutCount", "RecalcStyleCount", "Nodes"].map((k) => [k, Math.round((m1[k] - (k === "Nodes" ? 0 : m0[k])) * (k.endsWith("Duration") ? 1000 : 1))])); prof((await cdp.send("Profiler.stop")).profile); }
  out.cards = await page.locator('[data-testid^="checking-card-"][data-testid$="-amount"]').count();
  out.fps = { runs, median: [...runs].sort((a, b) => a - b)[1] };
}

function prof({ nodes, samples, timeDeltas }) {
  const self = new Map(), by = new Map(nodes.map((n) => [n.id, n]));
  samples.forEach((id, i) => { const f = by.get(id).callFrame; const k = `${f.functionName || "(anon)"} ${f.url.split("/").pop().split("?")[0]}:${f.lineNumber}`; self.set(k, (self.get(k) ?? 0) + (timeDeltas[i] ?? 0)); });
  const par = new Map(); nodes.forEach((n) => (n.children ?? []).forEach((c) => par.set(c, n.id)));
  const inc = new Map(); samples.forEach((id, i) => { const seen = new Set(); for (let x = id; x != null; x = par.get(x)) { const f = by.get(x).callFrame; const k = `${f.functionName || "(anon)"}:${f.lineNumber}`; if (!seen.has(k)) { seen.add(k); inc.set(k, (inc.get(k) ?? 0) + (timeDeltas[i] ?? 0)); } } });
  out.inc = [...inc].filter(([k]) => process.env.PROF86 === "2" || /^[A-Z]/.test(k)).sort((a, b) => b[1] - a[1]).slice(0, 40).map(([k, v]) => `${Math.round(v / 1000)}ms ${k}`);
  const comp = new Map(); samples.forEach((id, i) => { let last = null; for (let x = id; x != null; x = par.get(x)) { const f = by.get(x).callFrame; if (f.functionName === "react_stack_bottom_frame" && last) { comp.set(last, (comp.get(last) ?? 0) + (timeDeltas[i] ?? 0)); break; } last = `${f.functionName || "(anon)"}:${f.lineNumber}`; } });
  out.comp = [...comp].sort((a, b) => b[1] - a[1]).slice(0, 25).map(([k, v]) => `${Math.round(v / 1000)}ms ${k}`);
  out.top = [...self].sort((a, b) => b[1] - a[1]).slice(0, 30).map(([k, v]) => `${Math.round(v / 1000)}ms ${k}`);
}
