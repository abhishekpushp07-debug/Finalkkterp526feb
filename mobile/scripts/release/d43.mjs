// Phase 39 pocket 3 (JRN-390): D-43 fixture checks, offline. /version is answered by a labelled fixture built from the
// recorded answer; everything else is the snapshot. usage: node scripts/release/d43.mjs → /tmp/d43.json + reports-check/p39/
import fs from "node:fs";
import { expect, fromSnapshot, open } from "../checking/rig55.mjs";

const R = [];
const note = (name, pass, detail = "") => {
  R.push({ name, pass: !!pass, detail });
  console.log(`${pass ? "PASS" : "FAIL"}  ${name}${detail ? "  — " + detail : ""}`);
};
const J = (o, status = 200) => ({ status, headers: { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" }, contentType: "application/json", body: JSON.stringify(o) });
const nav = (page, p) => page.evaluate((x) => { history.pushState({}, "", x); dispatchEvent(new PopStateEvent("popstate")); }, p);
const rec = fromSnapshot("ST7301", "owner", "/version").body;
fs.mkdirSync("/app/mobile/reports-check/p39", { recursive: true });

const CASES = [
  ["5.5.0 (the app's guide, Phase 57)", { ...rec, guide_version: "5.5.0" }, "works"],
  ["5.4.0 (older minor)", { ...rec, guide_version: "5.4.0" }, "works"],
  ["5.6.0 (newer minor)", { ...rec, guide_version: "5.6.0" }, "dot"],
  ["5.9.0 (newer minor)", { ...rec, guide_version: "5.9.0" }, "dot"],
  ["6.0.0 (different major)", { ...rec, guide_version: "6.0.0" }, "stop"],
  ["4.9.0 (older major)", { ...rec, guide_version: "4.9.0" }, "stop"],
  ["pipeline owner-app/v2", { ...rec, pipeline: "owner-app/v2" }, "stop"],
  ["6.0.0 with the website's detail", { ...rec, guide_version: "6.0.0", detail: "Please install the new app (fixture)" }, "stop-detail"],
  ["missing fields {}", {}, "works"],
  ["no /version answer (404)", null, "works"],
];

for (const dark of [false, true]) {
  for (const [name, body, want] of CASES) {
    if (dark && !want.startsWith("stop")) continue;
    let answer = body;
    const reports = [];
    const { page, close } = await open({
      dark,
      until: want.startsWith("stop") ? "new-app" : "home",
      prep: (pg) => {
        pg.on("request", (r) => r.url().includes("/owner-app/v1/reports/") && reports.push(r.url()));
        return pg.route(/\/owner-app\/v1\/version$/, (route) => route.fulfill(answer === null ? J({}, 404) : J({ ...answer, _fixture: "Phase 39 D-43" })));
      },
    }).catch(async (e) => ({ page: null, close: async () => {}, err: e }));
    if (!page) {
      // a stop screen is drawn instead of Home, so the rig's "home visible" wait cannot pass: open again without it
      note(`${dark ? "dark " : ""}${name}`, false, "did not open");
      continue;
    }
    const tag = `${dark ? "dark " : ""}${name}`;
    if (want.startsWith("stop")) {
      const shown = await page.getByTestId("new-app").isVisible();
      await nav(page, "/report/current-status");
      await page.waitForTimeout(1500);
      const still = await page.getByTestId("new-app").isVisible();
      const line = (await page.getByTestId("new-app-line").innerText()).trim();
      note(`${tag} → "Naya app chahiye", no report opens`, shown && still && reports.length === 0 && (await page.locator('[data-testid="report"]').count()) === 0, `reports asked=${reports.length} ${reports.map((u) => u.split("/v1")[1]).join(" ")}`);
      if (want === "stop-detail") note(`${tag} → the website's own detail`, line === "Please install the new app (fixture)", line);
      await page.screenshot({ path: `/app/mobile/reports-check/p39/new-app-${dark ? "dark" : "light"}${want === "stop-detail" ? "-detail" : ""}.png` });
      if (!dark && name.startsWith("6.0.0 (")) {
        const asks = [];
        page.on("request", (r) => r.url().endsWith("/version") && asks.push(1));
        answer = { ...rec, guide_version: "5.5.0" };
        await page.getByTestId("new-app-again").click();
        await expect(page.getByTestId("new-app")).toHaveCount(0, { timeout: 15000 });
        await expect(page.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 20000 });
        note(`${tag} → "Phir se dekho" asks /version again; website back on 5.x → the asked report opens`, asks.length >= 1, `asks=${asks.length}`);
      }
    } else {
      await nav(page, "/report/current-status");
      await expect(page.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 20000 });
      await nav(page, "/profile");
      await page.waitForTimeout(1500);
      const dot = (await page.locator('[data-testid="settings-guide-newer"]').count()) > 0;
      note(`${tag} → app works${want === "dot" ? " + info dot" : ", no dot"}`, (await page.getByTestId("new-app").count()) === 0 && dot === (want === "dot"), `dot=${dot}`);
    }
    await close();
  }
}
fs.writeFileSync("/tmp/d43.json", JSON.stringify(R, null, 1));
console.log(`== d43: ${R.filter((x) => x.pass).length} pass, ${R.filter((x) => !x.pass).length} fail`);
