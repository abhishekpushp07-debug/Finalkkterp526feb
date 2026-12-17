import { nayeOf } from "@/src/content";
import type { Catalog } from "@/src/pipeline";

// Phase 57 (guide 5.5.0). Fixture catalogs below are labelled `fixture` and live in tests only.
jest.mock("@/src/report/files", () => ({ fetchShare: jest.fn() }));
jest.mock("@/src/report/jobs", () => ({ ...jest.requireActual("@/src/report/jobs"), startFile: jest.fn() }));

const report = (id: string) => ({ id, name: id, group: "g", level_of: null, available: true, filters: [], dikhao: [] });
const fixture = (box: boolean): Catalog =>
  ({
    fixture: true,
    groups: [{ key: "g", name: "G", reports: ["a", "b", "c"].map(report) }],
    home: [],
    more: [],
    naye: {
      name: "Naye reports",
      story: null,
      groups: [
        { key: "one", name: "One", reports: [{ report: "a", name: "A" }], ...(box ? { box: "Naye reports" } : {}) },
        { key: "aur-party", name: "Party aur paisa", reports: [{ report: "b", name: "B" }], ...(box ? { box: "Aur kaam ki reports" } : {}) },
        { key: "aur-stock", name: "Stock", reports: [{ report: "c", name: "C" }], ...(box ? { box: "Aur kaam ki reports" } : {}) },
      ],
    },
  }) as unknown as Catalog;

describe("D-57a: naye groups carry the website's `box`", () => {
  it("passes box through, null when the website sends none (today's catalog draws as before)", () => {
    expect(nayeOf(fixture(true))?.groups.map((g) => g.box)).toEqual(["Naye reports", "Aur kaam ki reports", "Aur kaam ki reports"]);
    expect(nayeOf(fixture(false))?.groups.map((g) => g.box)).toEqual([null, null, null]);
  });
});

describe("D-57b: a direct file 409 shows the website's line (no background job)", () => {
  it("409 → the line, startFile never called; 413 still goes the background route", async () => {
    const files = jest.requireMock("@/src/report/files") as { fetchShare: jest.Mock };
    const jobs = jest.requireMock("@/src/report/jobs") as { startFile: jest.Mock };
    const { runFile, useRun } = jest.requireActual("@/src/report/fileRuns") as typeof import("@/src/report/fileRuns");
    void useRun;
    const line = "Is export me 10,000 se zyada entries hain. Tareekh ya site chhoti karke dobara Excel / PDF banaiye.";
    files.fetchShare.mockResolvedValueOnce({ line, status: 409 });
    await runFile("/reports/audit-trail/files/excel", { report: "audit-trail", fmt: "excel", tail: "" });
    expect(jobs.startFile).not.toHaveBeenCalled();
    files.fetchShare.mockResolvedValueOnce({ line: "big", status: 413 });
    jobs.startFile.mockResolvedValueOnce({ kind: "line", line: "x" });
    await runFile("/reports/register.bills/files/excel", { report: "register.bills", fmt: "excel", tail: "" });
    expect(jobs.startFile).toHaveBeenCalledWith("register.bills", "excel", "");
  });
});
