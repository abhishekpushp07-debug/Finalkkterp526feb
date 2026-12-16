import { createContext, type ReactNode, useCallback, useContext, useEffect, useState } from "react";

import { call } from "@/src/door";
import type { Catalog, CheckingCount, UniversalOptions, Version } from "@/src/pipeline";

export type Load<T> =
  | { kind: "loading" }
  | { kind: "ok"; data: T; busy: boolean }
  | { kind: "refused"; line: string }
  | { kind: "line"; line: string };

export function useLoad<T>(path: string): [Load<T>, () => void] {
  const [state, setState] = useState<Load<T>>({ kind: "loading" });
  const [round, setRound] = useState(0);
  useEffect(() => {
    let live = true;
    const stop = new AbortController();
    void call<T>(path, undefined, undefined, undefined, { signal: stop.signal }).then((a) => {
      if (!live || a.kind === "gone") return;
      if (a.kind === "quiet") return setState((s) => (s.kind === "ok" ? { ...s, busy: false } : s));
      setState(a.kind === "ok" ? { kind: "ok", data: a.data, busy: false } : a.again ? { kind: "line", line: a.line } : { kind: "refused", line: a.line });
    });
    return () => {
      live = false;
      stop.abort();
    };
  }, [path, round]);
  const again = useCallback(() => {
    setState((s) => (s.kind === "ok" ? { ...s, busy: true } : { kind: "loading" }));
    setRound((n) => n + 1);
  }, []);
  return [state, again];
}

type Shell = {
  version: Load<Version>;
  catalog: Load<Catalog>;
  checking: Load<CheckingCount>;
  options: Load<UniversalOptions>;
  reload: () => void;
  recount: () => void;
  /** D-43: ask /version again ("Phir se dekho"). */
  reversion: () => void;
};

const ShellContext = createContext<Shell | null>(null);

export function ShellProvider({ children }: { children: ReactNode }) {
  const [version, v] = useLoad<Version>("/version");
  const [catalog, c] = useLoad<Catalog>("/catalog");
  const [checking, k] = useLoad<CheckingCount>("/checking?limit=1");
  const [options, o] = useLoad<UniversalOptions>("/universal/options");
  const reload = useCallback(() => [v, c, k, o].forEach((fn) => fn()), [v, c, k, o]);
  return <ShellContext.Provider value={{ version, catalog, checking, options, reload, recount: k, reversion: v }}>{children}</ShellContext.Provider>;
}

export const useShell = () => useContext(ShellContext) as Shell;
