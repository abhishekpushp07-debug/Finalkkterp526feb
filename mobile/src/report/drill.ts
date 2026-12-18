import { useRouter } from "expo-router";
import { createContext, useCallback, useContext } from "react";

import type { RowOpen } from "@/src/report/types";

type Drill = (open: RowOpen, replace?: boolean) => void;

const DrillContext = createContext<Drill>(() => undefined);

export function useMakeDrill(depth: number): Drill {
  const router = useRouter();
  return useCallback(
    (open: RowOpen, replace = false) => {
      if ("path" in open) {
        router.push({ pathname: "/entry", params: { path: open.path, title: open.title ?? "" } });
        return;
      }
      const to = { pathname: "/report/[id]" as const, params: { id: open.report, p: JSON.stringify(open.params ?? {}), d: String(depth + 1) } };
      if (replace && depth > 0) router.replace(to);
      else router.push(to);
    },
    [router, depth],
  );
}

export const DrillProvider = DrillContext.Provider;
export const useDrill = () => useContext(DrillContext);

/** Phase 61: is a report id in this phone's catalog? (a row may only open a report the catalog lists) */
const ListedContext = createContext<(id: string) => boolean>(() => true);
export const ListedProvider = ListedContext.Provider;
export const useListed = () => useContext(ListedContext);
