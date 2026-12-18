// Phase 63 offline (no website): the Create engine on recorded live forms (scripts/p63/recorded.json, GET only) and
// labelled `_fixture` Jaanch / Save answers. usage: node scripts/p63/p63.mjs → /tmp/p63/offline.json
import fs from "node:fs";
import { expect, open, V } from "../checking/rig55.mjs";

const REC = JSON.parse(fs.readFileSync(new URL("./recorded.json", import.meta.url), "utf8"));
const R = [];
const note = (name, pass, detail = "") => {
  R.push({ name, pass: !!pass, detail: String(detail).slice(0, 300) });
  console.log(`${pass ? "PASS" : "FAIL"}  ${name}${detail ? "  — " + String(detail).slice(0, 200) : ""}`);
};
const H = { "Access-Control-Allow-Origin": "*", "Access-Control-Allow-Headers": "*", "Access-Control-Allow-Methods": "*" };
const J = (o, status = 200) => ({ status, headers: H, contentType: "application/json", body: JSON.stringify(o) });
const nav = (page, p) => page.evaluate((x) => { history.pushState({}, "", x); dispatchEvent(new PopStateEvent("popstate")); }, p);
const fx = (o) => ({ ...o, _fixture: "p63" });
const ERR = "Remarks (kya aur kyun) bhariye";
const OK = { ok: true, errors: [], preview: [{ label: "Rakam", value: 1, kind: "money2" }, { label: "Wallet me bachega", value: 983, kind: "money2" }], mode: "trial" };

async function routes(page, types, state) {
  await page.route(/\/owner-app\/v1\/create$/, (r) => (r.request().method() === "GET" ? r.fulfill(J(fx({ types }))) : r.fallback()));
  await page.route(/\/owner-app\/v1\/create\/daily-kharch$/, async (r) => {
    if (r.request().method() === "OPTIONS") return r.fulfill({ status: 204, headers: H });
    if (r.request().method() === "GET") return r.fulfill(J(fx(REC["ST7301/owner /create/daily-kharch"].body)));
    state.saves.push(r.request().headers()["idempotency-key"]);
    return r.fulfill(J(fx({ ok: true, entry: { type: "daily-kharch", id: "e1", number: "EXP09999/2026-27", module: "expenses", checking: "unchecked" }, message: "Saved (fixture)" })));
  });
  await page.route(/\/owner-app\/v1\/create\/daily-kharch\/jaanch$/, (r) => {
    if (r.request().method() === "OPTIONS") return r.fulfill({ status: 204, headers: H });
    const v = JSON.parse(r.request().postData()).values;
    state.jaanch.push(v);
    return r.fulfill(J(fx(v.remarks ? OK : { ok: false, errors: [ERR], preview: [] })));
  });
  await page.route(/\/owner-app\/v1\/create\/daily-kharch\/options\/(wallets|categories)/, (r) =>
    r.request().method() === "OPTIONS" ? r.fulfill({ status: 204, headers: H }) : r.fulfill(J(fx({ options: [{ id: "w1", name: "Fixture Wallet", text: "Fixture Wallet · ₹984.00" }] }))));
}

const pick = async (page, k, id) => {
  await V(page, `create-field-${k}`).click();
  await V(page, `create-field-${k}-picker-item-${id}`).click();
};

const CASES = {
  async rows(page) {
    await V(page, "tab-plus").click();
    await expect(V(page, "plus-entry-daily-kharch")).toBeVisible({ timeout: 20000 });
    note("rows: /create types listed above masters", (await V(page, "plus-entries").count()) === 1);
  },
  async none(page) {
    await V(page, "tab-plus").click();
    await page.waitForTimeout(2500);
    note("none: empty types[] → no entry rows", (await page.locator('[data-testid="plus-entries"]').count()) === 0);
  },
  async flow(page, state) {
    await nav(page, "/create/daily-kharch");
    await expect(V(page, "create-field-wallet_id")).toBeVisible({ timeout: 20000 });
    await pick(page, "wallet_id", "w1");
    await V(page, "create-field-paid_to").fill("TEST");
    await V(page, "create-field-amount").fill("1.255");
    note("flow: money keeps 2 decimals at most (typed, never rounded)", (await V(page, "create-field-amount").inputValue()) === "", await V(page, "create-field-amount").inputValue());
    await V(page, "create-field-amount").fill("1.25");
    await V(page, "create-jaanch").click();
    await expect(V(page, "create-errors")).toBeVisible({ timeout: 10000 });
    note("flow: website error shown, Save off", (await V(page, "create-errors-0").innerText()) === ERR && (await V(page, "create-save").getAttribute("aria-disabled")) === "true");
    await V(page, "create-field-remarks").fill("TEST app phase63");
    await V(page, "create-jaanch").click();
    await expect(V(page, "create-preview")).toBeVisible({ timeout: 10000 });
    note("flow: values sent as typed, hidden/blank left out", JSON.stringify(state.jaanch.at(-1)) === JSON.stringify({ wallet_id: "w1", paid_to: "TEST", amount: 1.25, remarks: "TEST app phase63" }), JSON.stringify(state.jaanch.at(-1)));
    await V(page, "create-save").dblclick();
    await expect(V(page, "create-saved")).toBeVisible({ timeout: 10000 });
    note("flow: double tap → one save; number shown", state.saves.length === 1 && (await V(page, "create-saved-number").innerText()) === "EXP09999/2026-27");
    await V(page, "create-saved-again").click();
    await pick(page, "wallet_id", "w1");
    await V(page, "back-button").click();
    await expect(V(page, "create-leave")).toBeVisible({ timeout: 5000 });
    await V(page, "create-leave-stay").click();
    note("flow: 'Form chhod dein?' → Ruko keeps the form", (await V(page, "create-field-wallet_id").innerText()).includes("Fixture Wallet"));
  },
};

for (const [name, types] of [["rows", REC["ST7301/owner /create"].body.types], ["none", []], ["flow", REC["ST7301/owner /create"].body.types]]) {
  const state = { saves: [], jaanch: [] };
  let o;
  try {
    o = await open({ persona: "owner", prep: (pg) => routes(pg, types, state) });
    await o.page.waitForTimeout(1200);
    await CASES[name](o.page, state);
  } catch (e) {
    note(name, false, String(e.message ?? e).split("\n")[0]);
  } finally {
    await o?.close();
  }
}
fs.mkdirSync("/tmp/p63", { recursive: true });
fs.writeFileSync("/tmp/p63/offline.json", JSON.stringify(R, null, 1));
console.log(`== p63: ${R.filter((x) => x.pass).length} pass, ${R.filter((x) => !x.pass).length} fail`);
