// Phase 67: tables & long lists (src/report/grid.ts, src/report/pin.ts): layout facts only, every figure the website's.
import { cardHeads, gridCell, groupOf, isFigure, linesOf, slotted, wide, widthOf } from "@/src/report/grid";
import { makePin } from "@/src/report/pin";
import type { Column, TableBlock } from "@/src/report/types";

const cols: Column[] = [
  { key: "date", label: "Date", kind: "date" },
  { key: "party", label: "Party", kind: "text" },
  { key: "credit", label: "Money in", kind: "money2" },
  { key: "debit", label: "Money out", kind: "money2" },
  { key: "balance", label: "Balance", kind: "money2" },
];
const rows = [
  { date: "2026-11-06", party: "A", credit: 0, debit: 500, balance: -295060 },
  { date: "2026-11-07", party: "B", credit: 1000, debit: 0, balance: -294060, _open: { report: "ledger", params: { party: "b" } } },
];
const table: TableBlock = { type: "table", title: "Bank book (2270)", columns: cols, rows, total: { credit: 1000, debit: 500, date: "Total" }, page: { offset: 0, limit: 100, total: 2270, more: true } };

describe("Phase 67 tables", () => {
  it("REQ-1008: N of M lines = lines sent of the website total; none without a website total", () => {
    expect(linesOf(table)).toBe("2 of 2,270 lines");
    expect(linesOf({ ...table, page: undefined })).toBeNull();
  });
  it("REQ-1005: the Table view toggle only when the card cannot show every column", () => {
    expect(wide(table)).toBe(true);
    expect(wide({ ...table, columns: cols.slice(0, 3) })).toBe(false);
  });
  it("REQ-1002: the pinned group is the website date of the top line", () => {
    expect(groupOf(table, rows[0])).toBe("06 Nov 2026");
    expect(groupOf(table, null)).toBeNull();
    expect(groupOf({ ...table, columns: cols.slice(1) }, rows[0])).toBeNull();
  });
  it("REQ-1001: card column names are the title column and the hero column", () => {
    expect(cardHeads(table)).toEqual({ left: "Party", right: "Money in" });
  });
  it("REQ-1000: a table with any website open keeps the chevron room on every line", () => {
    expect(slotted(table)).toBe(true);
    expect(slotted({ ...table, rows: [rows[0]] })).toBe(false);
  });
  it("Table view cells: the website value formatted; blank when the website did not send the field (no app total)", () => {
    expect(gridCell(table.total!, cols[2])).toBe("₹1,000.00");
    expect(gridCell(table.total!, cols[1])).toBe("");
    expect(gridCell(rows[0], cols[4])).toBe("-₹2,95,060.00");
  });
  it("figures are right-aligned columns with fixed widths by kind", () => {
    expect(isFigure(cols[2])).toBe(true);
    expect(isFigure(cols[1])).toBe(false);
    expect(widthOf(cols[2])).toBeGreaterThan(widthOf({ key: "n", label: "n", kind: "count" }));
  });
  it("the sticky pin tells listeners only when the table or the top line changes", () => {
    const pin = makePin();
    let n = 0;
    const off = pin.subscribe(() => n++);
    pin.set({ table, tb: "b-0", row: rows[0] });
    pin.set({ table, tb: "b-0", row: rows[0] });
    pin.set({ table, tb: "b-0", row: rows[1] });
    off();
    pin.set(null);
    expect(n).toBe(2);
    expect(pin.get()).toBeNull();
  });
});
