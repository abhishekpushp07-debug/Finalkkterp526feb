import { armPlace, notePlace, takePlace } from "@/src/android/resumePlace";
import { cachedOf, forgetCache, keepCache } from "@/src/android/sessionCache";

describe("Phase 83 REQ-1324 session memory cache", () => {
  beforeEach(() => forgetCache());
  it("keeps only the catalogue and the Home count, for the same person", () => {
    expect(cachedOf("A", "/catalog")).toBeUndefined();
    keepCache("/catalog", { groups: [] });
    keepCache("/version", { v: 1 });
    expect(cachedOf("A", "/catalog")).toEqual({ groups: [] });
    expect(cachedOf("A", "/version")).toBeUndefined();
    expect(cachedOf("B", "/catalog")).toBeUndefined(); // another person: dropped
    expect(cachedOf("A", "/catalog")).toBeUndefined();
  });
  it("a sign-out clears it; the PIN lock keeps it once", () => {
    cachedOf("A", "/catalog");
    keepCache("/catalog", 1);
    notePlace("/report/x", 3, 10);
    armPlace("/report/x"); // the lock
    forgetCache();
    expect(cachedOf("A", "/catalog")).toBe(1);
    forgetCache(); // a sign-out
    expect(cachedOf("A", "/catalog")).toBeUndefined();
  });
});

describe("Phase 83 REQ-1325 scroll place after the PIN", () => {
  it("is taken back once, only by the same screen", () => {
    notePlace("/report/bills", 15, 22);
    armPlace("/report/bills");
    expect(takePlace("/all-reports")).toBeNull();
    expect(takePlace("/report/bills")).toEqual({ index: 15, into: 22 });
    expect(takePlace("/report/bills")).toBeNull();
  });
  it("is not armed when the lock happens on another screen", () => {
    notePlace("/report/bills", 4, 0);
    armPlace("/checking");
    expect(takePlace("/report/bills")).toBeNull();
  });
});
