import { greetingOf, greetLine, nextSeen, shouldCheer } from "@/src/delight/greeting";

describe("Phase 81 REQ-1280 greeting", () => {
  it.each([
    [9, "Suprabhat"], [4, "Suprabhat"], [11, "Suprabhat"],
    [14, "Shubh dopahar"], [12, "Shubh dopahar"],
    [18, "Shubh sandhya"], [16, "Shubh sandhya"],
    [22, "Shubh ratri"], [20, "Shubh ratri"], [0, "Shubh ratri"], [3, "Shubh ratri"],
  ])("%i h → %s", (h, want) => expect(greetingOf(h)).toBe(want));
  it("adds the website's name, none → greeting alone", () => {
    expect(greetLine(9, " Ramesh ")).toBe("Suprabhat, Ramesh");
    expect(greetLine(22, "")).toBe("Shubh ratri");
  });
});

describe("Phase 81 REQ-1281 one-time cheer", () => {
  const D = "2026-12-20";
  it("cheers when pending goes from > 0 to 0", () => expect(shouldCheer({ had: true, done: null }, 0, D)).toBe(true));
  it("not while still 0 on the next open", () => {
    const after = nextSeen({ had: true, done: null }, 0, D);
    expect(after).toEqual({ had: false, done: D });
    expect(shouldCheer(after, 0, D)).toBe(false);
  });
  it("not again the same website day (0 → 3 → 0)", () => {
    const back = nextSeen({ had: false, done: D }, 3, D);
    expect(shouldCheer(back, 0, D)).toBe(false);
    expect(shouldCheer(back, 0, "2026-12-21")).toBe(true);
  });
  it("never on a first look at 0, never while pending > 0", () => {
    expect(shouldCheer({ had: false, done: null }, 0, D)).toBe(false);
    expect(shouldCheer({ had: true, done: null }, 2, D)).toBe(false);
  });
  it("keeps no count", () => expect(Object.keys(nextSeen({ had: true, done: null }, 7, D)).sort()).toEqual(["done", "had"]));
});
