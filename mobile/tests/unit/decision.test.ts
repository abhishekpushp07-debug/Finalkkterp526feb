/// <reference types="jest" />
/* eslint-disable import/first -- jest.mock() has to sit above the imports it replaces */
// Pockets 14-15: the decision sheet's logic. No renderer is installed (and none is added for one hook), so
// React's useState/useRef are replaced by a tiny slot store: each `useHarness()` re-runs the hook like React would.
const mockSlots: unknown[] = [];
let mockCursor = 0;
jest.mock("react", () => ({
  useState: (init: unknown) => {
    const i = mockCursor++;
    if (!(i in mockSlots)) mockSlots[i] = init;
    return [mockSlots[i], (v: unknown) => { mockSlots[i] = v; }];
  },
  useRef: (init: unknown) => {
    const i = mockCursor++;
    if (!(i in mockSlots)) mockSlots[i] = { current: init };
    return mockSlots[i];
  },
}));

const mockSendChange = jest.fn();
let mockKeyNo = 0;
jest.mock("@/src/save", () => ({
  sendChange: (...a: unknown[]) => mockSendChange(...a),
  freshKey: () => `key-${++mockKeyNo}`,
}));

import { decide } from "@/src/checking/decide";
import { useDecision } from "@/src/checking/useDecision";

const onDone = jest.fn();
const onWait = jest.fn();
// eslint-disable-next-line react-hooks/globals -- the test slot store is reset between "renders"; test-only, not app code
const useHarness = () => { mockCursor = 0; return useDecision("bills", "B1", onDone, onWait); };
const flush = () => new Promise((r) => setTimeout(r, 0));

beforeEach(() => { mockSlots.length = 0; mockKeyNo = 0; mockSendChange.mockReset(); onDone.mockReset(); onWait.mockReset(); });

describe("decide body (REQ-214)", () => {
  test("checked sends confirmed:true; others send the reason; the key is passed through", async () => {
    mockSendChange.mockResolvedValue({ kind: "ok", data: { ok: true, message: "m" } });
    await decide("bills", "B1", "checked", "ignored", "K");
    await decide("bills", "B1", "rejected", "galat rate", "K2");
    expect(mockSendChange.mock.calls).toEqual([
      ["/checking/bills/B1", { status: "checked", confirmed: true }, "K"],
      ["/checking/bills/B1", { status: "rejected", reason: "galat rate" }, "K2"],
    ]);
  });
});

describe("useDecision", () => {
  test("ok answer calls onDone with the website's message", async () => {
    mockSendChange.mockResolvedValue({ kind: "ok", data: { ok: true, message: "Checked" } });
    useHarness().send("checked");
    await flush();
    expect(onDone).toHaveBeenCalledWith("Checked");
    expect(useHarness().pending).toBe(false);
  });

  test("a dropped answer keeps the same Idempotency-Key for Retry; a second tap while busy is ignored", async () => {
    mockSendChange.mockResolvedValueOnce({ kind: "line", line: "No connection", dropped: true });
    const h = useHarness();
    h.send("rejected", "r");
    h.send("rejected", "r");
    await flush();
    const after = useHarness();
    expect(mockSendChange).toHaveBeenCalledTimes(1);
    expect(after.errors).toEqual(["No connection"]);
    expect(after.pending).toBe(true);
    mockSendChange.mockResolvedValueOnce({ kind: "ok", data: { ok: true, message: "Rejected" } });
    after.retry();
    await flush();
    expect(mockSendChange.mock.calls[1][2]).toBe(mockSendChange.mock.calls[0][2]);
    expect(onDone).toHaveBeenCalledWith("Rejected");
  });

  test("ok:false shows the errors list, missing list never breaks, wait passes remaining_seconds", async () => {
    mockSendChange.mockResolvedValueOnce({ kind: "ok", data: { ok: false, errors: ["Review clock running"], wait: true, remaining_seconds: 42 } });
    useHarness().send("checked");
    await flush();
    expect(useHarness().errors).toEqual(["Review clock running"]);
    expect(onWait).toHaveBeenCalledWith(42);
    mockSendChange.mockResolvedValueOnce({ kind: "ok", data: { ok: false } });
    useHarness().send("checked");
    await flush();
    expect(useHarness().errors).toEqual([]);
  });

  test("quiet answers show the retry-later line; gone answers do nothing", async () => {
    mockSendChange.mockResolvedValueOnce({ kind: "quiet" });
    useHarness().send("checked");
    await flush();
    expect(useHarness().errors).toEqual(["Thodi der me dobara"]);
    mockSendChange.mockResolvedValueOnce({ kind: "gone" });
    useHarness().send("checked");
    await flush();
    expect(onDone).not.toHaveBeenCalled();
    expect(useHarness().sending).toBe(false);
  });
});
