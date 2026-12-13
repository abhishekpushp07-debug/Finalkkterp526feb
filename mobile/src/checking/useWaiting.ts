import { useCallback, useEffect, useState } from "react";

import type { Card, View, Waiting } from "@/src/checking/types";
import { call } from "@/src/door";

const LIMIT = 25;

type Got = { kind: "ok"; data: Waiting; rows: Card[] } | { kind: "line"; line: string; again: boolean };
type Kept = { key: string; round: number; got: Got };

const address = (view: View, type: string, search: string, extra: string, page: number) =>
  `/checking?page=${page}&limit=${LIMIT}&status=${view}${type ? `&type=${encodeURIComponent(type)}` : ""}${search ? `&search=${encodeURIComponent(search)}` : ""}${extra ? `&${extra}` : ""}`;

const id = (c: Card) => `${c.module}:${c.id}`;

/** extra = the dashboard panel's filters (sites, date_from, date_to) already in query form. */
export function useWaiting(view: View, type: string, search: string, extra: string) {
  const key = address(view, type, search, extra, 1);
  const [kept, setKept] = useState<Kept | null>(null);
  const [round, setRound] = useState(0);
  const [paging, setPaging] = useState<{ key: string; line: string | null } | null>(null);

  useEffect(() => {
    let live = true;
    const stop = new AbortController();
    void call<Waiting>(key, undefined, undefined, undefined, { signal: stop.signal }).then((a) => {
      if (!live || a.kind === "gone" || a.kind === "quiet") return;
      setKept({ key, round, got: a.kind === "ok" ? { kind: "ok", data: a.data, rows: a.data.entries } : { kind: "line", line: a.line, again: a.again } });
    });
    return () => {
      live = false;
      stop.abort();
    };
  }, [key, round]);

  const got = kept?.got ?? null;
  const busy = !kept || kept.key !== key || kept.round !== round;
  const loadingMore = paging?.key === key && paging.line === null;

  const more = useCallback(() => {
    if (!kept || kept.key !== key || kept.got.kind !== "ok" || !kept.got.data.next || loadingMore) return;
    const page = kept.got.data.next;
    setPaging({ key, line: null });
    void call<Waiting>(address(view, type, search, extra, page)).then((a) => {
      if (a.kind === "gone") return;
      if (a.kind !== "ok") return setPaging({ key, line: a.kind === "line" ? a.line : null });
      setPaging(null);
      setKept((k) => {
        if (!k || k.key !== key || k.got.kind !== "ok") return k;
        const seen = new Set(k.got.rows.map(id));
        const rows = [...k.got.rows, ...a.data.entries.filter((c) => !seen.has(id(c)))];
        return { ...k, got: { kind: "ok", data: { ...a.data, types: k.got.data.types }, rows } };
      });
    });
  }, [kept, key, view, type, search, extra, loadingMore]);

  const refresh = useCallback(() => {
    setPaging(null);
    setRound((n) => n + 1);
  }, []);

  return { got, busy, more, refresh, loadingMore, moreLine: paging?.key === key ? paging.line : null };
}
