// Phase 70: shared-renderer presentation only (one figure size per tile row). Nothing here makes or changes a figure.
import { rowSizes } from "@/src/report/tileFit";
import type { Tile } from "@/src/report/types";

const t = (value: number | string, kind = "money2") => ({ label: "x", value, kind }) as unknown as Tile;

describe("Phase 70 tile rows (REQ-1065)", () => {
  it("before the row is measured every card keeps the full 22", () => {
    expect(rowSizes([t(1), t(2)], 0)).toEqual([22, 22]);
  });
  it("the two cards of a row share the size the longer figure needs", () => {
    const [a, b] = rowSizes([t(0), t(15075660.18)], 328);
    expect(a).toBe(b);
    expect(a).toBeLessThan(22);
    expect(a).toBeGreaterThanOrEqual(13);
  });
  it("short figures stay at 22; a last card alone on its row keeps 22", () => {
    expect(rowSizes([t(7, "count"), t(1, "count"), t(15075660.18)], 328)).toEqual([22, 22, 22]);
  });
  it("never below 13 however long the figure", () => {
    expect(Math.min(...rowSizes([t(123456789012345678.12), t(1)], 328))).toBe(13);
  });
  it("the website's value is not touched", () => {
    const items = [t(-7897335.68), t(0)];
    rowSizes(items, 328);
    expect(items.map((x) => x.value)).toEqual([-7897335.68, 0]);
  });
});
