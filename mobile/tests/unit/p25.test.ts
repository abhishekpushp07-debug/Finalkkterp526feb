import { grow, stuck } from "@/src/report/useReport";
import type { ReportAnswer, TableBlock } from "@/src/report/types";

// Phase 25 F-25-1: register.salary's second table has a page without `table`; `?offset=100` answers offset 0 again.
const table = (title: string, offset: number, n: number, key?: string): TableBlock =>
  ({
    type: "table",
    title,
    columns: [{ key: "a", label: "A", kind: "text" }],
    rows: Array.from({ length: n }, (_, i) => ({ a: `${title}-${offset + i}` })),
    page: { offset, limit: 100, total: 352, more: offset + n < 352, search: "", ...(key ? { table: key } : {}) },
  }) as unknown as TableBlock;
const answer = (...blocks: TableBlock[]) => ({ blocks }) as unknown as ReportAnswer;

describe("F-25-1: a page that does not move forward", () => {
  const first = answer(table("slips", 0, 100, "salary_slips"), table("pay", 0, 100));
  it("is not appended (no repeated rows)", () => {
    expect(grow(first, answer(table("slips", 0, 100, "salary_slips"), table("pay", 0, 100)), 1)).toBeNull();
  });
  it("stops the table with a plain line", () => {
    const { answer: a, line } = stuck(first, 1);
    expect((a.blocks[1] as TableBlock).page?.more).toBe(false);
    expect((a.blocks[1] as TableBlock).rows).toHaveLength(100);
    expect(line).toBe("Website ne aage ki rows nahi bheji: 100 of 352 dikh rahi hain.");
  });
  it("a real next page still grows", () => {
    const g = grow(first, answer(table("slips", 0, 100, "salary_slips"), table("pay", 100, 100)), 1);
    expect((g?.blocks[1] as TableBlock).rows).toHaveLength(200);
    const t = grow(first, answer(table("slips", 100, 100, "salary_slips")), 0);
    expect((t?.blocks[0] as TableBlock).rows[100]).toEqual({ a: "slips-100" });
  });
});

// F-25-2: the file run is held outside the button, so a footer redrawn by the list mid-run still shares the file.
jest.mock("@/src/report/files", () => ({ fetchShare: jest.fn() }));
jest.mock("@/src/door", () => ({
  call: jest.fn(async (path: string) => ({ kind: "ok", data: { job: { id: "j1", status: path === "/jobs/j1" ? "done" : "running" } } })),
}));
jest.mock("@/src/report/jobs", () => {
  const real = jest.requireActual("@/src/report/jobs");
  return { ...real, startFile: jest.fn() };
});

describe("F-25-2: a big file outlives its button", () => {
  it("413 → job → done → /jobs/{id}/file shared; the run is readable by any (new) button", async () => {
    const files = jest.requireMock("@/src/report/files") as { fetchShare: jest.Mock };
    const jobs = jest.requireMock("@/src/report/jobs") as { startFile: jest.Mock };
    const { runFile } = jest.requireActual("@/src/report/fileRuns") as typeof import("@/src/report/fileRuns");
    files.fetchShare.mockResolvedValueOnce({ line: "too big", status: 413 }).mockResolvedValueOnce(null);
    jobs.startFile.mockResolvedValue({ kind: "ok", data: { job: { id: "j1", status: "done" } } });
    await runFile("/reports/register.payments/files/pdf", { report: "register.payments", fmt: "pdf", tail: "" });
    expect(jobs.startFile).toHaveBeenCalledWith("register.payments", "pdf", "");
    expect(files.fetchShare.mock.calls.map((c) => c[0])).toEqual(["/reports/register.payments/files/pdf", "/jobs/j1/file"]);
    const door = jest.requireMock("@/src/door") as { call: jest.Mock };
    expect(door.call.mock.calls.map((c) => c[0])).toContain("/jobs/j1");
  });
});
