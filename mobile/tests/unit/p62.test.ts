// Phase 62 (guide 5.6.0): pins state, the multi-site ask, the "Asli entry" pill's rule.
/* eslint-disable import/first -- jest.mock() has to sit above the imports it replaces */
const mockCall = jest.fn();
jest.mock("@/src/door", () => ({ call: (...a: unknown[]) => mockCall(...a) }));

import { originalOf } from "@/src/checking/original";
import type { Detail } from "@/src/checking/types";
import { isPinned, nextPins, pinIds, pinsOf, setPin, shownPins } from "@/src/pins";
import type { Catalog, Report } from "@/src/pipeline";
import { query } from "@/src/report/useReport";

const rep = (id: string): Report => ({ id, name: id.toUpperCase(), group: "g", level_of: null, about: "", available: true, filters: [], files: [] });
const catalog = (ids: string[] | null): Catalog => ({ groups: [], home: [], more: [], pinned: ids ? { most: 8, reports: ids.map(rep) } : undefined });

describe("pins (5.6 §3)", () => {
  beforeEach(() => mockCall.mockReset());
  it("starts from catalog.pinned; no field → no pins", () => {
    expect(pinIds(pinsOf(catalog(["a", "b"])))).toEqual(["a", "b"]);
    expect(pinsOf(catalog(null))).toBeNull();
    expect(shownPins(pinsOf(catalog(null)))).toEqual([]);
    expect(isPinned(pinsOf(catalog(["a"])), "a")).toBe(true);
  });
  it("the full new list: a pin goes last, unpin removes, no repeats", () => {
    expect(nextPins(["a", "b"], "c", true)).toEqual(["a", "b", "c"]);
    expect(nextPins(["a", "b"], "a", true)).toEqual(["a", "b"]);
    expect(nextPins(["a", "b"], "a", false)).toEqual(["b"]);
    expect(nextPins([], "a", false)).toEqual([]);
  });
  it("Home shows the website's order, at most `most`", () => {
    const ids = "abcdefghij".split("");
    expect(shownPins({ most: 8, reports: ids.map(rep) }).map((r) => r.id)).toEqual(ids.slice(0, 8));
    expect(shownPins({ most: 12, reports: ids.map(rep) })).toHaveLength(8); // F-62-3: never more than 8 drawn
    expect(shownPins({ most: 0, reports: ids.map(rep) })).toHaveLength(8);
  });
  it("PUT /pins with the whole list; the website's answer becomes the state (not before)", async () => {
    const c = catalog(["a"]);
    let settle: (v: unknown) => void = () => undefined;
    mockCall.mockResolvedValueOnce({ kind: "ok", data: { most: 8, reports: [rep("a")] } }); // the fresh GET /pins
    mockCall.mockReturnValueOnce(new Promise((ok) => (settle = ok)));
    const run = setPin(c, "b", true);
    await new Promise((ok) => setTimeout(ok, 0));
    expect(mockCall).toHaveBeenNthCalledWith(1, "/pins");
    expect(mockCall).toHaveBeenNthCalledWith(2, "/pins", { pins: ["a", "b"] }, undefined, 0, { method: "PUT" });
    expect(pinIds(pinsOf(c))).toEqual(["a"]); // nothing flips while the website has not answered
    settle({ kind: "ok", data: { most: 8, reports: [rep("a"), rep("b")] } });
    await expect(run).resolves.toBeNull();
    expect(pinIds(pinsOf(c))).toEqual(["a", "b"]);
    expect(pinsOf(catalog(["z"]))?.reports.map((r) => r.id)).toEqual(["z"]); // a fresh catalog wins again
  });
  it("a refusal returns the website's line and keeps the state", async () => {
    const c = catalog("abcdefgh".split(""));
    const fresh8 = { kind: "ok", data: { most: 8, reports: "abcdefgh".split("").map(rep) } };
    mockCall.mockResolvedValueOnce(fresh8);
    mockCall.mockResolvedValueOnce({ kind: "line", line: "Zyada se zyada 8 reports pin ho sakti hain.", again: true, status: 400 });
    await expect(setPin(c, "x", true)).resolves.toBe("Zyada se zyada 8 reports pin ho sakti hain.");
    expect(pinIds(pinsOf(c))).toHaveLength(8);
    mockCall.mockResolvedValueOnce(fresh8);
    mockCall.mockResolvedValueOnce({ kind: "line", line: "Not in your access", again: false, status: 403 });
    await expect(setPin(c, "a", false)).resolves.toBe("Not in your access");
    expect(isPinned(pinsOf(c), "a")).toBe(true);
  });
});

describe("F-62-1: pin / unpin reads the list fresh first", () => {
  beforeEach(() => mockCall.mockReset());
  it("another phone added a pin after Home loaded → it is kept", async () => {
    const c = catalog(["a"]); // Home loaded with [a]
    mockCall.mockResolvedValueOnce({ kind: "ok", data: { most: 8, reports: [rep("a"), rep("x")] } }); // x pinned elsewhere since
    mockCall.mockResolvedValueOnce({ kind: "ok", data: { most: 8, reports: [rep("a"), rep("x"), rep("b")] } });
    await expect(setPin(c, "b", true)).resolves.toBeNull();
    expect(mockCall).toHaveBeenNthCalledWith(2, "/pins", { pins: ["a", "x", "b"] }, undefined, 0, { method: "PUT" });
    expect(pinIds(pinsOf(c))).toEqual(["a", "x", "b"]);
  });
  it("unpin removes only this id from the fresh list", async () => {
    const c = catalog(["a", "b"]);
    mockCall.mockResolvedValueOnce({ kind: "ok", data: { most: 8, reports: [rep("y"), rep("a"), rep("b")] } });
    mockCall.mockResolvedValueOnce({ kind: "ok", data: { most: 8, reports: [rep("y"), rep("b")] } });
    await setPin(c, "a", false);
    expect(mockCall).toHaveBeenNthCalledWith(2, "/pins", { pins: ["y", "b"] }, undefined, 0, { method: "PUT" });
  });
  it("the fresh read fails → its line, no PUT, state unchanged", async () => {
    const c = catalog(["a"]);
    mockCall.mockResolvedValueOnce({ kind: "line", line: "Internet nahi hai", again: true });
    await expect(setPin(c, "b", true)).resolves.toBe("Internet nahi hai");
    expect(mockCall).toHaveBeenCalledTimes(1);
    expect(pinIds(pinsOf(c))).toEqual(["a"]);
    mockCall.mockResolvedValueOnce({ kind: "gone" });
    await expect(setPin(c, "b", true)).resolves.toBeNull();
    expect(mockCall).toHaveBeenCalledTimes(2);
  });
});

describe("multi-site ask (5.6 §1)", () => {
  it("two sites go as site=a,b (plain comma); one site as before", () => {
    expect(query({ site: "a1,b2", date_to: "2026-12-18" })).toBe("site=a1,b2&date_to=2026-12-18");
    expect(query({ site: "19d839b6-160b-4059-a39b-fbf5d0488528" })).toBe("site=19d839b6-160b-4059-a39b-fbf5d0488528");
    expect(query({ q: "a b&c" })).toBe("q=a%20b%26c");
  });
});

describe("Asli entry pill (5.6 §2)", () => {
  const d = (original: unknown): Detail => ({ module: "expenses", id: "r", date: null, facts: [], original } as Detail);
  it("only when the answer has original.path", () => {
    const o = { entry: { module: "expenses", id: "a6" }, path: "/entries/expenses/a6", title: "Asli entry" };
    expect(originalOf(d(o))).toEqual(o);
    expect(originalOf(d(null))).toBeNull();
    expect(originalOf(d(undefined))).toBeNull();
    expect(originalOf(d({ entry: { module: "x", id: "y" } }))).toBeNull();
  });
});
