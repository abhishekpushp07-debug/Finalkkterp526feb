import { GUIDE, needsNewApp, newerMinor, partsOf, PIPELINE } from "@/src/pipeline";

// Phase 39 pocket 1 / D-43
describe("guide version rule (D-41 + D-43)", () => {
  it("reads major / minor / patch", () => {
    expect(partsOf("5.3.0")).toEqual([5, 3, 0]);
    expect(partsOf("6")).toEqual([6, 0, 0]);
    expect(partsOf("5.x.1")).toEqual([5, 0, 1]);
    expect(partsOf("")).toBeNull();
    expect(partsOf(undefined)).toBeNull();
  });
  it("same major: keeps working (a newer minor only gets the dot)", () => {
    for (const v of ["5.2.0", "5.3.0", "5.9.0", "5.0.1"]) expect(needsNewApp({ pipeline: PIPELINE, guide_version: v })).toBe(false);
    expect(newerMinor("5.9.0", GUIDE)).toBe(true);
    expect(newerMinor("5.5.0", GUIDE)).toBe(false);
    expect(newerMinor("5.4.1", GUIDE)).toBe(false);
    expect(newerMinor("5.5.1", GUIDE)).toBe(false);
    expect(newerMinor("5.6.0", GUIDE)).toBe(false);
    expect(newerMinor("5.6.1", GUIDE)).toBe(true);
    expect(GUIDE).toBe("5.6.0");
  });
  it("different major or pipeline: Naya app chahiye", () => {
    expect(needsNewApp({ pipeline: PIPELINE, guide_version: "6.0.0" })).toBe(true);
    expect(needsNewApp({ pipeline: PIPELINE, guide_version: "4.9.9" })).toBe(true);
    expect(needsNewApp({ pipeline: "owner-app/v2", guide_version: "5.2.0" })).toBe(true);
  });
  it("missing answer or fields: as today", () => {
    expect(needsNewApp(null)).toBe(false);
    expect(needsNewApp(undefined)).toBe(false);
    expect(needsNewApp({})).toBe(false);
    expect(needsNewApp({ pipeline: PIPELINE })).toBe(false);
  });
});
