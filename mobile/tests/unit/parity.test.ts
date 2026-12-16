import { indian, show } from "@/src/format";

// Phase 23: one website figure, one string, on every screen. Every surface (tiles, tables, facts, Checking strip /
// badge / header) formats through src/format.ts; these pin the cases seen live on 2026-12-16.
describe("phase 23 format parity", () => {
  it("rounds the website's float noise the same way everywhere", () => {
    expect(show(6265929.030000002, "money2")).toBe("₹62,65,929.03");
    expect(show(16833944.510000005, "money2")).toBe("₹1,68,33,944.51");
  });

  it("shows negatives one way: minus before the rupee sign", () => {
    expect(show(-9615567.77, "money2")).toBe("-₹96,15,567.77");
    expect(show(-1200.5, "money2")).toBe("-₹1,200.50");
    expect(show(-710, "money")).toBe("-₹710");
    expect(show(-1234, "count")).toBe("-1,234");
  });

  it("the Checking strip, badge and header share one count format", () => {
    expect(indian(4455)).toBe("4,455");
    expect(indian(3362)).toBe(show(3362, "count"));
  });

  it("pct keeps one decimal, big or small", () => {
    expect(show(-3387.23, "pct")).toBe("-3387.2 %");
    expect(show(42.44, "pct")).toBe("42.4 %");
  });

  it("dates read the same on every screen", () => {
    expect(show("2026-04-01", "date")).toBe("01 Apr 2026");
    expect(show("2026-12-16T00:00:00", "date")).toBe("16 Dec 2026");
    expect(show(null, "money2")).toBe("—");
  });
});
