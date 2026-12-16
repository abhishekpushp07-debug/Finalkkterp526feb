// Phase 34 (test-side): security + privacy checks on the release-like web export, snapshot answers only.
// Storage after a session, the token kept off storage/DOM, the cover while away, the 2-min away rule, a 401 mid-session,
// sign-out, and every console line. usage: node scripts/security/audit.mjs   (needs /tmp/dharm-web: npx expo export -p web)
import { createRequire } from "node:module";
const { open, toHome, base } = await import("../speed/measure.mjs");
const { expect } = createRequire("/usr/lib/node_modules/")("@playwright/test");

const url = await base();
const s = await open(url);
const p = s.page;
const out = {};
const logs = [];
const reqs = [];
p.on("console", (m) => logs.push(`${m.type()}: ${m.text().slice(0, 200)}`));
p.on("request", (r) => r.url().includes("/api/") && reqs.push({ t: Date.now(), path: r.url().replace(/^https?:\/\/[^/]+/, "").slice(0, 80), auth: !!r.headers().authorization, method: r.method() }));
const TOKEN = "sample.token";
const dump = () => p.evaluate(async () => {
  const kv = (st) => Object.fromEntries(Object.keys(st).map((k) => [k, st.getItem(k)]));
  const dbs = indexedDB.databases ? (await indexedDB.databases()).map((d) => d.name) : "n/a";
  const caches_ = self.caches ? await caches.keys() : [];
  return { session: kv(sessionStorage), local: kv(localStorage), cookies: document.cookie, indexedDB: dbs, cacheStorage: caches_ };
});
const holds = (o) => JSON.stringify(o).includes(TOKEN);
const visible = (st) => p.evaluate((st) => {
  Object.defineProperty(document, "visibilityState", { configurable: true, get: () => st });
  Object.defineProperty(document, "hidden", { configurable: true, get: () => st === "hidden" });
  document.dispatchEvent(new Event("visibilitychange"));
}, st);
const unlockAgain = async () => {
  await expect(p.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 30000 });
  await p.mouse.move(195, 420); await p.mouse.down(); await p.waitForTimeout(2300); await p.mouse.up();
  for (const d of "4643") await p.getByTestId("keypad-key-" + d).click();
  await expect(p.getByTestId("home")).toBeVisible({ timeout: 30000 });
};

await toHome(p);
await expect(p.getByTestId("home-skeleton")).toHaveCount(0);
out.storageAtHome = await dump();
await p.getByTestId("grid-current-status").click();
await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible();
await p.goBack();
await p.getByTestId("profile-bubble").click();
await p.getByTestId("settings-theme-switch").click();
await p.waitForTimeout(600);
await p.getByTestId("settings-theme-switch").click();
await p.waitForTimeout(600);
await p.goBack();
await expect(p.getByTestId("home")).toBeVisible();
out.storageAfterUse = await dump();
out.tokenInStorage = holds(out.storageAtHome) || holds(out.storageAfterUse);
out.tokenInDom = await p.evaluate((t) => document.documentElement.outerHTML.includes(t), TOKEN);

// Away 1 s: the Darshan cover is up while hidden; back → Home again
await visible("hidden");
await p.waitForTimeout(400);
out.coverWhileAway = await p.getByTestId("darshan-cover").isVisible();
await visible("visible");
await p.waitForTimeout(800);
out.shortAway = { cover: await p.getByTestId("darshan-cover").count(), home: await p.getByTestId("home").isVisible() };

// Away 2 min 10 s (the clock is moved on): back → Darshan; no request carries a token afterwards
await visible("hidden");
await p.evaluate(() => { const real = Date.now; Date.now = () => real() + 130_000; });
await visible("visible");
await expect(p.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 20000 });
const tLock = Date.now();
await p.waitForTimeout(3000);
out.longAway = { darshan: true, home: await p.getByTestId("home").count(), requestsWithTokenAfter: reqs.filter((r) => r.t > tLock && r.auth).map((r) => r.path) };

// A 401 mid-session (PIN changed / Emergency Lock on the website): back to Darshan
await unlockAgain();
await p.route("**/reports/current-status*", (r) => r.fulfill({ status: 401, contentType: "application/json", headers: { "Access-Control-Allow-Origin": "*" }, body: JSON.stringify({ detail: "Session expired" }) }));
await p.getByTestId("grid-current-status").click();
await expect(p.getByTestId("darshan-photo-01")).toBeVisible({ timeout: 20000 });
const t401 = Date.now();
await p.waitForTimeout(2000);
out.after401 = { darshan: true, requestsWithTokenAfter: reqs.filter((r) => r.t > t401 && r.auth).map((r) => r.path), storage: await dump() };
await p.unroute("**/reports/current-status*");

// Sign out: the website sign-in (code + phone) is forgotten
await unlockAgain();
await p.getByTestId("profile-bubble").click();
await p.getByTestId("settings-signout").click();
await p.getByTestId("signout-yes").click();
await p.waitForTimeout(1500);
out.afterSignOut = await dump();
out.consoleLines = logs;
out.consoleLeaks = logs.filter((l) => /sample\.token|4643|9111107301|Bearer|₹/.test(l));
out.requests = { total: reqs.length, withToken: reqs.filter((r) => r.auth).length, hosts: [...new Set(reqs.map((r) => r.path.split("/").slice(0, 3).join("/")))] };
out.escaped = s.escaped;
console.log(JSON.stringify(out, null, 1));
await s.browser.close();
process.exit(0);
