// Phase 69: report page structure (clear.ts, Hisse headingsOf, shape.ts). Nothing here makes a figure.
import { clearedParams } from "@/src/report/clear";
import { rememberShape, shapeOf, answerTime } from "@/src/report/shape";
import type { Filter, ReportAnswer } from "@/src/report/types";

const f = (key: string, more: Partial<Filter> = {}) => ({ key, label: key, kind: "choice", list: null, about: null, choices: null, default: null, hidden: false, required: false, ...more }) as unknown as Filter;
const filters = [f("sites"), f("checked"), f("bank", { required: true }), f("party"), f("site")];

describe("Phase 69 chip × (REQ-1040)", () => {
  it("clears a filter the person set: the key leaves the params", () => {
    expect(clearedParams(filters, { checked: "unchecked", sites: "a" }, [], "checked")).toEqual({ sites: "a" });
  });
  it("no × on a filter that is not set, required, or unknown", () => {
    expect(clearedParams(filters, { sites: "" }, [], "sites")).toBeNull();
    expect(clearedParams(filters, { bank: "b1" }, [], "bank")).toBeNull();
    expect(clearedParams(filters, { x: "1" }, [], "x")).toBeNull();
  });
  it("never the last set filter of an `either` group (the report would stop being askable)", () => {
    expect(clearedParams(filters, { party: "p" }, ["party", "site"], "party")).toBeNull();
    expect(clearedParams(filters, { party: "p", site: "s" }, ["party", "site"], "party")).toEqual({ site: "s" });
  });
});

describe("Phase 69 skeleton shape and answer time (REQ-1044, REQ-1046)", () => {
  const answer = { blocks: [{ type: "headline" }, { type: "tiles", items: [1, 2, 3, 4, 5] }, { type: "table" }, { type: "bullets" }] } as unknown as ReportAnswer;
  it("the next skeleton takes the report's last shape, in website order", () => {
    expect(shapeOf("r1")).toBeUndefined();
    rememberShape("r1", answer);
    expect(shapeOf("r1")).toEqual([{ k: "headline" }, { k: "tiles", n: 3 }, { k: "table" }]);
  });
  it("'Abhi ka' only from a website time; none sent → nothing", () => {
    expect(answerTime(answer)).toBeNull();
    expect(answerTime({ ...answer, as_of: "2026-12-18T10:00:00+05:30" } as ReportAnswer)).toBe("2026-12-18T10:00:00+05:30");
  });
});
