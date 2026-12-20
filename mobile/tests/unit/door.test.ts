/// <reference types="jest" />
/* eslint-disable import/first -- jest.mock() has to sit above the imports it replaces */
jest.mock("@/src/keystore", () => ({ forgetKey: jest.fn(async () => undefined), keepSignIn: jest.fn(async () => undefined) }));

import { call, closeSession, HOST, LIVE_BASE, openSession } from "@/src/door";
import { forgetKey } from "@/src/keystore";

type Out = { status: number; body?: unknown; headers?: Record<string, string> };
const reply = ({ status, body = {}, headers = {} }: Out) =>
  ({ ok: status >= 200 && status < 300, status, json: async () => body, headers: { get: (k: string) => headers[k] ?? null } }) as unknown as Response;
let queue: (Out | "drop")[] = [];
const seen: { url: string; init: RequestInit }[] = [];
beforeEach(() => {
  queue = [];
  seen.length = 0;
  closeSession();
  globalThis.fetch = jest.fn(async (url: string, init: RequestInit) => {
    seen.push({ url, init });
    const next = queue.shift() ?? { status: 200 };
    if (next === "drop") throw new Error("offline");
    return reply(next);
  }) as never;
});

describe("door base (pockets 2)", () => {
  test("dev reads EXPO_PUBLIC_API_BASE; release base is the brand server", async () => {
    queue = [{ status: 200, body: { a: 1 } }];
    await call("/version");
    expect(seen[0].url).toBe("https://preview.test/api/owner-app/v1/version");
    expect(HOST).toBe("https://preview.test");
    expect(LIVE_BASE).toBe("https://sitepe.app/api/owner-app/v1");
  });
  test("bearer token from the session", async () => {
    openSession({ token: "T1", person: { name: "A", owner: true } });
    await call("/catalog");
    expect((seen[0].init.headers as Record<string, string>).Authorization).toBe("Bearer T1");
  });
});

describe("status rules (pockets 3-5)", () => {
  test("ok answer", async () => {
    queue = [{ status: 200, body: { x: 2 } }];
    expect(await call("/a")).toEqual({ kind: "ok", data: { x: 2 } });
  });
  test("401 closes the session; 401 Unlinked also forgets the key", async () => {
    openSession({ token: "T", person: { name: "A", owner: true } });
    queue = [{ status: 401, body: { detail: "x" } }];
    expect(await call("/b")).toEqual({ kind: "gone" });
    queue = [{ status: 401, body: { detail: "Unlinked" } }];
    expect(await call("/b2")).toEqual({ kind: "gone" });
    expect(forgetKey).toHaveBeenCalled();
  });
  test("403 shows the website's detail as sent, no Try again", async () => {
    queue = [{ status: 403, body: { detail: "This report is not in your access." } }];
    expect(await call("/c")).toEqual({ kind: "line", line: "This report is not in your access.", again: false, status: 403, detail: "This report is not in your access." });
  });
  test("409 / 400 / 404 pass the detail through with Try again; an empty detail still gets a line", async () => {
    queue = [{ status: 409, body: { detail: "Kisi ne badal diya" } }];
    expect(await call("/d")).toMatchObject({ kind: "line", line: "Kisi ne badal diya", again: true, status: 409 });
    queue = [{ status: 404, body: { detail: "Report not found" } }];
    expect(await call("/e")).toMatchObject({ kind: "line", line: "Report not found", status: 404 });
    expect(seen).toHaveLength(2); // the 409 and the 404: a 404 with the website's reason is a refusal, never asked again
  });
  test("F-55-2 / F-62-3: a 5xx (or bare 404) read is asked once more; still broken → the website's line, else the guide's", async () => {
    jest.useFakeTimers();
    const run = async (path: string) => {
      const p = call(path);
      await jest.advanceTimersByTimeAsync(1100);
      return p;
    };
    queue = [{ status: 500, body: { detail: "Checking is being updated" } }, { status: 500, body: { detail: "Checking is being updated" } }];
    expect(await run("/e5")).toMatchObject({ kind: "line", line: "Checking is being updated", again: true, status: 500 });
    queue = [{ status: 502, body: {} }, { status: 502, body: {} }];
    expect(await run("/e6")).toMatchObject({ kind: "line", line: "Thodi der baad dobara kholiye", again: true, status: 502 });
    queue = [{ status: 404, body: {} }, { status: 404, body: {} }];
    expect(await run("/e7")).toMatchObject({ kind: "line", line: "Thodi der baad dobara kholiye", status: 404 });
    seen.length = 0;
    queue = [{ status: 502, body: {} }, { status: 200, body: { ok: 1 } }];
    expect(await run("/e8")).toEqual({ kind: "ok", data: { ok: 1 } });
    expect(seen).toHaveLength(2); // once, then the answer
    seen.length = 0;
    queue = [{ status: 504 }, { status: 504 }, { status: 504 }];
    await run("/e9");
    expect(seen).toHaveLength(2); // never a loop
    // F-73b: the website already re-asked; its 502 line shows at once, no app re-ask on top
    seen.length = 0;
    queue = [{ status: 502, body: { detail: "Website abhi jawab nahi de rahi. Thodi der baad dobara kholiye." } }];
    expect(await run("/e10")).toMatchObject({ kind: "line", line: "Website abhi jawab nahi de rahi. Thodi der baad dobara kholiye.", status: 502 });
    expect(seen).toHaveLength(1);
    jest.useRealTimers();
  });
  test("F-62-3: a refusal (4xx) and a save are never asked again", async () => {
    queue = [{ status: 400, body: { detail: "Bad filter" } }];
    expect(await call("/f1")).toMatchObject({ kind: "line", line: "Bad filter", status: 400 });
    queue = [{ status: 502, body: {} }];
    expect(await call("/f2", { a: 1 })).toMatchObject({ kind: "line", line: "This report could not be read", status: 502 });
    expect(seen).toHaveLength(2);
  });
  test("F-36-1: a screen that mounts again while its shared read is being aborted gets a read of its own", async () => {
    queue = [{ status: 200, body: { n: 1 } }, { status: 200, body: { n: 2 } }];
    const a = new AbortController();
    const first = call("/g", undefined, undefined, undefined, { signal: a.signal });
    a.abort();
    const b = new AbortController();
    const second = call("/g", undefined, undefined, undefined, { signal: b.signal });
    expect(await first).toEqual({ kind: "quiet" });
    expect(await second).toEqual({ kind: "ok", data: { n: 2 } });
    expect(seen.length).toBe(2);
  });
  test("451 closes the session", async () => {
    openSession({ token: "T", person: { name: "A", owner: true } });
    queue = [{ status: 451, body: { detail: "Locked" } }];
    expect(await call("/f")).toEqual({ kind: "gone" });
  });
  test("423 retries, then answers", async () => {
    jest.useFakeTimers();
    queue = [{ status: 423 }, { status: 200, body: { ok: 1 } }];
    const p = call("/g", undefined, undefined, 3);
    await jest.advanceTimersByTimeAsync(2100);
    expect(await p).toEqual({ kind: "ok", data: { ok: 1 } });
    jest.useRealTimers();
  });
  test("503 retries 3 times, then one calm line (its detail if any)", async () => {
    jest.useFakeTimers();
    queue = [{ status: 503 }, { status: 503 }, { status: 503 }, { status: 503, body: { detail: "Maintenance" } }];
    const p = call("/h");
    await jest.advanceTimersByTimeAsync(16000);
    expect(await p).toMatchObject({ kind: "line", line: "Maintenance", again: true, status: 503 });
    expect(seen).toHaveLength(4);
    jest.useRealTimers();
  });
  test("429 long wait keeps the address quiet; Universal books gets its line", async () => {
    queue = [{ status: 429, headers: { "Retry-After": "120" } }];
    expect(await call("/i")).toEqual({ kind: "quiet" });
    expect(await call("/i?x=1")).toEqual({ kind: "quiet" });
    expect(seen).toHaveLength(1);
    queue = [{ status: 429, body: { detail: "" } }];
    expect(await call("/universal/books", { a: 1 })).toMatchObject({ kind: "line", line: "Two books are being made. Try again in a moment.", again: true });
  });
  test("no answer → the offline line, marked dropped", async () => {
    queue = ["drop"];
    expect(await call("/j")).toEqual({ kind: "line", line: "Internet nahi hai", again: true, dropped: true });
  });
});

describe("idempotency key (pocket 6)", () => {
  test("a save sends the caller's key, and the same key again when it is resent after no answer", async () => {
    queue = ["drop", { status: 200, body: { saved: true } }];
    const extra = { headers: { "Idempotency-Key": "K-1" } };
    expect(await call("/masters/unit", { name: "x" }, undefined, 3, extra)).toMatchObject({ dropped: true });
    expect(await call("/masters/unit", { name: "x" }, undefined, 3, extra)).toEqual({ kind: "ok", data: { saved: true } });
    expect(seen.map((s) => (s.init.headers as Record<string, string>)["Idempotency-Key"])).toEqual(["K-1", "K-1"]);
    expect(seen[0].init.method).toBe("POST");
  });
  test("identical plain GETs at the same time share one request", async () => {
    queue = [{ status: 200, body: { n: 1 } }];
    const [a, b] = await Promise.all([call("/same"), call("/same")]);
    expect(a).toEqual(b);
    expect(seen).toHaveLength(1);
  });
});
