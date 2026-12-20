import { periodLine } from "@/src/format";

// F-80 R-BUG-655: an open from an "All recorded history" source sends date_from 1900-01-01 — never shown as a date.
describe("periodLine from the start", () => {
  it("the website's 1900 text becomes Shuru se – <to>", () => {
    expect(periodLine({ from: "1900-01-01", to: "2026-12-20", text: "01 Jan 1900 to 20 Dec 2026" })).toBe("Shuru se – 20 Dec 2026");
    expect(periodLine({ from: "1900-01-01", to: "2026-12-20", text: "1900-01-01 → 2026-12-20" })).toBe("Shuru se – 20 Dec 2026");
  });
  it("a sent text without 1900 is kept, ISO dates shown as dates", () => {
    expect(periodLine({ from: "1900-01-01", to: "2026-12-20", text: "All recorded history → 2026-12-20" })).toBe("All recorded history → 20 Dec 2026");
  });
  it("ordinary ranges unchanged", () => {
    expect(periodLine({ from: "2026-04-01", to: "2026-12-20", text: "x" })).toBe("1 Apr – 20 Dec 2026");
  });
});
