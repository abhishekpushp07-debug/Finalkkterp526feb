// Phase 68: website-% bars only on website percents (src/report/Bar.tsx), the report's explanation row (src/report/Explain.tsx)
// and the line note in the facts sheet (src/report/anatomy.ts). The app makes no figure of its own.
import { pctOf } from "@/src/report/pct";
import { rowFacts } from "@/src/report/anatomy";
import { explainTexts, leadNotes } from "@/src/report/lead";
import type { Block, ReportAnswer } from "@/src/report/types";

describe("Phase 68 percent bars (REQ-1025/1026/1028)", () => {
  it("kind pct: the website number as sent, negative and over 100 included", () => {
    expect(pctOf("pct", "Net Margin %", -976.97)).toBe(-976.97);
    expect(pctOf("pct", "Bills as % of Net Receipt", 811.9)).toBe(811.9);
    expect(pctOf("pct", "Achieved till now", 0)).toBe(0);
  });
  it("a text value under a label ending in % only when it reads as a percent", () => {
    expect(pctOf("text", "Checked %", "4.55%")).toBe(4.55);
    expect(pctOf("text", "Utilisation %", "Not recorded")).toBeNull();
    expect(pctOf("text", "Checked", "4.55%")).toBeNull();
  });
  it("never on other figures: a count under a % label, money, null", () => {
    expect(pctOf("count", "Biggest 5%", 146)).toBeNull();
    expect(pctOf("money2", "Margin %", 1200)).toBeNull();
    expect(pctOf("pct", "Gap %", null)).toBeNull();
  });
});

const note = (text: string): Block => ({ type: "note", text });
const tiles: Block = { type: "tiles", items: [{ label: "Paid", value: 1, kind: "count" }] };

describe("Phase 68 explanation row (REQ-1021)", () => {
  it("the notes before the first figure go behind the row; later notes stay in place", () => {
    expect([...leadNotes([note("a"), { type: "heading", text: "H" }, note("b"), tiles, note("c")])]).toEqual([0, 2]);
  });
  it("a report without any figure keeps its notes in place", () => {
    expect(leadNotes([note("a"), { type: "bullets", items: ["x"] }]).size).toBe(0);
  });
  it("the words: the about line, then those notes, in website order; an ISO-range-only tagline is left out", () => {
    const a = { tagline: "Har payslip ka hisaab", blocks: [note("Formula: Net = Gross − Deductions"), tiles] } as ReportAnswer;
    expect(explainTexts(a)).toEqual(["Har payslip ka hisaab", "Formula: Net = Gross − Deductions"]);
    expect(explainTexts({ ...a, tagline: "2026-04-01 → 2026-12-17" })).toEqual(["Formula: Net = Gross − Deductions"]);
  });
});

describe("Phase 68 line note (Q-1023)", () => {
  it("a row's website `_note` is a facts-sheet line after its fields", () => {
    const facts = rowFacts({ party: "A", _note: "Reverse hui entry" }, [{ key: "party", label: "Party", kind: "text" }]);
    expect(facts.map((f) => [f.label, f.value])).toEqual([["Party", "A"], ["", "Reverse hui entry"]]);
  });
});
