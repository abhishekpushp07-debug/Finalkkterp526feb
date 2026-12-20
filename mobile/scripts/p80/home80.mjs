// F-80 (test-side): how long after Home shows do its orbs / Pinned / Important appear? usage: node scripts/p80/home80.mjs
import { open } from "../a11y/rig.mjs";
const { browser, page } = await open({});
const t0 = Date.now();
for (let i = 0; i < 60; i++) {
  const ids = await page.locator("[data-testid]:visible").evaluateAll((es) => es.map((e) => e.dataset.testid));
  const o = ids.filter((t) => /^orb-/.test(t)).length;
  console.log(Date.now() - t0, "home", ids.includes("home"), "orbs", o, "grid", ids.filter((t) => /^grid-/.test(t)).length, "naye", ids.filter((t) => /^naye/.test(t)).length, "busy", ids.filter((t) => /skeleton|loading|busy/.test(t)).slice(0, 3).join(","));
  if (o) break;
  await page.waitForTimeout(150);
}
await browser.close();
