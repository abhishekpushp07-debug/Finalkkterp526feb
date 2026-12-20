// Phase 75 debug (test-side): scroll a report until a line is drawn, centre it, and follow its y (keep-place vs the harness).
import { open } from "../a11y/rig.mjs";
const [rid, tid] = process.argv.slice(2);
const { browser, page: p } = await open({ viewport: { width: 390, height: 844 } });
p.on("console", (m) => /^(KEEP|PUT)/.test(m.text()) && console.log(m.text().slice(0, 200)));
const nav = (x) => p.evaluate((u) => { history.pushState({}, "", u); dispatchEvent(new PopStateEvent("popstate")); }, x);
await nav("/report/" + rid); await p.waitForTimeout(4000);
const SC = `(() => { const l = document.querySelector('[data-testid="report-list"]'); let e = l; while (e && !(e.scrollHeight > e.clientHeight + 10 && getComputedStyle(e).overflowY !== 'visible')) e = e.firstElementChild; return e || l; })()`;
const y = () => p.evaluate((t) => { const e = document.querySelector(`[data-testid='${t}']`); return e && e.checkVisibility() ? Math.round(e.getBoundingClientRect().top) : null; }, tid);
let k = 0;
for (; k < 300 && (await y()) === null; k++) { await p.evaluate(`(() => { const e = ${SC}; e.scrollTop += 200; })()`); await p.waitForTimeout(120); }
console.log("drawn after", k, "steps at", await y());
await p.evaluate((t) => document.querySelector(`[data-testid='${t}']`)?.scrollIntoView({ block: "center" }), tid);
for (const w of [100, 400, 1000, 2000]) { await p.waitForTimeout(w); console.log(w, await y(), await p.evaluate(`(${SC}).scrollTop`)); }
await browser.close();
