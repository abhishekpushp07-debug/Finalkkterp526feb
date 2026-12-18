// Phase 63: the Create engine's pure rules (01-PIPELINE.md §11, 07-CREATE.md), on the recorded live forms.
import { type CForm, fillFrom, filled, listExtra, optionQuery, shownIf, startValues, typedOk, valuesOf } from "@/src/create/model";

// the recorded live answers (test-side fixture)
const rec = require("../../scripts/p63/recorded.json");
const form = (t: string): CForm => rec[`ST7301/owner /create/${t}`].body;
const F = (t: string, k: string) => form(t).fields.find((f) => f.key === k)!;

describe("when (REQ-904)", () => {
  it("in / not_in / a list of rules", () => {
    expect(shownIf(F("payment", "source_loan_id"), { party_type: "lender" })).toBe(true);
    expect(shownIf(F("payment", "source_loan_id"), { party_type: "supplier" })).toBe(false);
    expect(shownIf(F("payment", "payment_purpose"), { party_type: "staff" })).toBe(false);
    expect(shownIf(F("payment", "payment_purpose"), {})).toBe(true);
    const refs = F("payment", "bill_references");
    expect(shownIf(refs, { party_type: "supplier", payment_kind: "payment" })).toBe(true);
    expect(shownIf(refs, { party_type: "supplier", payment_kind: "tds_only" })).toBe(false);
    expect(shownIf(F("bill", "retention_amount"), { party_type: "labour_contractor" })).toBe(true);
    expect(shownIf(F("bill", "retention_amount"), { party_type: "staff" })).toBe(false);
  });
});

describe("values sent (REQ-905, REQ-907, REQ-921)", () => {
  it("defaults: 'today' stays empty, others filled", () => {
    const v = startValues(form("payment").fields);
    expect(v.payment_date).toBeUndefined();
    expect(v.payment_purpose).toBe("payment");
    expect(v.loan_allocation_interest).toBe(0);
  });
  it("hidden boxes are not sent; money goes exactly as typed", () => {
    const out = valuesOf(form("payment").fields, { payment_kind: "payment", amount: "1.50", party_part: "9", party_type: "supplier", loan_allocation_interest: 0, remarks: "" });
    expect(out).toEqual({ payment_kind: "payment", amount: 1.5, party_type: "supplier" });
    expect(valuesOf(form("daily-kharch").fields, { amount: "10" })).toEqual({ amount: 10 });
  });
  it("lines go as a list of {column: value}", () => {
    const out = valuesOf(form("bill").fields, { line_items: [{ item_id: "i", unit: "Nos", quantity: "2", rate: "3.25", tax_percent: 0, description: "" }] });
    expect(out.line_items).toEqual([{ item_id: "i", unit: "Nos", quantity: 2, rate: 3.25, tax_percent: 0 }]);
  });
  it("money takes only a number with up to 2 decimals", () => {
    const m = F("daily-kharch", "amount");
    expect(["", "1", "10.5", "10.25", "1,000"].every((t) => typedOk(m, t))).toBe(true);
    expect(["1.234", "abc", "1.2.3", "-1"].some((t) => typedOk(m, t))).toBe(false);
  });
});

describe("07-CREATE fill rules only (REQ-922)", () => {
  it("bill_type / payment_type → party_type; slip → Staff Salary + its balance; item → unit", () => {
    expect(fillFrom("bill", "bill_type", { id: "labour_bill", name: "Labour Bill", party_type: "labour_contractor" })).toEqual({ party_type: "labour_contractor", party_id: null });
    expect(fillFrom("payment", "payment_type", { id: "supplier", name: "Supplier Payment", party_type: "supplier" })).toEqual({ party_type: "supplier", party_id: null });
    expect(fillFrom("payment", "source_salary_slip_id", { id: "s", name: "Slip", balance: 1200.5 })).toEqual({ payment_type: "staff_salary", amount: "1200.5" });
    expect(fillFrom("bill", "item_id", { id: "i", name: "Cement", unit: "Bag" })).toEqual({ unit: "Bag" });
    expect(fillFrom("daily-kharch", "wallet_id", { id: "w", name: "Wallet", party_type: "staff" })).toEqual({});
  });
  it("options rest on party / site; parties filter by party type", () => {
    expect(optionQuery({ party_id: "p1", site_id: "s1", amount: 3 })).toBe("?party_id=p1&site_id=s1");
    expect(optionQuery({})).toBe("");
    expect(listExtra(F("payment", "party_id"), { party_type: "supplier" })).toBe("type=supplier");
    expect(listExtra(F("payment", "site_id"), { party_type: "supplier" })).toBe("");
  });
  it("'Form chhod dein?' only when something was typed", () => {
    const f = form("payment").fields;
    expect(filled(f, startValues(f))).toBe(false);
    expect(filled(f, { ...startValues(f), remarks: "x" })).toBe(true);
  });
});
