/** Phase 86 Q-1381: the decision request is exactly the pre-86 contract (path, method, body, Idempotency-Key, retries). */
const mockCalls: unknown[][] = [];
jest.mock("@/src/door", () => ({
  call: async (...args: unknown[]) => {
    mockCalls.push(args);
    return { kind: "ok", data: { ok: true, message: "Checked" } };
  },
}));

import { decide, freshKey } from "@/src/checking/decide";

describe("Phase 86 decision contract (unchanged)", () => {
  beforeEach(() => (mockCalls.length = 0));

  it("checked: POST /checking/<module>/<id>, { status, confirmed: true }, the given key, 3 tries, 25 s", async () => {
    await decide("bills", "B1", "checked", "ignored", "K-1");
    expect(mockCalls).toEqual([["/checking/bills/B1", { status: "checked", confirmed: true }, undefined, 3, { headers: { "Idempotency-Key": "K-1" }, timeout: 25_000, method: undefined }]]);
  });

  it("flagged / rejected: { status, reason } with the person's words as typed", async () => {
    await decide("payments", "P9", "flagged", "rate dekhna", "K-2");
    await decide("challans", "C3", "rejected", "galat site", "K-3");
    expect(mockCalls.map((c) => [c[0], c[1], (c[4] as { headers: object }).headers])).toEqual([
      ["/checking/payments/P9", { status: "flagged", reason: "rate dekhna" }, { "Idempotency-Key": "K-2" }],
      ["/checking/challans/C3", { status: "rejected", reason: "galat site" }, { "Idempotency-Key": "K-3" }],
    ]);
  });

  it("a fresh key per decision (never reused between two decisions)", () => {
    const a = freshKey();
    const b = freshKey();
    expect(a).not.toBe(b);
    expect(a.length).toBeGreaterThanOrEqual(16);
  });
});
