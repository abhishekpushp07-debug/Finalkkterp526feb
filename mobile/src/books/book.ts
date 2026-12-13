import { useSyncExternalStore } from "react";

import { call } from "@/src/door";
import type { BookState } from "@/src/pipeline";
import type { Filter, Params } from "@/src/report/types";

/** The Universal state rows the panel shows; chapters and their order have their own chips on the book maker. */
export const stateFilters = (filters: Filter[]) => filters.filter((f) => f.key !== "sections" && f.key !== "order");

/** Book state = `empty_state` + the owner's picks only (REQ-159); panel values are turned into the state's own types. */
export function toState(empty: BookState, filters: Filter[], params: Params, sections: string[], order: string[]): BookState {
  const state: BookState = { ...empty, sections, order };
  for (const f of stateFilters(filters)) {
    const v = params[f.key];
    if (v === undefined || v === "") continue;
    const s = String(v);
    state[f.key] = f.kind === "multi" ? s.split(",").filter(Boolean) : f.kind === "number" ? Number(s) : f.kind === "flag" ? s === "1" : s;
  }
  return state;
}

type Job = { id: string };

/** POST /universal/books → the job id, or the pipeline's refusal line (400 / 429). */
export async function prepare(state: BookState, title: string): Promise<{ id: string } | { line: string }> {
  const a = await call<Job>("/universal/books", state, undefined, 0);
  if (a.kind === "ok") {
    remember({ id: a.data.id, title, state });
    return { id: a.data.id };
  }
  return { line: a.kind === "line" ? a.line : "" };
}

// Books made in this session (memory only, cleared at Darshan); the website keeps 3 per person, so 3 here.
export type Made = { id: string; title: string; state: BookState };
let made: Made[] = [];
const listeners = new Set<() => void>();
const subscribe = (fn: () => void) => {
  listeners.add(fn);
  return () => listeners.delete(fn);
};
const set = (next: Made[]) => {
  made = next;
  listeners.forEach((fn) => fn());
};
const remember = (book: Made) => set([book, ...made.filter((m) => m.id !== book.id)].slice(0, 3));
export const useMade = () => useSyncExternalStore(subscribe, () => made, () => made);
export const madeOf = (id: string) => made.find((m) => m.id === id);
export const forgetBooks = () => {
  if (made.length) set([]);
};
