import { useCallback, useEffect, useRef, useState } from "react";

import { keepShown } from "@/src/android/backOnline";
import { call } from "@/src/door";
import type {
  Page,
  Params,
  ReportAnswer,
  TableBlock,
} from "@/src/report/types";

export type ReportState =
  | { kind: "loading" }
  | {
      kind: "ok";
      answer: ReportAnswer;
      busy: boolean;
      paging: { at: number; line: string | null } | null;
    }
  | { kind: "line"; line: string; again: boolean };

type Held = { ask: string; state: ReportState };

export const query = (params: Params) =>
  Object.entries(params)
    .map(
      // 5.6 §1: a multi value goes as `site=<id1>,<id2>`: the comma stays a plain comma (the website's list separator)
      ([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(String(v)).replace(/%2C/g, ",")}`,
    )
    .join("&");

const isTable = (b: { type: string }): b is TableBlock => b.type === "table";

function nextPage(page: Page): Params {
  if (page.after && typeof page.after === "object")
    return {
      before_time: page.after.before_time,
      before_id: page.after.before_id,
    };
  if (typeof page.after === "string") return { after: page.after };
  if (page.table)
    return { table: page.table, offset: (page.offset ?? 0) + page.limit };
  return { offset: (page.offset ?? 0) + page.limit };
}

/** F-25-1: the next page must move forward (offset up, or a new cursor); a page that comes back the same is not appended. */
const forward = (was: Page, now: Page | undefined) =>
  !!now &&
  (was.after !== undefined && was.after !== null
    ? JSON.stringify(now.after) !== JSON.stringify(was.after)
    : (now.offset ?? 0) > (was.offset ?? 0));

/** The table's next rows from the fresh answer; null when the website sent the same page again (nothing new to add). */
export function grow(
  old: ReportAnswer,
  fresh: ReportAnswer,
  at: number,
): ReportAnswer | null {
  const table = old.blocks[at] as TableBlock;
  const tables = fresh.blocks.filter(isTable);
  const nth = old.blocks.slice(0, at).filter(isTable).length;
  const next = table.page?.table
    ? tables.find((t) => t.page?.table === table.page?.table)
    : tables[nth];
  if (!next || !table.page || !forward(table.page, next.page)) return null;
  return {
    ...old,
    blocks: old.blocks.map((b, i) =>
      i === at
        ? { ...table, rows: [...table.rows, ...next.rows], page: next.page }
        : b,
    ),
  };
}

/** The table stops asking (more: false) and says why, in place of rows repeated without end. */
export function stuck(old: ReportAnswer, at: number): { answer: ReportAnswer; line: string } {
  const table = old.blocks[at] as TableBlock;
  const total = table.page?.total;
  return {
    answer: { ...old, blocks: old.blocks.map((b, i) => (i === at && table.page ? { ...table, page: { ...table.page, more: false } } : b)) },
    line: `Website ne aage ki rows nahi bheji: ${table.rows.length}${typeof total === "number" ? ` of ${total}` : ""} dikh rahi hain.`,
  };
}

/** A Universal book chapter / page answers only the block words (title, tagline, blocks); the rest of the answer is empty. */
const fill = (raw: Partial<ReportAnswer>, id: string): ReportAnswer => ({
  ...raw,
  report: raw.report ?? { id, name: raw.title ?? "", group: "", level_of: null },
  applied: raw.applied ?? { filters: [], period: null, choices: {} },
  levels: raw.levels ?? [],
  blocks: raw.blocks ?? [],
});

/** `path` = the address read (default the report's own); a Universal book chapter or page passes its own. */
export function useReport(id: string, params: Params, path = `/reports/${id}`) {
  const [held, setHeld] = useState<Held>({
    ask: "",
    state: { kind: "loading" },
  });
  const [q, setQ] = useState("");
  const [round, setRound] = useState(0);
  const wantOf = (p: Params) => `${query({ ...p, ...(q ? { q } : {}) })}#${round}`;
  const want = wantOf(params);
  const fresh = held.ask === want;
  const state: ReportState = fresh
    ? held.state
    : held.state.kind === "ok"
      ? { ...held.state, busy: true }
      : { kind: "loading" };
  const setState = useCallback(
    (fn: (s: ReportState) => ReportState) =>
      setHeld((h) => ({ ask: h.ask, state: fn(h.state) })),
    [],
  );

  const primed = useRef<string | null>(null);
  useEffect(() => {
    if (primed.current === want) {
      primed.current = null;
      return;
    }
    let live = true;
    const ask = want.split("#")[0];
    // A newer filter / tab / level for this screen aborts this read (REQ-214).
    const stop = new AbortController();
    void call<ReportAnswer>(`${path}${ask ? `?${ask}` : ""}`, undefined, undefined, undefined, { signal: stop.signal }).then(
      (a) => {
        if (!live || a.kind === "gone") return;
        if (a.kind === "quiet")
          return setHeld((h) => ({
            ask: want,
            state:
              h.state.kind === "ok" ? { ...h.state, busy: false } : h.state,
          }));
        setHeld((h) => ({
          ask: want,
          // Phase 82 REQ-1303: the same ask again (pull / Dobara) with the network dropped keeps the shown answer
          state: a.kind === "ok" ? { kind: "ok", answer: fill(a.data, id), busy: false, paging: null } : keepShown(a.dropped, h.state.kind === "ok" && h.ask.split("#")[0] === ask) ? { ...h.state, busy: false } as ReportState : { kind: "line", line: a.line, again: a.again },
        }));
      },
    );
    return () => {
      live = false;
      stop.abort();
    };
  }, [id, want, path]);

  const more = (at: number) => {
    if (state.kind !== "ok" || state.paging?.line === null) return;
    const page = (state.answer.blocks[at] as TableBlock).page;
    if (!page?.more) return;
    setState((s) =>
      s.kind === "ok" ? { ...s, paging: { at, line: null } } : s,
    );
    const ask = query({ ...params, ...(q ? { q } : {}), ...nextPage(page) });
    void call<ReportAnswer>(`${path}?${ask}`).then((a) => {
      setState((s) => {
        if (s.kind !== "ok") return s;
        if (a.kind === "ok") {
          const grown = grow(s.answer, a.data, at);
          if (grown) return { ...s, answer: grown, paging: null };
          const { answer, line } = stuck(s.answer, at);
          return { ...s, answer, paging: { at, line } };
        }
        return {
          ...s,
          paging: a.kind === "line" ? { at, line: a.line } : null,
        };
      });
    });
  };

  const again = useCallback(() => setRound((n) => n + 1), []);
  /** A filter answer already read by the panel: shown as is when the new params arrive (no second read). */
  const prime = (next: Params, answer: ReportAnswer) => {
    primed.current = wantOf(next) === want ? null : wantOf(next);
    setHeld({ ask: wantOf(next), state: { kind: "ok", answer, busy: false, paging: null } });
  };
  return { state, more, again, q, search: setQ, prime };
}

export type Report = ReturnType<typeof useReport>;
