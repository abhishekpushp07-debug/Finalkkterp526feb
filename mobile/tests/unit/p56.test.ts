import { requestsOf } from "@/src/account/close";
import { eitherLine, eitherMet } from "@/src/filters/model";
import { indiaTime } from "@/src/format";
import { GUIDE, newerMinor } from "@/src/pipeline";
import { stacked, underKeys } from "@/src/report/above";
import { type Job, lookOf, Poller } from "@/src/report/jobs";
import type { Column } from "@/src/report/types";

// Phase 56 (guides 5.3.0 + 5.4.0): pockets 1, 2, 3, 5, 7, 13.
const COLS: Column[] = [
  { key: "entry_no", label: "Entry no.", kind: "text" },
  { key: "name", label: "Kisko / kisse", kind: "text", above: "narration" },
  { key: "narration", label: "Narration", kind: "text" },
  { key: "credit", label: "Aaya (credit)", kind: "money2" },
];
const name = COLS[1];

describe("pocket 1: guide 5.4.0 (now 5.6.0 since Phase 62)", () => {
  it("speaks 5.6.0; 5.6.1 on the website is a same-major newer patch (dot only)", () => {
    expect(GUIDE).toBe("5.6.0");
    expect(newerMinor("5.6.1", GUIDE)).toBe(true);
    expect(newerMinor("5.6.0", GUIDE)).toBe(false);
    expect(newerMinor("5.5.1", GUIDE)).toBe(false);
    expect(newerMinor("5.4.1", GUIDE)).toBe(false);
    expect(newerMinor("5.3.0", GUIDE)).toBe(false);
  });
});

describe("pocket 2: `above` columns (D-45)", () => {
  it("the target column is not drawn on its own", () => {
    expect([...underKeys(COLS)]).toEqual(["narration"]);
  });
  it("name bold on top, narration below", () => {
    expect(stacked({ name: "TEST P9 P2 Supplier", narration: "P2 collection P2R00003" }, name, COLS)).toEqual({ top: "TEST P9 P2 Supplier", below: "P2 collection P2R00003" });
  });
  it("only one written → that one on top", () => {
    expect(stacked({ name: "", narration: "Daily kharch remarks" }, name, COLS)).toEqual({ top: "Daily kharch remarks", below: null });
    expect(stacked({ name: "Ramesh", narration: null }, name, COLS)).toEqual({ top: "Ramesh", below: null });
  });
  it("equal (case-insensitive) → once", () => {
    expect(stacked({ name: "Cash Wapas", narration: "cash wapas " }, name, COLS)).toEqual({ top: "Cash Wapas", below: null });
  });
  it("neither → the app's empty mark; a column without `above` is its own value", () => {
    expect(stacked({}, name, COLS)).toEqual({ top: "—", below: null });
    expect(stacked({ credit: 4000 }, COLS[3], COLS)).toEqual({ top: "₹4,000.00", below: null });
  });
});

describe("pocket 3: late tag time in India (D-46)", () => {
  it("formats written_at as '16 Dec, 10:42 am' whatever the phone's zone", () => {
    expect(indiaTime("2026-12-16T05:12:00+00:00")).toBe("16 Dec, 10:42 am");
    expect(indiaTime("2026-12-13T18:01:33.111412+00:00")).toBe("13 Dec, 11:31 pm");
    expect(indiaTime("2026-12-13T18:31:00Z")).toBe("14 Dec, 12:01 am");
    expect(indiaTime("2026-12-16T06:30:00Z")).toBe("16 Dec, 12:00 pm");
    expect(indiaTime("not a time")).toBe("not a time");
  });
});

describe("pocket 5: `either` gate (D-48)", () => {
  it("opens only once one of the filters has a value", () => {
    expect(eitherMet(["party_types", "parties"], {})).toBe(false);
    expect(eitherMet(["party_types", "parties"], { parties: "" })).toBe(false);
    expect(eitherMet(["party_types", "parties"], { party_types: "supplier" })).toBe(true);
    expect(eitherMet([], {})).toBe(true);
    expect(eitherMet(undefined, {})).toBe(true);
  });
  it("the line: CTO words for party type / party, else the labels", () => {
    expect(eitherLine(["party_types", "parties"], [])).toBe("Party type ya Party chuniye");
    expect(eitherLine(["sites", "items"], [{ key: "sites", label: "Sites", kind: "multi", list: "sites", required: false, hidden: false }])).toBe("Sites ya items chuniye");
  });
});

const job = (over: Partial<Job>): Job => ({ id: "j1", kind: "check", status: "running", done: 3, total: 10, result: null, file: null, error: null, ...over });
const ok = (j: Job) => ({ kind: "ok" as const, data: { job: j } });

describe("pocket 7: jobs client (D-47)", () => {
  it("reads the job status", () => {
    expect(lookOf(ok(job({})))).toEqual({ kind: "waiting", done: 3, total: 10, status: "running" });
    expect(lookOf(ok(job({ status: "queued", done: 0, total: 2 })))).toEqual({ kind: "waiting", done: 0, total: 2, status: "queued" });
    expect(lookOf(ok(job({ status: "done", result: { ok: true } })))?.kind).toBe("done");
    expect(lookOf(ok(job({ status: "failed", error: "Company par doosra kaam chal raha hai" })))).toEqual({ kind: "failed", line: "Company par doosra kaam chal raha hai" });
    expect(lookOf(ok(job({ status: "failed", error: null })))).toEqual({ kind: "failed", line: "Server beech me ruk gaya" });
  });
  it("404 → gone (start again); 423 → failed with the website line; a dropped poll keeps waiting", () => {
    expect(lookOf({ kind: "line", line: "x", again: true, status: 404 })).toEqual({ kind: "gone" });
    expect(lookOf({ kind: "line", line: "Thodi der me dobara", again: true, status: 423, detail: "Doosra kaam chal raha hai" })).toEqual({ kind: "failed", line: "Doosra kaam chal raha hai" });
    expect(lookOf({ kind: "line", line: "Internet nahi hai", again: true, dropped: true })).toBeNull();
  });

  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());
  const flush = async (ms: number) => {
    await jest.advanceTimersByTimeAsync(ms);
  };

  it("asks every 3 s, pauses in the background, asks at once on return, stops when done", async () => {
    const answers = [job({ done: 1 }), job({ done: 5 }), job({ done: 8 }), job({ status: "done", done: 10, result: { ok: true } })];
    const asked: number[] = [];
    const looks: string[] = [];
    const p = new Poller("j1", (l) => looks.push(l.kind === "waiting" ? `${l.done}/${l.total}` : l.kind), async () => {
      asked.push(Date.now());
      return ok(answers.shift() as Job);
    });
    p.start();
    await flush(0);
    expect(looks).toEqual(["1/10"]);
    await flush(3000);
    expect(looks).toEqual(["1/10", "5/10"]);
    p.pause();
    await flush(10_000);
    expect(asked.length).toBe(2);
    p.resume();
    await flush(0);
    expect(looks).toEqual(["1/10", "5/10", "8/10"]);
    await flush(3000);
    expect(looks).toEqual(["1/10", "5/10", "8/10", "done"]);
    await flush(9000);
    expect(asked.length).toBe(4);
  });
  it("404 / failed end the polling with their look", async () => {
    const looks: string[] = [];
    const p = new Poller("j1", (l) => looks.push(l.kind), async () => ({ kind: "line" as const, line: "x", again: true, status: 404 }));
    p.start();
    await flush(10_000);
    expect(looks).toEqual(["gone"]);
    const q = new Poller("j2", (l) => looks.push(l.kind === "failed" ? l.line : l.kind), async () => ok(job({ status: "failed", error: "Server beech me ruk gaya, kaam poora nahi hua." })));
    q.start();
    await flush(10_000);
    expect(looks).toEqual(["gone", "Server beech me ruk gaya, kaam poora nahi hua."]);
  });
  it("a dropped connection keeps asking; stop() ends it", async () => {
    let n = 0;
    const p = new Poller("j1", () => undefined, async () => {
      n += 1;
      return { kind: "line" as const, line: "Internet nahi hai", again: true, dropped: true };
    });
    p.start();
    await flush(9100);
    expect(n).toBe(4);
    p.stop();
    await flush(9000);
    expect(n).toBe(4);
  });
});

describe("pocket 13: the Owner's staff requests list", () => {
  it("reads `asks` (the website's key) and tolerates other shapes", () => {
    expect(requestsOf({ asks: [{ id: "a", user_name: "TEST APP Staff" }] })).toHaveLength(1);
    expect(requestsOf({ requests: [{ id: "b" }] })).toHaveLength(1);
    expect(requestsOf([{ id: "c" }])).toHaveLength(1);
    expect(requestsOf({ asks: null })).toEqual([]);
    expect(requestsOf(null)).toEqual([]);
  });
});
