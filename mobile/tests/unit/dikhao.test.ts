/// <reference types="jest" />
/* eslint-disable import/first -- jest.mock() has to sit above the imports it replaces */
// content.ts names its story icons; the icons themselves do not matter here
jest.mock("lucide-react-native", () => new Proxy({}, { get: () => () => null }));
import { reportIndex, specIndex, viewsOf } from "@/src/content";
import type { Catalog, Report } from "@/src/pipeline";
import { carry, chips } from "@/src/report/views";

// Pocket 16: the 5.1.0 "दिखाओ" parser, filter carry and chooser chips (shapes from the guide's 14-CHANGES-5.1 §2).
const f = (key: string) => ({ key, label: key, kind: "multi", list: null, about: "", choices: null, default: null, hidden: false, required: false });
const rep = (id: string, keys: string[], extra: Partial<Report> = {}): Report => ({ id, name: id.toUpperCase(), group: "g", level_of: null, about: "", available: true, filters: keys.map(f) as never, files: [], ...extra });
const views = [rep("v.summary", ["date_from", "date_to", "sites"]), rep("v.by-bank", ["date_from", "date_to", "banks"]), rep("v.locked", [], { available: false })];
const base = rep("pay", ["date_from", "date_to", "sites", "parties"], { dikhao: views });
const catalog = { groups: [{ key: "g", name: "G", reports: [base, rep("bank-book", ["date_from"])] }], home: [], more: [] } as unknown as Catalog;

describe("dikhao parser (tolerant)", () => {
  test("views in website order; a view the person may not open is left out", () => {
    expect(viewsOf(base).map((v) => v.id)).toEqual(["v.summary", "v.by-bank"]);
  });
  test("missing, null or odd dikhao = no views", () => {
    expect(viewsOf(rep("x", []))).toEqual([]);
    expect(viewsOf(rep("x", [], { dikhao: null as never }))).toEqual([]);
    expect(viewsOf(rep("x", [], { dikhao: [null, { name: "no id" }] as never }))).toEqual([]);
    expect(viewsOf(undefined)).toEqual([]);
  });
  test("the report screen finds a view by id; the lists (reportIndex) stay the catalog's own reports", () => {
    expect(specIndex(catalog).get("v.by-bank")?.filters.map((x) => x.key)).toEqual(["date_from", "date_to", "banks"]);
    expect(reportIndex(catalog).has("v.by-bank")).toBe(false);
    expect(specIndex(catalog).has("v.locked")).toBe(false);
  });
});

describe("filter carry (D-31)", () => {
  test("same-key values go along, others take the view's defaults", () => {
    const params = { date_from: "2026-12-01", date_to: "2026-12-16", sites: "s1", parties: "p1" };
    expect(carry(base, views[0], params)).toEqual({ date_from: "2026-12-01", date_to: "2026-12-16", sites: "s1" });
    expect(carry(base, views[1], params)).toEqual({ date_from: "2026-12-01", date_to: "2026-12-16" });
  });
  test("a level's own params (not filters) are never carried; back to the report keeps the shared keys", () => {
    expect(carry(base, views[0], { path: "x", date_from: "2026-12-01" })).toEqual({ date_from: "2026-12-01" });
    expect(carry(views[1], base, { date_from: "a", banks: "b1" })).toEqual({ date_from: "a" });
  });
});

describe("chooser state", () => {
  test("switching report → view → report keeps the shared keys, never the view-only ones", () => {
    const start = { date_from: "2026-12-01", sites: "s1", parties: "p1" };
    const inView = carry(base, views[0], start);
    expect(carry(views[0], base, { ...inView, checked: "1" })).toEqual({ date_from: "2026-12-01", sites: "s1" });
  });
});

describe("chooser chips (D-30)", () => {
  test("the report itself first by its own name, then the views", () => {
    expect(chips(base, viewsOf(base))).toEqual([
      { key: "pay", label: "PAY" },
      { key: "v.summary", label: "V.SUMMARY" },
      { key: "v.by-bank", label: "V.BY-BANK" },
    ]);
  });
});
