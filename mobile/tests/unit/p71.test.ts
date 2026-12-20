// Phase 71: a sentence-valued tile (website text, e.g. "population" / "date basis") wraps instead of shrinking. Presentation only.
import { rowSizes, tileRows } from "@/src/report/tileFit";
import type { Tile } from "@/src/report/types";

const t = (value: number | string, kind = "money2") => ({ label: "x", value, kind }) as unknown as Tile;
const sentence = t("External invoices and source-linked settlements; inactive parties retained", "text");

describe("Phase 71 prose tiles", () => {
  it("a long text value gets 0 (wrap, no fit)", () => {
    expect(rowSizes([sentence, t(5)], 328)[0]).toBe(0);
  });
  it("its row partner is sized on its own figure, not on the sentence", () => {
    expect(rowSizes([sentence, t(5)], 328)[1]).toBe(22);
  });
  it("short text such as 'FD 10 · BG 0' still fits on one line", () => {
    expect(rowSizes([t("FD 10 · BG 0", "text"), t(1)], 328)[0]).toBeGreaterThan(0);
  });
});

describe("Phase 71 tile rows with a sentence", () => {
  it("the sentence gets its own row; the figures around it pair up in order", () => {
    const { rows } = tileRows([sentence, t(1), t(2), sentence, t(3)]);
    expect(rows).toEqual([[0], [1, 2], [3], [4]]);
  });
});
