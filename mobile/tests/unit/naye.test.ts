/// <reference types="jest" />
/* eslint-disable import/first -- jest.mock() has to sit above the imports it replaces */
// content.ts names its story icons; the icons themselves do not matter here
jest.mock("lucide-react-native", () => new Proxy({}, { get: () => () => null }));
import { nayeOf, shownStories } from "@/src/content";
import { type Catalog, newerMinor, type Report } from "@/src/pipeline";

// Pocket 11: the 5.2.0 `naye` parser, the Important story placement, form_of lines (14-CHANGES-5.2 §2/§3 shapes).
const rep = (id: string, extra: Partial<Report> = {}): Report => ({ id, name: id, group: "g", level_of: null, about: "", available: true, filters: [], files: [], ...extra });
const view = rep("site.overview");
const cat = (naye: unknown): Catalog =>
  ({
    groups: [{ key: "roznamcha-reports", name: "R", reports: [rep("wallet-ledger"), rep("site.perf", { dikhao: [view] }), rep("loan-interest"), rep("p2.deal-summary")] }],
    home: [],
    more: [],
    naye,
  }) as unknown as Catalog;
const naye = {
  name: "Naye reports",
  story: { place: 2, name: "Important", group: "important" },
  groups: [
    { key: "important", name: "Important", reports: [{ report: "site.perf", name: "Site Performance" }, { report: "gone.report", name: "Not mine" }, { report: "loan-interest", name: "Loan & Interest" }] },
    { key: "site", name: "Site", reports: [{ report: "site.overview", name: "Project Overview", form_of: "site.perf" }] },
    { key: "empty", name: "Empty", reports: [{ report: "nope", name: "x" }] },
  ],
};

describe("naye parser", () => {
  test("groups in website order; lines outside the catalog dropped; a group left empty is dropped", () => {
    const n = nayeOf(cat(naye));
    expect(n?.groups.map((g) => [g.key, g.lines.map((l) => l.report)])).toEqual([
      ["important", ["site.perf", "loan-interest"]],
      ["site", ["site.overview"]],
    ]);
  });
  test("a form_of line is the view's own entry (opened as /reports/{report})", () => {
    expect(nayeOf(cat(naye))?.groups[1].lines[0]).toMatchObject({ report: "site.overview", form_of: "site.perf", spec: { id: "site.overview" } });
  });
  test("missing / empty / odd naye → no section, no story (REQ-385)", () => {
    for (const n of [undefined, null, {}, { groups: [] }, { groups: "x" }, { groups: [{ key: "a", reports: [{ report: "nope" }] }] }]) expect(nayeOf(cat(n))).toBeNull();
  });
});

describe("Important story (D-37)", () => {
  test("placed 2nd, the first story unchanged, its reports in the Important order", () => {
    const shown = shownStories(cat(naye));
    expect(shown[0].story.key).toBe("wallet");
    expect(shown[1].story.key).toBe("important");
    expect(shown[1].story.name).toBe("Important");
    expect(shown[1].reports.map((r) => r.id)).toEqual(["site.perf", "loan-interest"]);
    expect(shown.filter((s) => s.story.key === "important")).toHaveLength(1);
  });
  test("no story when naye.story is missing or its group is not there", () => {
    expect(shownStories(cat({ ...naye, story: null })).some((s) => s.story.key === "important")).toBe(false);
    expect(shownStories(cat({ ...naye, story: { place: 2, name: "Important", group: "other" } })).some((s) => s.story.key === "important")).toBe(false);
    expect(shownStories(cat({ groups: [] })).some((s) => s.story.key === "important")).toBe(false);
  });
});

describe("guide tolerance (D-41)", () => {
  test("a newer minor / patch on the same major is newer; same, older or another major is not", () => {
    expect(newerMinor("5.3.0", "5.2.0")).toBe(true);
    expect(newerMinor("5.2.1", "5.2.0")).toBe(true);
    expect(newerMinor("5.2.0", "5.2.0")).toBe(false);
    expect(newerMinor("5.1.0", "5.2.0")).toBe(false);
    expect(newerMinor("6.0.0", "5.2.0")).toBe(false);
  });
});
