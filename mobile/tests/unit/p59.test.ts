// Phase 59 (motion only): the motion tokens stay inside D-63, and a double tap opens one screen.
import { useOpenOnce } from "@/src/openOnce";
import { LITE, motion } from "@/src/theme";

const mockPush = jest.fn();
jest.mock("@react-native-async-storage/async-storage", () => ({ __esModule: true, default: { getItem: jest.fn(async () => null), setItem: jest.fn(), removeItem: jest.fn() } }));
jest.mock("expo-router", () => ({ useRouter: () => ({ push: mockPush }) }));


describe("D-63 motion tokens", () => {
  it("spring A 18 / 220, spring B 22 / 180, fades 180 ms, nothing past 280 ms", () => {
    expect(motion.spring).toEqual({ damping: 18, stiffness: 220 });
    expect(motion.sheet).toEqual({ damping: 22, stiffness: 180 });
    expect(motion.fade).toBe(180);
    expect(motion.press).toBe(0.98);
    expect(motion.stagger).toBe(20);
    for (const d of [motion.fast, motion.base, motion.slow, motion.fade]) expect(d).toBeLessThanOrEqual(motion.max);
    expect(motion.max).toBe(280);
  });
  it("the low-end flag is off off Android (jest runs as iOS)", () => {
    expect(LITE).toBe(false);
  });
});

describe("pocket 18: a double tap opens one screen", () => {
  it("drops a second push of the same address within 500 ms, lets another address through", () => {
    const open = useOpenOnce();
    open("/report/register.payments");
    open("/report/register.payments");
    open("/story/wallet");
    expect(mockPush.mock.calls.map((c) => c[0])).toEqual(["/report/register.payments", "/story/wallet"]);
  });
});
