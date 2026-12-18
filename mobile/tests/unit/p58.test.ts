import { fileAsk, FORMAT } from "@/src/report/fileAsk";
import { query } from "@/src/report/useReport";

// Phase 58 (look only). 7b: the title-bar Files sheet asks the very same addresses as the footer buttons.
jest.mock("@/src/report/files", () => ({ fetchShare: jest.fn() }));
jest.mock("@/src/report/jobs", () => ({ ...jest.requireActual("@/src/report/jobs"), startFile: jest.fn() }));

describe("7b: one file address for the footer and the Files pill", () => {
  it("is the footer's own formula: /reports/{id}/files/{fmt}?{query} and its background job", () => {
    const params = { date_from: "2026-04-01", sites: "s1,s2" };
    for (const f of Object.keys(FORMAT) as (keyof typeof FORMAT)[]) {
      const tail = `?${query(params)}`;
      expect(fileAsk("audit-trail", f, params)).toEqual({ path: `/reports/audit-trail/files/${f}${tail}`, job: { report: "audit-trail", fmt: f, tail } });
    }
  });
  it("adds no '?' when no filter is set", () => {
    expect(fileAsk("register.bills", "pdf", {})).toEqual({ path: "/reports/register.bills/files/pdf", job: { report: "register.bills", fmt: "pdf", tail: "" } });
  });
});

describe("D-56: the rupee split keeps the same characters in the same order", () => {
  const RUPEE = /^([−-]?)₹(.+)$/;
  const parts = (t: string) => [t.replace(RUPEE, "$1"), "₹", t.replace(RUPEE, "$2")].join("");
  it.each(["₹1,10,97,445.93", "-₹96,15,567.77", "−₹0.00"])("%s", (t) => {
    expect(RUPEE.test(t)).toBe(true);
    expect(parts(t)).toBe(t);
  });
  it("leaves other text alone", () => {
    expect(RUPEE.test("568")).toBe(false);
    expect(RUPEE.test("Total ₹5")).toBe(false);
  });
});
