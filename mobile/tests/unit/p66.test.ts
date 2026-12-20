// Phase 66: every website `open` kind (src/report/route.ts) and the facts-sheet extras (src/report/anatomy.ts).
import { rowFacts, tileFacts } from "@/src/report/anatomy";
import { NOT_ON_PHONE, openCount, opensHere, targetOf } from "@/src/report/route";
import type { Block, Column } from "@/src/report/types";

const listed = (id: string) => ["current-status.entries", "wallet-ledger", "bank-book", "ledger"].includes(id);

describe("Phase 66 open kinds (Q-982)", () => {
  it("report + params: carried exactly as the website sent them, nothing added (D-31)", () => {
    const params = { field: "bill_value", date_from: "2026-04-01", date_to: "2026-11-30", site: "s1" };
    expect(targetOf({ report: "current-status.entries", params, title: "Bill Value" }, listed)).toEqual({ kind: "report", report: "current-status.entries", params, title: "Bill Value" });
  });
  it("ledger views are reports with params (wallet / bank / party ledger)", () => {
    for (const report of ["wallet-ledger", "bank-book", "ledger"]) expect(targetOf({ report, params: { party: "p1" } }, listed)).toMatchObject({ kind: "report", report, params: { party: "p1" } });
  });
  it("a report this catalog does not list is unknown (no error screen, no invented link)", () => {
    expect(targetOf({ report: "not.listed", params: {} }, listed)).toEqual({ kind: "unknown" });
  });
  it("entry: the entry screen at the website's own path", () => {
    expect(targetOf({ entry: { module: "bills", id: "b1" }, path: "/entries/bills/b1", title: "BILL00502/2026-27" }, listed)).toEqual({ kind: "entry", path: "/entries/bills/b1", title: "BILL00502/2026-27" });
  });
  it("checking entry: `checking` ref or a /checking/ path opens that entry read-only", () => {
    expect(targetOf({ checking: { module: "expenses", id: "e1" } }, listed)).toEqual({ kind: "checking", path: "/entries/expenses/e1", title: undefined });
    expect(targetOf({ entry: { module: "expenses", id: "e1" }, path: "/checking/expenses/e1" }, listed)).toMatchObject({ kind: "checking", path: "/entries/expenses/e1" });
  });
  it("master row: that master", () => {
    expect(targetOf({ master: { key: "unit", id: "u1" }, title: "Bag" }, listed)).toEqual({ kind: "master", key: "unit", id: "u1", title: "Bag" });
  });
  it("a website page path only, a new kind, or nothing: unknown → the phone says so", () => {
    for (const o of [{ path: "/bills/b1" }, { ledger: { party: "p1" } }, null, "x", { entry: { module: "bills" }, path: "/entries/bills/" }]) expect(targetOf(o, listed).kind).toBe("unknown");
    expect(NOT_ON_PHONE).toBe("Yeh rasta abhi phone par nahi hai");
    expect(opensHere({ path: "/bills/b1" }, listed)).toBe(false);
    expect(opensHere({ entry: { module: "bills", id: "b1" }, path: "/entries/bills/b1" }, listed)).toBe(true);
  });
});

describe("Phase 66 header count and facts sheet", () => {
  it("counts the cards that open here (tiles, a whole block, rows); locked and unknown do not count", () => {
    const blocks: Block[] = [
      { type: "tiles", items: [{ label: "a", value: 1, open: { report: "ledger", params: {} } }, { label: "b", value: 2, open: { report: "ledger", params: {} }, lock: true }, { label: "c", value: 3, open: { report: "nope", params: {} } }] },
      { type: "tiles", open: { report: "wallet-ledger", params: {} }, items: [{ label: "d", value: 4 }, { label: "e", value: 5 }] },
      { type: "table", columns: [{ key: "x", label: "x", kind: "text" }], rows: [{ x: "1", _open: { entry: { module: "bills", id: "1" }, path: "/entries/bills/1" } }, { x: "2", _open: null }] },
    ] as Block[];
    expect(openCount({ blocks }, listed)).toBe(3);
    expect(openCount({ blocks: [] }, listed)).toBe(0);
  });
  it("ids (an _id(s) key or a uuid value) go under Technical; the row's open is the first, tappable line", () => {
    const cols: Column[] = [
      { key: "staff", label: "staff", kind: "text" },
      { key: "salary_due", label: "salary due", kind: "money2" },
      { key: "source_ids", label: "source ids", kind: "text" },
    ];
    const open = { report: "ledger", params: { party: "p" }, title: "Ledger" };
    const f = rowFacts({ staff: "TEST A1", salary_due: 30000, source_ids: "['7f34bef2-89ee-4694-a875-ddcc03dbd5ee']", _open: open }, cols);
    expect(f[0]).toEqual({ label: "Aage", value: "Ledger", open });
    expect(f.filter((x) => x.tech).map((x) => x.label)).toEqual(["source ids"]);
    expect(f.filter((x) => !x.tech && !x.open).map((x) => x.value)).toEqual(["TEST A1", "₹30,000.00"]);
  });
  it("a locked tile's open is not offered", () => {
    expect(tileFacts({ label: "L", value: 1, kind: "count", lock: true, open: { report: "ledger", params: {} } })[0].open).toBeUndefined();
  });
});
