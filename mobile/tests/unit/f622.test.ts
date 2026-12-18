// F-62-2: the report link kept across sign-in.
/* eslint-disable import/first -- jest.mock() has to sit above the imports it replaces */
const mockUrl = { v: null as string | null };
jest.mock("expo-linking", () => ({ getInitialURL: async () => mockUrl.v }));

import { keepOpenedWith, reportPath, takeWanted } from "@/src/deepLink";

describe("reportPath", () => {
  it("keeps only /report/<id> with its query", () => {
    expect(reportPath("https://x.preview.emergentagent.com/report/full.projects.overview")).toBe("/report/full.projects.overview");
    expect(reportPath("https://x/report/cash-day-book?p=%7B%7D#top")).toBe("/report/cash-day-book?p=%7B%7D");
    expect(reportPath("dharm://report/current-status")).toBeNull(); // host form: no /report path
    expect(reportPath("dharm:///report/current-status")).toBe("/report/current-status");
    expect(reportPath("https://x/home")).toBeNull();
    expect(reportPath("https://x/")).toBeNull();
    expect(reportPath(null)).toBeNull();
  });
});

describe("kept once", () => {
  it("the link the app opened with is given once", async () => {
    mockUrl.v = "https://x/report/full.projects.overview";
    await keepOpenedWith();
    expect(takeWanted()).toBe("/report/full.projects.overview");
    expect(takeWanted()).toBeNull();
    mockUrl.v = "https://x/";
    await keepOpenedWith();
    expect(takeWanted()).toBeNull();
  });
});
