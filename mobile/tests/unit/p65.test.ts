// Phase 65: the card anatomy's pure rules (src/report/anatomy.ts).
import { accentOf, rowCard, rowFacts, rowParts, tileFacts } from "@/src/report/anatomy";
import type { Column, Tone } from "@/src/report/types";

const cols: Column[] = [
  { key: "site", label: "site", kind: "text" },
  { key: "count", label: "entries", kind: "count" },
  { key: "revenue", label: "revenue", kind: "money2" },
  { key: "net", label: "net receipts", kind: "money2" },
  { key: "margin", label: "margin", kind: "pct" },
];
const row = { site: "OFFICE", count: 3, revenue: 147700, net: 140500, margin: 89.7 };

describe("Phase 65 card anatomy", () => {
  it("hero = first money column in website order (no website hint), title = first text column", () => {
    const p = rowParts(cols);
    expect(p.main?.key).toBe("site");
    expect(p.hero?.key).toBe("revenue");
  });
  it("no money column → first other figure column; no figure at all → no hero", () => {
    expect(rowParts(cols.filter((c) => c.kind !== "money2")).hero?.key).toBe("count");
    expect(rowParts([{ key: "a", label: "A", kind: "text" }, { key: "b", label: "B", kind: "date" }]).hero).toBeUndefined();
  });
  it("one secondary line: the next filled column in website order, labelled when it is a figure", () => {
    const c = rowCard(row, cols);
    expect(c).toEqual({ title: "OFFICE", hero: "₹1,47,700.00", second: "Entries: 3" }); // Phase 76 REQ-1185: capital first letter
    expect(rowCard({ ...row, count: null }, cols).second).toBe("Net receipts: ₹1,40,500.00");
  });
  it("the website's own below (D-45 above) wins as the secondary line", () => {
    const withAbove: Column[] = [{ key: "party", label: "Party", kind: "text", above: "site" }, ...cols];
    expect(rowCard({ ...row, party: "TEST P9" }, withAbove)).toMatchObject({ title: "TEST P9", second: "OFFICE" });
  });
  it("facts: every column the row has, website labels and order, nothing dropped (REQ-964)", () => {
    const f = rowFacts(row, cols);
    expect(f.map((x) => x.label)).toEqual(["site", "entries", "revenue", "net receipts", "margin"]);
    expect(f[4].value).toBe("89.7 %");
    expect(rowFacts({ site: "X" }, cols)).toHaveLength(1);
  });
  it("tile facts keep the label, the value and the full sub line", () => {
    expect(tileFacts({ label: "Total Expense", value: 9898410.27, kind: "money2", sub: "Bills + payments + other" })).toEqual([
      { label: "Total Expense", value: "₹98,98,410.27" },
      { label: "", value: "Bills + payments + other" },
    ]);
  });
  it("the 8 website tones fold into at most 5 accents (REQ-969)", () => {
    const tones: Tone[] = ["navy", "teal", "blue", "green", "purple", "rose", "gold", "slate"];
    expect(new Set(tones.map(accentOf)).size).toBeLessThanOrEqual(5);
  });
});
