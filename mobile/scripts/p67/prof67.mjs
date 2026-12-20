// Phase 67 helper (test-side): CPU profile of scrolling Audit Trail with 2,000 lines at 4× CPU; prints the top self-time
// functions. usage: node scripts/p67/prof67.mjs
import fs from "node:fs";
import { chromium, expect, open, V } from "../checking/rig55.mjs";

const { EXE } = await import("../offline-checks/run.mjs");
const snap = "/app/mobile/.snapshot/ST7301/owner/";
const rec = JSON.parse(fs.readFileSync(snap + JSON.parse(fs.readFileSync(snap + "manifest.json", "utf8")).answers["/reports/audit-trail"].file, "utf8")).body;
const big = structuredClone(rec);
const t = big.blocks[1];
t.rows = Array.from({ length: 2000 }, (_, i) => t.rows[i % t.rows.length]);
t.page = { ...t.page, limit: 2000 };
const H = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" };
const prep = (page) => page.route(/\/owner-app\/v1\/reports\/audit-trail(\?|$)/, (r) => r.fulfill({ status: 200, headers: H, json: big }));
const nav = (page, path) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, path);

const browser = await chromium.launch({ executablePath: EXE });
const s = await open({ browser, prep });
const p = s.page;
await nav(p, "/all-reports"); await p.waitForTimeout(400);
await nav(p, "/report/audit-trail");
await expect(V(p, "row-b-1-r0")).toBeVisible({ timeout: 30000 });
await p.waitForTimeout(1500);
const box = await V(p, "report-list").boundingBox();
await p.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
const cdp = await p.context().newCDPSession(p);
await cdp.send("Profiler.enable");
await cdp.send("Profiler.setSamplingInterval", { interval: 200 });
await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
await cdp.send("Profiler.start");
for (let i = 0; i < 60; i++) { await p.mouse.wheel(0, 120); await p.waitForTimeout(50); }
const { profile } = await cdp.send("Profiler.stop");
const self = new Map();
const dt = profile.timeDeltas;
const byId = new Map(profile.nodes.map((n) => [n.id, n]));
const hits = new Map();
profile.samples.forEach((id, i) => hits.set(id, (hits.get(id) ?? 0) + (dt[i] ?? 0)));
for (const [id, us] of hits) {
  const n = byId.get(id); const f = n.callFrame;
  const k = `${f.functionName || "(anon)"} ${f.url.split("/").pop().slice(0, 40)}:${f.lineNumber}`;
  self.set(k, (self.get(k) ?? 0) + us);
}
const total = [...self.values()].reduce((a, b) => a + b, 0);
[...self.entries()].sort((a, b) => b[1] - a[1]).slice(0, 30).forEach(([k, us]) => console.log((us / 1000).toFixed(0).padStart(6), "ms", ((us / total) * 100).toFixed(1).padStart(5), "%", k));
const parent = new Map();
profile.nodes.forEach((n) => (n.children ?? []).forEach((c) => parent.set(c, n)));
const callers = new Map();
for (const [id, us] of hits) {
  const n = byId.get(id);
  if (n.callFrame.functionName !== (process.env.FN ?? "exports.createElement")) continue;
  let chain = [], q = parent.get(id);
  for (let d = 0; d < 6 && q; d++, q = parent.get(q.id)) chain.push(`${q.callFrame.functionName || "anon"}:${q.callFrame.lineNumber}`);
  const k = chain.join(" < ");
  callers.set(k, (callers.get(k) ?? 0) + us);
}
[...callers.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8).forEach(([k, us]) => console.log((us / 1000).toFixed(0).padStart(6), "ms", k));
await browser.close();
