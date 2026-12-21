/** Phase 85: help cards (coverage, 10–14, ContractPe without Darshan), "Naya kya hai" (5–7 lines, once per version). */
const mockStore = new Map<string, string>();
jest.mock("@/src/utils/storage", () => ({
  storage: {
    getItem: async (k: string, d: unknown) => (mockStore.has(k) ? JSON.parse(mockStore.get(k) as string) : d),
    setItem: async (k: string, v: unknown) => void mockStore.set(k, JSON.stringify(v)),
  },
}));
jest.mock("expo-constants", () => ({ expoConfig: { version: "1.0.0" } }));

const load = (darshan: boolean) => {
  jest.resetModules();
  jest.doMock("@/src/brand", () => ({ BRAND: { darshan } }));
  jest.doMock("@/src/icons", () => new Proxy({}, { get: () => () => null }));
  return require("@/src/help/cards") as typeof import("@/src/help/cards");
};

describe("Phase 85 help", () => {
  it("Dharm: 14 cards, every owner power covered, Darshan card present", () => {
    const { HELP, MUST } = load(true);
    expect(HELP.length).toBeGreaterThanOrEqual(10);
    expect(HELP.length).toBeLessThanOrEqual(14);
    expect(MUST.filter((k) => !HELP.some((c) => c.key === k))).toEqual([]);
  });

  it("ContractPe: no Darshan / deity card, the rest kept", () => {
    const { HELP, MUST } = load(false);
    expect(HELP.some((c) => c.darshan || /darshan/i.test(c.title + c.body))).toBe(false);
    expect(MUST.filter((k) => k !== "darshan" && !HELP.some((c) => c.key === k))).toEqual([]);
    expect(HELP.length).toBeGreaterThanOrEqual(10);
  });

  it("only the Darshan card names the hold gesture", () => {
    const { HELP } = load(true);
    expect(HELP.filter((c) => /2 second|ungli/i.test(c.body)).map((c) => c.key)).toEqual(["darshan"]);
  });
});

describe("Phase 85 Naya kya hai", () => {
  beforeEach(() => mockStore.clear());
  const news = () => {
    jest.resetModules();
    return require("@/src/help/news") as typeof import("@/src/help/news");
  };

  it("has 5–7 lines and a version id", () => {
    const { LINES, NEWS } = news();
    expect(LINES.length).toBeGreaterThanOrEqual(5);
    expect(LINES.length).toBeLessThanOrEqual(7);
    expect(NEWS).toBe("1.0.0·phase-85");
  });

  it("due once after a version change, then never again; only the version is kept", async () => {
    const { newsDue, newsSeen, NEWS } = news();
    mockStore.set("news_seen", JSON.stringify("1.0.0·phase-84"));
    expect(await newsDue()).toBe(true);
    newsSeen();
    for (let i = 0; i < 3; i++) expect(await newsDue()).toBe(false);
    expect([...mockStore.entries()]).toEqual([["news_seen", JSON.stringify(NEWS)]]);
  });
});
