/// <reference types="jest" />
import { changedCount, currentOf, defaultOf, forgetFilters, idsOf, keepFilters, listExtra, put, recallFilters, resetAll, shownFilters } from "@/src/filters/model";
import { CHANGED, forgetHeld, GONE, held, lineOf, NOT_SAVED, staleOf } from "@/src/masters/held";

const F = (o: Record<string, unknown>) => ({ key: "k", label: "K", kind: "text", hidden: false, required: false, default: null, ...o }) as never;
const filters = [
  F({ key: "sites", kind: "multi", list: "sites" }),
  F({ key: "date_from", kind: "date", default: "2026-04-01" }),
  F({ key: "all_time", kind: "flag", default: false }),
  F({ key: "type", kind: "choice", list: "party-types" }),
  F({ key: "parties", kind: "multi", list: "parties" }),
  F({ key: "group", kind: "text", hidden: true }),
];

describe("filters (pockets 11-13)", () => {
  test("catalog → panel: hidden filters are not shown", () => expect(shownFilters(filters).map((f: { key: string }) => f.key)).not.toContain("group"));
  test("defaults in sending form", () => {
    expect(defaultOf(filters[1])).toBe("2026-04-01");
    expect(defaultOf(filters[2])).toBe("0");
    expect(currentOf(filters[2], { all_time: "true" })).toBe("1");
    expect(currentOf(filters[0], { sites: "" })).toBe("");
  });
  test("put leaves out a value equal to the default; Reset keeps hidden ones", () => {
    expect(put({}, filters[1], "2026-04-01")).toEqual({});
    expect(put({}, filters[1], "2026-05-01")).toEqual({ date_from: "2026-05-01" });
    expect(resetAll(filters, { sites: "a,b", group: "g1", date_from: "2026-05-01" })).toEqual({ group: "g1" });
  });
  test("badge count against the opened params (half-filled compare)", () => {
    expect(changedCount(filters, { sites: "a" })).toBe(1);
    expect(changedCount(filters, { sites: "a" }, { sites: "a" })).toBe(0);
    expect(changedCount(filters, { date_from: "2026-04-01", group: "x" })).toBe(0);
  });
  test("parties list takes the chosen party type; ids split", () => {
    expect(listExtra(filters[4], filters, { type: "Labour Contractor" })).toBe("type=Labour%20Contractor");
    expect(listExtra(filters[0], filters, {})).toBe("");
    expect(idsOf("a,,b")).toEqual(["a", "b"]);
  });
  test("per-report memory, forgotten on Darshan", () => {
    keepFilters("r1", { sites: "a" });
    expect(recallFilters("r1")).toEqual({ sites: "a" });
    forgetFilters();
    expect(recallFilters("r1")).toBeUndefined();
  });
});

describe("masters held (pockets 16-17)", () => {
  test("409 / 404 are stale (refresh); an empty 4xx detail gets the not-saved line; 5xx keeps its line", () => {
    expect(staleOf({ kind: "line", line: "x", again: true, status: 409, detail: "" } as never)).toBe(true);
    expect(staleOf({ kind: "line", line: GONE, again: true } as never)).toBe(true);
    expect(staleOf({ kind: "line", line: "Bad", again: true, status: 400, detail: "Bad" } as never)).toBe(false);
    expect(lineOf({ kind: "line", line: "x", again: true, status: 400, detail: "" } as never)).toBe(NOT_SAVED);
    expect(lineOf({ kind: "line", line: "Name taken", again: true, status: 400, detail: "Name taken" } as never)).toBe("Name taken");
    expect(lineOf({ kind: "line", line: "This report could not be read", again: true, status: 503, detail: "" } as never)).toBe("This report could not be read");
    expect(CHANGED).toMatch(/dobara/);
  });
  test("forgetHeld clears the held row", () => {
    held.row = { id: "1" } as never;
    held.stale = true;
    forgetHeld();
    expect(held).toEqual({ row: null, stale: false });
  });
});
