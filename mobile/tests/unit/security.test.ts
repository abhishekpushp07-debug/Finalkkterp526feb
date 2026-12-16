/// <reference types="jest" />
/* eslint-disable import/first -- jest.mock() has to sit above the imports it replaces */
// Phase 34 fixes: F-34-1 (no internet check to a third-party host) and F-34-2 (export file names stay names).
jest.mock("@react-native-community/netinfo", () => ({ __esModule: true, default: { configure: jest.fn() }, useNetInfo: () => ({ isConnected: true }) }));
jest.mock("expo-file-system", () => ({ Directory: jest.fn(), File: jest.fn(), Paths: { cache: "cache" } }));
jest.mock("expo-sharing", () => ({ shareAsync: jest.fn() }));
jest.mock("@/src/door", () => ({ call: jest.fn() }));

import "@/src/checking/online";
import { fileName, safeName } from "@/src/report/files";

describe("Phase 34", () => {
  test("F-34-1: NetInfo's own internet check is off (it would call clients3.google.com on iPhone)", () => {
    const configure = jest.requireMock("@react-native-community/netinfo").default.configure as jest.Mock;
    expect(configure).toHaveBeenCalledTimes(1);
    const c = configure.mock.calls[0][0] as { reachabilityShouldRun: () => boolean };
    expect(c.reachabilityShouldRun()).toBe(false);
  });

  test("F-34-2: a website file name never leaves the exports folder", () => {
    expect(safeName("Bank Book 2026.pdf")).toBe("Bank Book 2026.pdf");
    expect(safeName("../../files/x.pdf")).toBe("x.pdf");
    expect(safeName("..\\..\\x.xlsx")).toBe("x.xlsx");
    expect(safeName("..")).toBe("report");
    expect(safeName("a/")).toBe("report");
    expect(safeName("")).toBe("report");
  });

  test("F-34-2: the name still comes from Content-Disposition as before", () => {
    const res = (h: string) => ({ headers: { get: () => h } }) as unknown as Response;
    expect(fileName(res('attachment; filename="Ledger.pdf"'))).toBe("Ledger.pdf");
    expect(fileName(res("attachment; filename*=UTF-8''%E0%A4%A7.pdf"))).toBe("%E0%A4%A7.pdf");
    expect(safeName(decodeURIComponent(fileName(res('attachment; filename="..%2F..%2Fx.pdf"'))))).toBe("x.pdf");
  });
});
