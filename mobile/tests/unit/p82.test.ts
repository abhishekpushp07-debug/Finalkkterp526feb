import { exitStep } from "@/src/android/useExitBack";
import { keepShown } from "@/src/android/backOnline";
import { mimeOf } from "@/src/android/fileOut";
import { keepWhere, takeWanted } from "@/src/deepLink";

jest.mock("expo-sharing", () => ({ shareAsync: jest.fn() }));
jest.mock("expo-router", () => ({ useFocusEffect: jest.fn() }));
jest.mock("expo-linking", () => ({ getInitialURL: jest.fn() }));
jest.mock("@/src/ui/Toast", () => ({ toast: jest.fn() }));
jest.mock("@/src/checking/online", () => ({ useOnline: () => true }));
jest.mock("expo-file-system", () => ({ Directory: class {} }));

describe("Phase 82 REQ-1300 Back on Home", () => {
  it("first press hints, a second within 2 s asks", () => {
    expect(exitStep(10_000, 0)).toBe("hint");
    expect(exitStep(11_900, 10_000)).toBe("ask");
    expect(exitStep(12_000, 10_000)).toBe("ask");
    expect(exitStep(12_001, 10_000)).toBe("hint");
  });
});

describe("Phase 82 REQ-1303 offline keeps the shown screen", () => {
  it("only a dropped network with data already shown", () => {
    expect(keepShown(true, true)).toBe(true);
    expect(keepShown(true, false)).toBe(false);
    expect(keepShown(false, true)).toBe(false);
    expect(keepShown(undefined, true)).toBe(false);
  });
});

describe("Phase 82 REQ-1305 resume reopens the same screen", () => {
  it("keeps a report (with its query) or a tab, nothing else", () => {
    keepWhere("/report/tax-summary");
    expect(takeWanted()).toBe("/report/tax-summary");
    expect(takeWanted()).toBeNull();
    keepWhere("/checking");
    expect(takeWanted()).toBe("/checking");
    keepWhere("/create/bill");
    expect(takeWanted()).toBeNull();
  });
});

describe("Phase 82 REQ-1309 file type from the website's name", () => {
  it.each([
    ["Bills Register.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"],
    ["Tax Summary.PDF", "application/pdf"],
    ["rows.csv", "text/csv"],
    ["report", "application/octet-stream"],
  ])("%s → %s", (n, m) => expect(mimeOf(n)).toBe(m));
});
