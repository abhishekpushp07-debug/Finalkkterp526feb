// F-79b (test-side): CPU profile of scrolling All Reports at 4× CPU — top self-time functions. usage: node scripts/p79/prof79.mjs
import { open } from "../a11y/rig.mjs";
const { browser, page } = await open({ cpu: 4 });
const msgs = new Map(); page.on("console", (m) => { const k = m.type() + " " + m.text().slice(0, 140); msgs.set(k, (msgs.get(k) ?? 0) + 1); });
const nav = (p) => page.evaluate((p) => { history.pushState({}, "", p); dispatchEvent(new PopStateEvent("popstate")); }, p);
await page.waitForTimeout(3000); await nav("/all-reports"); await page.waitForTimeout(4000);
const cdp = await page.context().newCDPSession(page);
await cdp.send("Profiler.enable"); await cdp.send("Profiler.setSamplingInterval", { interval: 500 }); await cdp.send("Profiler.start");
const box = await page.locator('[data-testid="all-reports-list"]:visible').first().boundingBox();
await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2);
for (let i = 0; i < 60; i++) { await page.mouse.wheel(0, 160); await page.waitForTimeout(50); }
const { profile } = await cdp.send("Profiler.stop");
const self = new Map(); const dt = profile.timeDeltas; const byId = new Map(profile.nodes.map((n) => [n.id, n]));
profile.samples.forEach((id, i) => { const n = byId.get(id); const k = `${n.callFrame.functionName || "(anon)"} ${n.callFrame.url.split("/").pop().split("?")[0]}:${n.callFrame.lineNumber}`; self.set(k, (self.get(k) ?? 0) + (dt[i] ?? 0)); });
const tot = [...self.values()].reduce((a, b) => a + b, 0);
console.log("total ms", Math.round(tot / 1000));
[...self.entries()].sort((a, b) => b[1] - a[1]).slice(0, 14).forEach(([k, v]) => console.log(Math.round(v / 1000), k));
// Phase 80: who renders — total time under each function name (inclusive), top 20 named frames
const parent = new Map(); profile.nodes.forEach((n) => (n.children ?? []).forEach((c) => parent.set(c, n.id)));
const incl = new Map();
profile.samples.forEach((id, i) => { const seen = new Set(); for (let x = id; x; x = parent.get(x)) { const n = byId.get(x); const k = `${n.callFrame.functionName}:${n.callFrame.lineNumber}`; if (!n.callFrame.functionName || seen.has(k)) continue; seen.add(k); incl.set(k, (incl.get(k) ?? 0) + (dt[i] ?? 0)); } });
[...incl.entries()].filter(([k]) => /^[A-Z]/.test(k)).sort((a, b) => b[1] - a[1]).slice(0, 22).forEach(([k, v]) => console.log("incl", Math.round(v / 1000), k));
[...msgs.entries()].sort((a, b) => b[1] - a[1]).slice(0, 8).forEach(([k, v]) => console.log("console", v, k));
await browser.close();
