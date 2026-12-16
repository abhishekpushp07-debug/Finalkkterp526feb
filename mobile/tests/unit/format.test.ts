/// <reference types="jest" />
import { show } from "@/src/format";

// Pockets 7-10: every value the harness's fmt.py (the pipeline's kind rules) formats must read the same in the app.
const CASES: [unknown, string, string][] = require("./fmt_cases.json");

describe("format.show against fmt.py", () => {
  test.each(CASES)("%p as %s", (value, kind, want) => {
    expect(show(value as never, kind as never)).toBe(want);
  });

  test("lakh / crore grouping", () => {
    expect(show(123456789, "count")).toBe("12,34,56,789");
    expect(show(-1234567, "money")).toBe("-₹12,34,567");
  });
});
