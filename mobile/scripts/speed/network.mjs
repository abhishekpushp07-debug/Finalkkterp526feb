// Phase 33 pockets 8 + 9 (test-side): rapid double tap, leaving before the answer, and a gzip-compressed answer.
// Snapshot answers only. usage: node scripts/speed/network.mjs
import fs from "node:fs";
import https from "node:https";
import zlib from "node:zlib";
import { createRequire } from "node:module";
const { open, toHome, base } = await import("./measure.mjs");
const { fromSnapshot } = await import("../offline-checks/samples.mjs");
const { expect } = createRequire("/usr/lib/node_modules/")("@playwright/test");

const url = await base();
const s = await open(url);
const p = s.page;
const asks = [];
const failed = [];
p.on("request", (r) => r.url().includes("/reports/") && asks.push(r.url().split("/v1")[1]));
p.on("requestfailed", (r) => r.url().includes("/reports/") && failed.push(r.url().split("/v1")[1] + " " + r.failure()?.errorText));
const answer = (pq) => fromSnapshot("ST7301", "owner", pq);
const H = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*" };
const out = {};
await toHome(p);
await expect(p.getByTestId("home")).toBeVisible();
await p.waitForTimeout(800);

// 1. Two taps 40 ms apart on one grid tile
const box = await p.getByTestId("grid-current-status").boundingBox();
asks.length = 0;
await p.mouse.click(box.x + 20, box.y + 20);
await p.waitForTimeout(40);
await p.mouse.click(box.x + 20, box.y + 20).catch(() => {});
await p.waitForTimeout(2500);
out.doubleTap = { reportScreens: await p.locator('[data-testid="report-list"]').count(), asks: [...asks] };
await p.goBack();
await p.waitForTimeout(600);
out.doubleTap.afterOneBack = await p.getByTestId("home").isVisible();

// 2. Leave while the answer is still coming (answer held 3 s)
await p.route("**/reports/current-status*", async (route) => {
  if (route.request().method() === "OPTIONS") return route.fulfill({ status: 204, headers: H });
  await new Promise((r) => setTimeout(r, 3000));
  const a = answer("/reports/current-status");
  await route.fulfill({ status: a.status, headers: H, contentType: "application/json", body: JSON.stringify(a.body) }).catch(() => {});
});
asks.length = 0; failed.length = 0;
await p.getByTestId("grid-current-status").click();
await p.waitForTimeout(400);
await p.goBack();
await p.waitForTimeout(3500);
out.leaveEarly = { asks: [...asks], aborted: [...failed], homeVisible: await p.getByTestId("home").isVisible() };
await p.unroute("**/reports/current-status*");

// 3. The same answer gzip-compressed (Content-Encoding: gzip), like a website that compresses. A fulfilled route is
// never decoded by Chrome, so the request goes on to a local https server (self-signed, /tmp/gz-*.pem) that gzips.
let acceptEncoding = "";
const gz = https.createServer({ key: fs.readFileSync("/tmp/gz-key.pem"), cert: fs.readFileSync("/tmp/gz-cert.pem") }, (q, r) => {
  acceptEncoding = q.headers["accept-encoding"] ?? "";
  if (q.method === "OPTIONS") { r.writeHead(204, H); return r.end(); }
  const a = answer("/reports/current-status");
  r.writeHead(200, { ...H, "Content-Type": "application/json", "Content-Encoding": "gzip" });
  r.end(zlib.gzipSync(JSON.stringify(a.body)));
});
await new Promise((ok) => gz.listen(0, "127.0.0.1", ok));
await p.route("**/reports/current-status*", (route) => route.continue({ url: `https://127.0.0.1:${gz.address().port}/gz` }));
failed.length = 0;
await p.getByTestId("grid-current-status").click();
await expect(p.locator('[data-testid^="block-"]:visible').first()).toBeVisible({ timeout: 20000 }).catch(() => console.log("gzip not drawn; failed:", failed));
out.gzip = { acceptEncoding, drawnBlocks: await p.locator('[data-testid^="block-"]:visible').count(), error: await p.locator('[data-testid="report-error"]:visible').count() };
console.log(JSON.stringify(out, null, 1));
console.log("escaped", s.escaped.length);
await s.browser.close();
gz.close();
process.exit(0);
