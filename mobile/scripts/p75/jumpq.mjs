// Phase 75 (test-side, snapshot answers): quick load-more check on one list — the line on screen right below the title bar when
// the next page is asked, and its y 0.3 / 1 / 2.5 / 4 s later (a cascade of pages included). usage: node scripts/p75/jumpq.mjs <report>
import { open } from "../a11y/rig.mjs";

const { browser, page: p } = await open({ viewport: { width: 360, height: 740 } });
const nav = (x) => p.evaluate((u) => { history.pushState({}, "", u); dispatchEvent(new PopStateEvent("popstate")); }, x);
await nav("/report/" + (process.argv[2] || "register.payments"));
await p.waitForTimeout(4000);
await p.evaluate(() => {
  window.__j = [];
  const real = window.fetch;
  window.__first = () => { for (let y = 80; y < innerHeight - 40; y += 12) { const h = document.elementFromPoint(innerWidth / 2, y)?.closest('[data-testid^="row-b-"]'); if (h && /-r\d+$/.test(h.dataset.testid)) return [h.dataset.testid, h.getBoundingClientRect().top]; } return null; };
  window.fetch = (u, o) => { if (String(u).includes("offset=")) window.__j.push({ u: String(u).split("/v1")[1], at: window.__first() }); return real(u, o); };
});
const SC = `(() => { const l = document.querySelector('[data-testid="report-list"]'); let e = l; while (e && !(e.scrollHeight > e.clientHeight + 10 && getComputedStyle(e).overflowY !== 'visible')) e = e.firstElementChild; return e || l; })()`;
for (let k = 0; k < 200; k++) {
  await p.evaluate(`(() => { const e = ${SC}; e.scrollTop = e.scrollTop + 400; })()`);
  await p.waitForTimeout(120);
  if (await p.evaluate(() => window.__j.length)) break;
}
const got = await p.evaluate(() => window.__j[0]);
let t = 0;
for (const w of [300, 1000, 2500, 4000]) {
  await p.waitForTimeout(w - t);
  t = w;
  const y = await p.evaluate((id) => document.querySelector(`[data-testid='${id}']`)?.getBoundingClientRect().top ?? null, got?.at?.[0]);
  console.log(w, JSON.stringify(got?.at), y, await p.evaluate(() => window.__j.length));
}
await browser.close();
