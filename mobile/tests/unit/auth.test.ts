/// <reference types="jest" />
/* eslint-disable import/first -- jest.mock() has to sit above the imports it replaces */
jest.mock("@/src/keystore", () => ({ forgetKey: jest.fn(async () => undefined), keepSignIn: jest.fn(async () => undefined) }));

import { login, quickLogin, signupCompany, signupEmployee } from "@/src/auth/client";
import { closeSession, useSession } from "@/src/door";
import { keepSignIn } from "@/src/keystore";
import { BRAND } from "@/src/brand";

let next: { status: number; body?: unknown } | "drop" = { status: 200 };
const sent: { url: string; body: Record<string, unknown> }[] = [];
beforeEach(() => {
  sent.length = 0;
  (keepSignIn as jest.Mock).mockClear();
  closeSession();
  globalThis.fetch = jest.fn(async (url: string, init: RequestInit) => {
    sent.push({ url, body: JSON.parse(String(init.body)) });
    if (next === "drop") throw new Error("offline");
    const n = next;
    return { ok: n.status < 300, status: n.status, json: async () => n.body ?? null } as unknown as Response;
  }) as never;
});

describe("auth (pockets 18-19)", () => {
  test("sign in remembers only {code, phone}: never the PIN or the token", async () => {
    next = { status: 200, body: { token: "TOK", user: { name: "Step1 Owner", is_owner: true }, company: { code: "ST7301" } } };
    expect(await login(" st 7301 ", " 9111107301 ", "4826")).toEqual({ kind: "ok", data: null });
    expect(sent[0].url).toBe("https://preview.test/api/auth/login");
    expect(sent[0].body).toEqual({ company_code: "ST7301", phone: "9111107301", pin: "4826" });
    expect(keepSignIn).toHaveBeenCalledWith({ code: "ST7301", phone: "9111107301" });
    expect(JSON.stringify((keepSignIn as jest.Mock).mock.calls)).not.toMatch(/4826|TOK/);
  });
  test("refusals: the website's detail first; 429 / 5xx / other fallbacks; array details joined; offline", async () => {
    next = { status: 401, body: { detail: "Invalid company code, phone or PIN" } };
    expect(await login("ST7301", "1", "2")).toEqual({ kind: "line", line: "Invalid company code, phone or PIN", status: 401 });
    next = { status: 429, body: { detail: "Too many tries: wait 60 s" } };
    expect((await login("a", "b", "c")) as { line: string }).toMatchObject({ line: "Too many tries: wait 60 s" });
    next = { status: 429, body: {} };
    expect(await login("a", "b", "c")).toMatchObject({ line: "Too many attempts. Please wait before trying again." });
    next = { status: 502, body: null };
    expect(await login("a", "b", "c")).toMatchObject({ line: "Service temporarily unavailable. Please try again shortly." });
    next = { status: 422, body: { detail: [{ msg: "PIN must be 4 digits" }, { msg: "Phone required" }] } };
    expect(await login("a", "b", "c")).toMatchObject({ line: "PIN must be 4 digits Phone required" });
    next = { status: 400, body: {} };
    expect(await login("a", "b", "c")).toMatchObject({ line: "Unable to continue. Please try again." });
    next = "drop";
    expect(await login("a", "b", "c")).toEqual({ kind: "line", line: "Internet nahi hai", status: 0 });
    expect(keepSignIn).not.toHaveBeenCalled();
  });
  test("an account with no PIN yet is sent to the website", async () => {
    next = { status: 200, body: { pin_step: "create" } };
    expect(await login("a", "b", "c")).toMatchObject({ line: "Set your 4-digit PIN on the website first, then sign in here." });
  });
  test("quick PIN refusal is silent (no throw, no session)", async () => {
    next = { status: 401, body: { detail: "Wrong PIN" } };
    await expect(quickLogin({ code: "ST7301", phone: "9" }, "0000")).resolves.toBeUndefined();
    expect(keepSignIn).not.toHaveBeenCalled();
  });
  test("sign-up forms send the website's field names", async () => {
    next = { status: 200, body: { status: "pending" } };
    await signupEmployee({ code: "st7301", name: " Ravi ", phone: "9 ", pin: "1", confirm: "1" });
    expect(sent[0]).toEqual({ url: "https://preview.test/api/auth/signup/employee", body: { company_code: "ST7301", phone: "9", name: "Ravi", pin: "1", confirm_pin: "1" } });
    await signupCompany({ company: " Co ", owner: " O ", phone: "8", digits: "5524", pin: "1", confirm: "1" });
    expect(sent[1].body).toEqual({ company_name: "Co", phone: "8", owner_name: "O", owner_digits_4: "5524", pin: "1", confirm_pin: "1" });
  });
});

describe("brand (pocket 20)", () => {
  test("release server and the Darshan flag", () => {
    expect(BRAND.server).toBe("https://sitepe.app");
    expect(typeof BRAND.signUpVisible).toBe("boolean");
  });
  test("useSession is exported for screens", () => expect(typeof useSession).toBe("function"));
});
