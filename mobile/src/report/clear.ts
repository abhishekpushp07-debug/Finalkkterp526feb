import type { Filter, Params } from "@/src/report/types";

/**
 * Phase 69 REQ-1040: a chip's × clears that filter only where the filter rules allow it: the person set it (it is in the
 * asked params), the website does not require it or hide it, and it is not the last set one of an `either` group
 * (the report would stop being askable). Cleared = the key leaves the params (the website's own default applies).
 */
export function clearedParams(filters: Filter[], params: Params, either: string[], key: string): Params | null {
  const f = filters.find((x) => x.key === key);
  const v = params[key];
  const set = v !== undefined && v !== null && v !== "" && !(Array.isArray(v) && v.length === 0);
  if (!f || f.required || f.hidden || !set) return null;
  const { [key]: _gone, ...next } = params;
  if (either.includes(key) && !either.some((k) => k !== key && next[k] !== undefined && next[k] !== "")) return null;
  return next;
}

/** The chip's × action (or null where the rules do not allow clearing): read again with the filter left out. */
export function clearWith(filters: Filter[], params: Params, either: string[], key: string, apply: (next: Params) => unknown) {
  const next = clearedParams(filters, params, either, key);
  return next ? () => void apply(next) : null;
}
