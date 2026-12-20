import { cap, deIso, periodLine } from "@/src/format";
import { meanings, tileLayout } from "@/src/report/tileLook";
import type { Tile } from "@/src/report/types";

const t = (label: string, value: number, kind: Tile["kind"], tone?: Tile["tone"]): Tile => ({ label, value, kind, tone });
// Bank book as the website sends it: the tones are its 8-colour rotation (navy, teal, blue, green, purple, rose, gold, slate)
const bank = [t("Closing balance", -7897335.68, "money2", "navy"), t("Opening balance", 0, "money2", "teal"), t("Opening added in period", 0, "money2", "blue"),
  t("Money in", 7178324.5, "money2", "green"), t("Money out", 15075660.18, "money2", "purple"), t("Entries", 2270, "count", "rose"),
  t("Reversals / refunds", 726, "count", "gold"), t("Banks", 1, "count", "slate")];

describe("Phase 76 look", () => {
  it("hero = first money tile; counts → chip row in website order; the rest stay tiles", () => {
    expect(tileLayout(bank, true)).toEqual({ hero: 0, grid: [1, 2, 3, 4], chips: [5, 6, 7] });
    expect(tileLayout(bank, false).hero).toBe(-1);
    expect(tileLayout([{ ...bank[1], hero: true }, ...bank.slice(1)], true).hero).toBe(0);
  });
  it("accents only by meaning: the rotation is not meaning, a negative is rose, a tone that breaks the rotation is kept", () => {
    expect(meanings(bank)).toEqual(["rose", undefined, undefined, undefined, undefined, undefined, undefined, undefined]);
    expect(meanings([t("A", 1, "count", "navy"), t("Laal din", 2, "count", "rose"), t("C", 3, "count", "blue")])).toEqual([undefined, "rose", undefined]);
  });
  it("labels get a capital first letter, words unchanged; ISO dates shown as dates; ranges short", () => {
    expect(cap("missing history count")).toBe("Missing history count");
    expect(deIso("2026-12-01 → 2026-12-16")).toBe("01 Dec 2026 → 16 Dec 2026");
    expect(deIso("PAY01551/2026-27")).toBe("PAY01551/2026-27");
    expect(periodLine({ from: "2026-04-01", to: "2026-12-19", text: "x" })).toBe("1 Apr – 19 Dec 2026");
    expect(periodLine({ from: "2025-04-01", to: "2026-01-05", text: "x" })).toBe("1 Apr 2025 – 5 Jan 2026");
    expect(periodLine({ from: "2026-12-19", to: "2026-12-19", text: "x" })).toBe("19 Dec 2026");
    expect(periodLine({ text: "All recorded history → 2026-12-20" })).toBe("All recorded history → 20 Dec 2026");
  });
});
